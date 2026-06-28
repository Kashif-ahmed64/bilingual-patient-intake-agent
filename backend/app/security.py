"""PII sanitization and security utilities."""

from __future__ import annotations

import re
from typing import Final

# Pakistani CNIC: 12345-1234567-1 or 13 consecutive digits
_CNIC_PATTERN: Final[re.Pattern[str]] = re.compile(
    r"\b\d{5}[-\s]?\d{7}[-\s]?\d{1}\b"
)

# Pakistani mobile: +92 3XX XXXXXXX, 03XX-XXXXXXX, 923XXXXXXXXX
_PHONE_PATTERN: Final[re.Pattern[str]] = re.compile(
    r"(?:\+?92|0)[-\s]?3\d{2}[-\s]?\d{7}\b"
    r"|"
    r"\b3\d{2}[-\s]?\d{7}\b"
)

# Email addresses
_EMAIL_PATTERN: Final[re.Pattern[str]] = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"
)

# Generic long digit sequences that may be account/ID numbers
_LONG_ID_PATTERN: Final[re.Pattern[str]] = re.compile(
    r"\b\d{10,16}\b"
)

_REDACTION_TOKEN: Final[str] = "[REDACTED]"


def redact_pii(text: str) -> str:
    """Strip or mask Pakistani PII identifiers before external API calls."""
    if not text:
        return text

    sanitized = _CNIC_PATTERN.sub(_REDACTION_TOKEN, text)
    sanitized = _PHONE_PATTERN.sub(_REDACTION_TOKEN, sanitized)
    sanitized = _EMAIL_PATTERN.sub(_REDACTION_TOKEN, sanitized)
    sanitized = _LONG_ID_PATTERN.sub(_REDACTION_TOKEN, sanitized)
    return sanitized


def sanitize_transcript(transcript: str) -> str:
    """Public entry point for transcript PII filtering."""
    return redact_pii(transcript.strip())


ALLOWED_AUDIO_EXTENSIONS: frozenset[str] = frozenset(
    {".wav", ".mp3", ".m4a", ".ogg", ".webm", ".flac", ".aac"}
)

ALLOWED_AUDIO_MIME_TYPES: frozenset[str] = frozenset(
    {
        "audio/wav",
        "audio/x-wav",
        "audio/mpeg",
        "audio/mp3",
        "audio/mp4",
        "audio/m4a",
        "audio/ogg",
        "audio/webm",
        "audio/flac",
        "audio/aac",
        "application/octet-stream",
    }
)

BLOCKED_EXTENSIONS: frozenset[str] = frozenset(
    {".exe", ".bat", ".cmd", ".sh", ".ps1", ".dll", ".scr", ".com", ".msi"}
)


def validate_upload_filename(filename: str) -> tuple[bool, str]:
    """Validate uploaded file is an allowed audio format, not a malicious binary."""
    if not filename:
        return False, "Filename is required."

    lower = filename.lower()

    for blocked in BLOCKED_EXTENSIONS:
        if lower.endswith(blocked):
            return False, f"Blocked file type: {blocked}"

    ext = "." + lower.rsplit(".", 1)[-1] if "." in lower else ""
    if ext not in ALLOWED_AUDIO_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_AUDIO_EXTENSIONS))
        return False, f"Unsupported audio format. Allowed: {allowed}"

    return True, ""
