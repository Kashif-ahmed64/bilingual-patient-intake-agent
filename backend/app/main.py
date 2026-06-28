"""FastAPI gateway — routing, CORS, security sandbox, and global exception handling."""

from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import Depends, FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

import os

from app import __version__
from app.config import Settings, get_settings
from app.database import DatabaseService
from app.schemas import ErrorResponse, HealthResponse, IntakeRecord, IntakeResponse
from app.security import validate_upload_filename
from app.services.extraction import ExtractionError, ExtractionService
from app.services.transcription import TranscriptionError, TranscriptionService

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    settings = get_settings()
    db = DatabaseService(settings)
    await db.connect()
    app.state.db = db
    app.state.settings = settings
    logger.info("Patient Intake Agent v%s started [%s]", __version__, settings.environment)
    yield
    await db.disconnect()


app = FastAPI(
    title="Bilingual Patient Intake Agent",
    description="Secure Urdu/English medical intake processing pipeline",
    version=__version__,
    lifespan=lifspan,
    docs_url="/docs" if os.getenv("ENVIRONMENT", "development") != "production" else None,
    redoc_url=None,
)


def _configure_cors(application: FastAPI, settings: Settings) -> None:
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )


_configure_cors(app, get_settings())


# ── Global Exception Handlers (hide stack traces from clients) ───────────────


@app.exception_handler(HTTPException)
async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            success=False,
            error=str(exc.detail),
        ).model_dump(),
    )


@app.exception_handler(TranscriptionError)
async def transcription_error_handler(_request: Request, exc: TranscriptionError) -> JSONResponse:
    logger.warning("Transcription error: %s", exc)
    return JSONResponse(
        status_code=422,
        content=ErrorResponse(
            success=False,
            error="An unexpected error occurred during audio transcription.",
            detail=str(exc),
        ).model_dump(),
    )


@app.exception_handler(ExtractionError)
async def extraction_error_handler(_request: Request, exc: ExtractionError) -> JSONResponse:
    logger.warning("Extraction error: %s", exc)
    return JSONResponse(
        status_code=422,
        content=ErrorResponse(
            success=False,
            error="An unexpected error occurred during clinical data extraction.",
            detail=str(exc),
        ).model_dump(),
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error: %s", exc)
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            success=False,
            error="An unexpected error occurred during processing.",
        ).model_dump(),
    )


# ── Dependency Injection ─────────────────────────────────────────────────────


def get_db(request: Request) -> DatabaseService:
    return request.app.state.db


def get_app_settings() -> Settings:
    return get_settings()


# ── Routes ───────────────────────────────────────────────────────────────────


@app.get("/health", response_model=HealthResponse, tags=["system"])
async def health_check(settings: Settings = Depends(get_app_settings)) -> HealthResponse:
    return HealthResponse(
        status="healthy",
        version=__version__,
        environment=settings.environment,
    )


@app.post("/api/intake/process", response_model=IntakeResponse, tags=["intake"])
async def process_intake(
    audio: UploadFile = File(..., description="Patient intake audio recording"),
    settings: Settings = Depends(get_app_settings),
    db: DatabaseService = Depends(get_db),
) -> IntakeResponse:
    """
    Full intake pipeline:
      1. Validate & sanitize upload
      2. Transcribe via Deepgram (ZDR flags)
      3. Extract structured clinical JSON via Groq
      4. Pydantic type verification
      5. Persist to PostgreSQL (if configured)
    """
    start_ms = time.monotonic()

    valid, reason = validate_upload_filename(audio.filename or "")
    if not valid:
        raise HTTPException(status_code=400, detail=reason)

    audio_bytes = await audio.read()
    if len(audio_bytes) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds maximum size of {settings.max_upload_size_mb} MB.",
        )
    if not audio_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    mime_type = audio.content_type or "application/octet-stream"

    transcription_svc = TranscriptionService(settings)
    extraction_svc = ExtractionService(settings)

    transcription = await transcription_svc.transcribe(audio_bytes, mime_type)
    clinical_report = await extraction_svc.extract(transcription.transcript_urdu)

    elapsed_ms = int((time.monotonic() - start_ms) * 1000)

    record = IntakeRecord(
        transcript_urdu=transcription.transcript_urdu,
        transcript_english=transcription.transcript_english,
        clinical_report=clinical_report,
        processing_time_ms=elapsed_ms,
    )

    await db.save_intake(record)

    return IntakeResponse(record=record)


@app.get("/api/intake/{intake_id}", response_model=IntakeResponse, tags=["intake"])
async def get_intake(
    intake_id: str,
    db: DatabaseService = Depends(get_db),
) -> IntakeResponse:
    from uuid import UUID

    try:
        uid = UUID(intake_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid intake ID format.") from exc

    record = await db.get_intake(uid)
    if not record:
        raise HTTPException(status_code=404, detail="Intake record not found.")

    return IntakeResponse(record=record)
