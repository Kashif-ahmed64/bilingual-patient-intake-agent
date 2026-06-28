"""Deepgram Nova-2 transcription service with zero-retention flags."""

from __future__ import annotations

import logging
from typing import Optional

from deepgram import DeepgramClient, PrerecordedOptions

from app.config import Settings
from app.schemas import TranscriptionResult
from app.security import sanitize_transcript

logger = logging.getLogger(__name__)


class TranscriptionError(Exception):
    """Raised when Deepgram transcription fails."""


class TranscriptionService:
    """Async-compatible wrapper around Deepgram pre-recorded transcription."""

    def __init__(self, settings: Settings) -> None:
        self._client = DeepgramClient(settings.deepgram_api_key)
        self._settings = settings

    async def transcribe(self, audio_bytes: bytes, mime_type: str) -> TranscriptionResult:
        """
        Transcribe bilingual (Urdu/English) audio via Deepgram Nova-2.

        Privacy flags enforced:
          - mip_opt_out=True  → prevents model-improvement data retention
          - no tag metadata   → blocks operational analytics tagging
        """
        if not audio_bytes:
            raise TranscriptionError("Empty audio payload received.")

        options = PrerecordedOptions(
            model="nova-2",
            language="ur",
            smart_format=True,
            punctuate=True,
            diarize=False,
            mip_opt_out=True,
            tag=[],
        )

        payload = {"buffer": audio_bytes, "mimetype": mime_type}

        try:
            response = await self._client.listen.asyncrest.v("1").transcribe_file(
                payload,
                options,
                timeout=120,
            )
        except Exception as exc:
            logger.error("Deepgram transcription failed: %s", type(exc).__name__)
            raise TranscriptionError("Audio transcription failed.") from exc

        try:
            channel = response.results.channels[0]
            alternative = channel.alternatives[0]
            raw_transcript: str = alternative.transcript or ""
            confidence: float = float(alternative.confidence or 0.0)
        except (AttributeError, IndexError) as exc:
            raise TranscriptionError("Unable to parse transcription response.") from exc

        if not raw_transcript.strip():
            raise TranscriptionError("No speech detected in the uploaded audio.")

        sanitized = sanitize_transcript(raw_transcript)

        metadata = getattr(response, "metadata", None)
        duration: Optional[float] = None
        if metadata and hasattr(metadata, "duration"):
            duration = float(metadata.duration)

        return TranscriptionResult(
            transcript_urdu=sanitized,
            transcript_english=None,
            confidence=confidence,
            language_detected="ur",
            duration_seconds=duration,
        )
