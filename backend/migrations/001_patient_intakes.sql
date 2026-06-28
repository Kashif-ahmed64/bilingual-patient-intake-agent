-- Supabase migration: patient intake schema with Row Level Security
-- Run via Supabase SQL Editor or supabase db push

CREATE TABLE IF NOT EXISTS patient_intakes (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    transcript_urdu     TEXT NOT NULL,
    transcript_en       TEXT,
    clinical_report     JSONB NOT NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    processing_time_ms  INTEGER
);

ALTER TABLE patient_intakes ENABLE ROW LEVEL SECURITY;

-- Authenticated users can read their own intakes (extend with user_id column in production)
CREATE POLICY "authenticated_read" ON patient_intakes
    FOR SELECT
    TO authenticated
    USING (true);

-- Service role (backend) has full access
CREATE POLICY "service_role_all" ON patient_intakes
    FOR ALL
    TO service_role
    USING (true)
    WITH CHECK (true);

CREATE INDEX IF NOT EXISTS idx_patient_intakes_created_at
    ON patient_intakes (created_at DESC);
