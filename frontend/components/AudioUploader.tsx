"use client";

import { useCallback, useRef, useState } from "react";

const ALLOWED_EXTENSIONS = new Set([
  ".wav",
  ".mp3",
  ".m4a",
  ".ogg",
  ".webm",
  ".flac",
  ".aac",
]);

const BLOCKED_EXTENSIONS = new Set([
  ".exe",
  ".bat",
  ".cmd",
  ".sh",
  ".ps1",
  ".dll",
  ".scr",
  ".com",
  ".msi",
]);

const MAX_SIZE_MB = 25;
const MAX_SIZE_BYTES = MAX_SIZE_MB * 1024 * 1024;

interface AudioUploaderProps {
  onUpload: (file: File) => void;
  isProcessing: boolean;
}

function getExtension(name: string): string {
  const dot = name.lastIndexOf(".");
  return dot >= 0 ? name.slice(dot).toLowerCase() : "";
}

function validateFile(file: File): string | null {
  const ext = getExtension(file.name);

  if (BLOCKED_EXTENSIONS.has(ext)) {
    return `Blocked file type: ${ext}. Executable files are not permitted.`;
  }

  if (!ALLOWED_EXTENSIONS.has(ext)) {
    return `Unsupported format "${ext}". Allowed: ${[...ALLOWED_EXTENSIONS].join(", ")}`;
  }

  if (file.size > MAX_SIZE_BYTES) {
    return `File exceeds ${MAX_SIZE_MB} MB limit.`;
  }

  if (file.size === 0) {
    return "File is empty.";
  }

  return null;
}

export default function AudioUploader({
  onUpload,
  isProcessing,
}: AudioUploaderProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [validationError, setValidationError] = useState<string | null>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  const handleFile = useCallback(
    (file: File) => {
      const error = validateFile(file);
      if (error) {
        setValidationError(error);
        setSelectedFile(null);
        return;
      }
      setValidationError(null);
      setSelectedFile(file);
      onUpload(file);
    },
    [onUpload],
  );

  const onDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setIsDragging(false);
      const file = e.dataTransfer.files[0];
      if (file) handleFile(file);
    },
    [handleFile],
  );

  const onDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  }, []);

  const onDragLeave = useCallback(() => setIsDragging(false), []);

  const onInputChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (file) handleFile(file);
    },
    [handleFile],
  );

  return (
    <div className="space-y-3">
      <div
        role="button"
        tabIndex={0}
        aria-label="Upload patient intake audio"
        onDrop={onDrop}
        onDragOver={onDragOver}
        onDragLeave={onDragLeave}
        onClick={() => !isProcessing && inputRef.current?.click()}
        onKeyDown={(e) => {
          if (e.key === "Enter" || e.key === " ") {
            e.preventDefault();
            if (!isProcessing) inputRef.current?.click();
          }
        }}
        className={`
          relative flex cursor-pointer flex-col items-center justify-center
          rounded-xl border-2 border-dashed px-6 py-12 transition-colors
          ${isDragging ? "border-clinical-500 bg-clinical-50" : "border-slate-300 bg-white hover:border-clinical-400 hover:bg-slate-50"}
          ${isProcessing ? "pointer-events-none opacity-60" : ""}
        `}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".wav,.mp3,.m4a,.ogg,.webm,.flac,.aac,audio/*"
          className="hidden"
          disabled={isProcessing}
          onChange={onInputChange}
        />

        <svg
          className="mb-4 h-12 w-12 text-clinical-500"
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
          aria-hidden="true"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={1.5}
            d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z"
          />
        </svg>

        <p className="text-base font-medium text-slate-700">
          {isProcessing
            ? "Processing intake…"
            : "Drag & drop patient audio, or click to browse"}
        </p>
        <p className="mt-1 text-sm text-slate-500">
          WAV, MP3, M4A, OGG, WEBM, FLAC, AAC — max {MAX_SIZE_MB} MB
        </p>
        <p className="mt-2 text-xs text-slate-400">
          Executable files (.exe, .bat, etc.) are blocked
        </p>
      </div>

      {validationError && (
        <div
          role="alert"
          className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
        >
          {validationError}
        </div>
      )}

      {selectedFile && !validationError && !isProcessing && (
        <div className="rounded-lg border border-green-200 bg-green-50 px-4 py-3 text-sm text-green-800">
          Selected: <span className="font-medium">{selectedFile.name}</span> (
          {(selectedFile.size / 1024 / 1024).toFixed(2)} MB)
        </div>
      )}
    </div>
  );
}
