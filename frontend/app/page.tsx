"use client";

import { useCallback, useState } from "react";
import AudioUploader from "@/components/AudioUploader";
import type { IntakeRecord, IntakeResponse, ErrorResponse } from "@/lib/types";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

function UrgencyBadge({ level }: { level: string }) {
  const cls =
    level === "emergency"
      ? "badge-emergency"
      : level === "urgent"
        ? "badge-urgent"
        : "badge-routine";
  return <span className={cls}>{level}</span>;
}

function ClinicalColumn({ record }: { record: IntakeRecord }) {
  const report = record.clinical_report;

  return (
    <div className="card space-y-5">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold text-clinical-900">
          Structured Clinical Report
        </h2>
        <UrgencyBadge level={report.urgency} />
      </div>

      <section>
        <h3 className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-500">
          Chief Complaint
        </h3>
        <p className="text-sm leading-relaxed text-slate-800">
          {report.chief_complaint}
        </p>
      </section>

      <section>
        <h3 className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-500">
          History of Present Illness
        </h3>
        <p className="text-sm leading-relaxed text-slate-800">
          {report.history_of_present_illness}
        </p>
      </section>

      <div className="grid gap-4 sm:grid-cols-2">
        <ListSection title="Past Medical History" items={report.past_medical_history} />
        <ListSection title="Current Medications" items={report.current_medications} />
        <ListSection title="Allergies" items={report.allergies} />
        <VitalsSection vitals={report.vital_signs} />
      </div>

      {report.recommended_follow_up && (
        <section>
          <h3 className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-500">
            Recommended Follow-up
          </h3>
          <p className="text-sm text-slate-800">{report.recommended_follow_up}</p>
        </section>
      )}

      {report.clinical_notes && (
        <section>
          <h3 className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-500">
            Clinical Notes
          </h3>
          <p className="text-sm text-slate-700">{report.clinical_notes}</p>
        </section>
      )}

      {record.processing_time_ms != null && (
        <p className="text-xs text-slate-400">
          Processed in {record.processing_time_ms} ms
        </p>
      )}
    </div>
  );
}

function ListSection({ title, items }: { title: string; items: string[] }) {
  return (
    <section>
      <h3 className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-500">
        {title}
      </h3>
      {items.length > 0 ? (
        <ul className="list-inside list-disc text-sm text-slate-800">
          {items.map((item, i) => (
            <li key={i}>{item}</li>
          ))}
        </ul>
      ) : (
        <p className="text-sm italic text-slate-400">None reported</p>
      )}
    </section>
  );
}

function VitalsSection({
  vitals,
}: {
  vitals: IntakeRecord["clinical_report"]["vital_signs"];
}) {
  const entries = Object.entries(vitals).filter(([, v]) => v);
  return (
    <section>
      <h3 className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-500">
        Vital Signs
      </h3>
      {entries.length > 0 ? (
        <dl className="space-y-1 text-sm">
          {entries.map(([key, value]) => (
            <div key={key} className="flex justify-between">
              <dt className="capitalize text-slate-500">
                {key.replace(/_/g, " ")}
              </dt>
              <dd className="font-medium text-slate-800">{value}</dd>
            </div>
          ))}
        </dl>
      ) : (
        <p className="text-sm italic text-slate-400">Not recorded</p>
      )}
    </section>
  );
}

function TranscriptColumn({ record }: { record: IntakeRecord }) {
  return (
    <div className="card space-y-4">
      <h2 className="text-lg font-semibold text-clinical-900">
        Original Transcript (Urdu)
      </h2>
      <div
        dir="rtl"
        lang="ur"
        className="font-urdu min-h-[200px] rounded-lg bg-slate-50 p-4 text-lg leading-loose text-slate-800"
      >
        {record.transcript_urdu}
      </div>
      {record.transcript_english && (
        <>
          <h3 className="text-sm font-semibold text-slate-600">
            English Translation
          </h3>
          <p className="text-sm leading-relaxed text-slate-700">
            {record.transcript_english}
          </p>
        </>
      )}
    </div>
  );
}

export default function DashboardPage() {
  const [record, setRecord] = useState<IntakeRecord | null>(null);
  const [isProcessing, setIsProcessing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const processAudio = useCallback(async (file: File) => {
    setIsProcessing(true);
    setError(null);
    setRecord(null);

    const formData = new FormData();
    formData.append("audio", file);

    try {
      const response = await fetch(`${API_URL}/api/intake/process`, {
        method: "POST",
        body: formData,
      });

      const data: IntakeResponse | ErrorResponse = await response.json();

      if (!response.ok || !data.success) {
        const errMsg =
          "error" in data ? data.error : "Processing failed. Please try again.";
        setError(errMsg);
        return;
      }

      setRecord(data.record);
    } catch {
      setError(
        "Unable to reach the intake server. Verify the backend is running.",
      );
    } finally {
      setIsProcessing(false);
    }
  }, []);

  return (
    <main className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
      <header className="mb-10 text-center">
        <div className="mb-2 inline-flex items-center gap-2 rounded-full bg-clinical-100 px-3 py-1 text-xs font-medium text-clinical-700">
          <span className="h-2 w-2 rounded-full bg-green-500" aria-hidden="true" />
          Secure · Zero Data Retention · PII Redacted
        </div>
        <h1 className="text-3xl font-bold tracking-tight text-clinical-900 sm:text-4xl">
          Bilingual Patient Intake Agent
        </h1>
        <p className="mt-2 text-slate-600">
          Upload Urdu/English intake audio — receive a structured English
          clinical report.
        </p>
      </header>

      <section className="mx-auto mb-10 max-w-2xl">
        <AudioUploader onUpload={processAudio} isProcessing={isProcessing} />
      </section>

      {isProcessing && (
        <div className="mb-8 flex justify-center">
          <div className="flex items-center gap-3 text-sm text-slate-600">
            <svg
              className="h-5 w-5 animate-spin text-clinical-500"
              viewBox="0 0 24 24"
              fill="none"
              aria-hidden="true"
            >
              <circle
                className="opacity-25"
                cx="12"
                cy="12"
                r="10"
                stroke="currentColor"
                strokeWidth="4"
              />
              <path
                className="opacity-75"
                fill="currentColor"
                d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
              />
            </svg>
            Transcribing and extracting clinical data…
          </div>
        </div>
      )}

      {error && (
        <div
          role="alert"
          className="mx-auto mb-8 max-w-2xl rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
        >
          {error}
        </div>
      )}

      {record && (
        <section className="grid gap-6 lg:grid-cols-2">
          <TranscriptColumn record={record} />
          <ClinicalColumn record={record} />
        </section>
      )}
    </main>
  );
}
