"""Pydantic v2 schemas for bilingual medical intake validation."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator


class UrgencyLevel(str, Enum):
    ROUTINE = "routine"
    URGENT = "urgent"
    EMERGENCY = "emergency"


class VitalSigns(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    blood_pressure: Optional[str] = Field(
        None, description="Blood pressure reading, e.g. 120/80 mmHg"
    )
    heart_rate: Optional[str] = Field(None, description="Heart rate in bpm")
    temperature: Optional[str] = Field(None, description="Body temperature")
    weight: Optional[str] = Field(None, description="Patient weight")
    height: Optional[str] = Field(None, description="Patient height")


class ClinicalExtraction(BaseModel):
    """Structured English clinical report extracted from Urdu/English transcript."""

    model_config = ConfigDict(str_strip_whitespace=True)

    chief_complaint: str = Field(
        ..., min_length=1, description="Primary reason for visit"
    )
    history_of_present_illness: str = Field(
        ..., min_length=1, description="Detailed HPI narrative"
    )
    past_medical_history: list[str] = Field(default_factory=list)
    current_medications: list[str] = Field(default_factory=list)
    allergies: list[str] = Field(default_factory=list)
    vital_signs: VitalSigns = Field(default_factory=VitalSigns)
    urgency: UrgencyLevel = UrgencyLevel.ROUTINE
    recommended_follow_up: Optional[str] = None
    clinical_notes: Optional[str] = None

    @field_validator("past_medical_history", "current_medications", "allergies", mode="before")
    @classmethod
    def coerce_to_list(cls, value: object) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            return [value] if value.strip() else []
        return list(value)


class TranscriptionResult(BaseModel):
    """Raw transcription output from Deepgram."""

    transcript_urdu: str = Field(..., min_length=1)
    transcript_english: Optional[str] = None
    confidence: float = Field(..., ge=0.0, le=1.0)
    language_detected: str = Field(default="ur")
    duration_seconds: Optional[float] = None


class IntakeRecord(BaseModel):
    """Full patient intake record persisted to PostgreSQL."""

    model_config = ConfigDict(str_strip_whitespace=True)

    id: UUID = Field(default_factory=uuid4)
    transcript_urdu: str
    transcript_english: Optional[str] = None
    clinical_report: ClinicalExtraction
    created_at: datetime = Field(default_factory=datetime.utcnow)
    processing_time_ms: Optional[int] = None


class IntakeResponse(BaseModel):
    """API response returned to the frontend dashboard."""

    success: bool = True
    record: IntakeRecord
    message: str = "Intake processed successfully"


class ErrorResponse(BaseModel):
    """Sanitized error payload — no stack traces exposed."""

    success: bool = False
    error: str
    detail: Optional[str] = None


class HealthResponse(BaseModel):
    status: str = "healthy"
    version: str
    environment: str
