"""PostgreSQL persistence layer with mandatory SSL."""

from __future__ import annotations

import json
import logging
import ssl
from typing import Optional
from uuid import UUID

import asyncpg

from app.config import Settings
from app.schemas import IntakeRecord

logger = logging.getLogger(__name__)

_CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS patient_intakes (
    id              UUID PRIMARY KEY,
    transcript_urdu TEXT NOT NULL,
    transcript_en   TEXT,
    clinical_report JSONB NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    processing_time_ms INTEGER
);

ALTER TABLE patient_intakes ENABLE ROW LEVEL SECURITY;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_policies
        WHERE tablename = 'patient_intakes'
          AND policyname = 'service_role_full_access'
    ) THEN
        CREATE POLICY service_role_full_access ON patient_intakes
            FOR ALL
            USING (true)
            WITH CHECK (true);
    END IF;
END $$;
"""


class DatabaseService:
    """Async PostgreSQL client enforcing TLS 1.3 connections."""

    def __init__(self, settings: Settings) -> None:
        self._database_url = settings.database_url
        self._pool: Optional[asyncpg.Pool] = None

    @property
    def is_configured(self) -> bool:
        return bool(self._database_url.strip())

    async def connect(self) -> None:
        if not self.is_configured:
            logger.warning("DATABASE_URL not set — persistence disabled.")
            return

        ssl_context = ssl.create_default_context()
        ssl_context.minimum_version = ssl.TLSVersion.TLSv1_3

        self._pool = await asyncpg.create_pool(
            dsn=self._database_url,
            ssl=ssl_context,
            min_size=1,
            max_size=5,
            command_timeout=30,
        )
        async with self._pool.acquire() as conn:
            await conn.execute(_CREATE_TABLE_SQL)
        logger.info("Database connected with TLS 1.3 and RLS enabled.")

    async def disconnect(self) -> None:
        if self._pool:
            await self._pool.close()
            self._pool = None

    async def save_intake(self, record: IntakeRecord) -> UUID:
        if not self._pool:
            logger.info("Skipping DB persist — no database configured.")
            return record.id

        clinical_json = record.clinical_report.model_dump(mode="json")

        async with self._pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO patient_intakes
                    (id, transcript_urdu, transcript_en, clinical_report,
                     created_at, processing_time_ms)
                VALUES ($1, $2, $3, $4::jsonb, $5, $6)
                """,
                record.id,
                record.transcript_urdu,
                record.transcript_english,
                json.dumps(clinical_json),
                record.created_at,
                record.processing_time_ms,
            )
        return record.id

    async def get_intake(self, intake_id: UUID) -> Optional[IntakeRecord]:
        if not self._pool:
            return None

        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT * FROM patient_intakes WHERE id = $1", intake_id
            )

        if not row:
            return None

        from app.schemas import ClinicalExtraction

        return IntakeRecord(
            id=row["id"],
            transcript_urdu=row["transcript_urdu"],
            transcript_english=row["transcript_en"],
            clinical_report=ClinicalExtraction.model_validate(row["clinical_report"]),
            created_at=row["created_at"],
            processing_time_ms=row["processing_time_ms"],
        )
