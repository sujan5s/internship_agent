"use client";

import { useRef, useState } from "react";

import { api, ApiError } from "@/lib/api";
import type { Resume } from "@/lib/types";
import { Button } from "@/components/ui";

export default function ResumeUpload({
  initial,
  onUploaded,
}: {
  initial: Resume | null;
  onUploaded?: (r: Resume) => void;
}) {
  const [resume, setResume] = useState<Resume | null>(initial);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  async function upload(file: File) {
    setError(null);
    setBusy(true);
    try {
      const fd = new FormData();
      fd.append("file", file);
      const r = await api<Resume>("/profile/resume", { method: "POST", body: fd });
      setResume(r);
      onUploaded?.(r);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Upload failed");
    } finally {
      setBusy(false);
    }
  }

  const charCount = resume?.parsed_text?.length ?? 0;
  const scanned = resume !== null && charCount < 200;

  return (
    <div>
      <div
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault();
          const f = e.dataTransfer.files?.[0];
          if (f) upload(f);
        }}
        className="rounded-xl border-2 border-dashed border-neutral-300 px-6 py-8 text-center dark:border-neutral-700"
      >
        <p className="text-sm text-neutral-500">
          Drag a PDF or DOCX here, or
        </p>
        <div className="mt-3">
          <Button
            type="button"
            variant="ghost"
            disabled={busy}
            onClick={() => inputRef.current?.click()}
          >
            {busy ? "Uploading…" : "Choose file"}
          </Button>
        </div>
        <input
          ref={inputRef}
          type="file"
          accept=".pdf,.docx"
          className="hidden"
          onChange={(e) => {
            const f = e.target.files?.[0];
            if (f) upload(f);
            e.target.value = "";
          }}
        />
      </div>

      {error && <p className="mt-2 text-sm text-red-600">{error}</p>}

      {resume && (
        <div className="mt-4">
          <div className="flex items-center justify-between text-sm">
            <span className="font-medium">{resume.original_filename}</span>
            <span className="text-neutral-500">{charCount.toLocaleString()} chars extracted</span>
          </div>
          {scanned && (
            <p className="mt-2 rounded-lg bg-amber-50 px-3 py-2 text-xs text-amber-700 dark:bg-amber-950/40">
              Very little text was extracted — this may be a scanned/image PDF. The agent
              answers questions from this text, so consider uploading a text-based resume.
            </p>
          )}
          <p className="mt-3 mb-1 text-xs font-medium text-neutral-500">
            Extracted text preview
          </p>
          <pre className="max-h-64 overflow-auto whitespace-pre-wrap rounded-lg border border-neutral-200 bg-neutral-50 p-3 text-xs text-neutral-700 dark:border-neutral-800 dark:bg-neutral-900 dark:text-neutral-300">
            {resume.parsed_text || "(empty)"}
          </pre>
        </div>
      )}
    </div>
  );
}
