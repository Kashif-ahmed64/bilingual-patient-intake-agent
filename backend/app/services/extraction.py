"""Groq + Instructor structured clinical extraction service."""

from __future__ import annotations

import asyncio
import logging

import instructor
from groq import Groq

from app.config import Settings
from app.schemas import ClinicalExtraction
from app.security import sanitize_transcript

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """\
You are a bilingual medical intake assistant specializing in Urdu and English.
Given a patient intake transcript (primarily Urdu, possibly mixed with English),
extract a structured English clinical report.

Rules:
- Translate all clinical content to clear, professional English.
- Do not invent symptoms or history not mentioned in the transcript.
- If information is missing, use empty lists or null for optional fields.
- Classify urgency as routine, urgent, or emergency based on described symptoms.
- Never include patient identifiers (CNIC, phone numbers, names) in the output.
"""


class ExtractionError(Exception):
    """Raised when structured extraction fails."""


class ExtractionService:
    """Extract validated ClinicalExtraction JSON via Groq Llama 3.3 + Instructor."""

    def __init__(self, settings: Settings) -> None:
        groq_client = Groq(api_key=settings.groq_api_key)
        self._client = instructor.from_groq(groq_client, mode=instructor.Mode.JSON)
        self._model = settings.groq_model

    async def extract(self, transcript: str) -> ClinicalExtraction:
        """Run PII-sanitized transcript through Groq for structured extraction."""
        cleaned = sanitize_transcript(transcript)

        if not cleaned.strip():
            raise ExtractionError("Transcript is empty after sanitization.")

        user_prompt = (
            "Extract a structured clinical intake report from this transcript:\n\n"
            f"{cleaned}"
        )

        def _call_groq() -> ClinicalExtraction:
            return self._client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": _SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                response_model=ClinicalExtraction,
                max_retries=2,
                temperature=0.1,
            )

        try:
            return await asyncio.to_thread(_call_groq)
        except Exception as exc:
            logger.error("Groq extraction failed: %s", type(exc).__name__)
            raise ExtractionError("Clinical data extraction failed.") from exc
