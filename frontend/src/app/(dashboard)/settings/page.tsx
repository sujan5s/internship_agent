"use client";

import { useEffect, useState } from "react";

import { api, ApiError } from "@/lib/api";
import type { Settings } from "@/lib/types";
import { Button, Field, TextInput, Toast } from "@/components/ui";

function Toggle({
  label,
  hint,
  checked,
  onChange,
}: {
  label: string;
  hint: string;
  checked: boolean;
  onChange: (v: boolean) => void;
}) {
  return (
    <div className="flex items-center justify-between gap-4 py-3">
      <div>
        <p className="text-sm font-medium">{label}</p>
        <p className="text-xs text-neutral-500">{hint}</p>
      </div>
      <button
        type="button"
        onClick={() => onChange(!checked)}
        className={`relative h-6 w-11 shrink-0 rounded-full transition-colors ${
          checked ? "bg-indigo-600" : "bg-neutral-300 dark:bg-neutral-700"
        }`}
        aria-pressed={checked}
      >
        <span
          className={`absolute top-0.5 h-5 w-5 rounded-full bg-white transition-transform ${
            checked ? "translate-x-5" : "translate-x-0.5"
          }`}
        />
      </button>
    </div>
  );
}

export default function SettingsPage() {
  const [s, setS] = useState<Settings | null>(null);
  const [saving, setSaving] = useState(false);
  const [toast, setToast] = useState<{ message: string; tone: "ok" | "err" } | null>(null);

  useEffect(() => {
    api<Settings>("/settings")
      .then(setS)
      .catch(() => setToast({ message: "Failed to load settings", tone: "err" }));
  }, []);

  useEffect(() => {
    if (toast) {
      const t = setTimeout(() => setToast(null), 2500);
      return () => clearTimeout(t);
    }
  }, [toast]);

  function set<K extends keyof Settings>(key: K, value: Settings[K]) {
    setS((prev) => (prev ? { ...prev, [key]: value } : prev));
  }

  async function save() {
    if (!s) return;
    setSaving(true);
    try {
      const saved = await api<Settings>("/settings", { method: "PUT", body: s });
      setS(saved);
      setToast({ message: "Settings saved", tone: "ok" });
    } catch (err) {
      setToast({ message: err instanceof ApiError ? err.message : "Save failed", tone: "err" });
    } finally {
      setSaving(false);
    }
  }

  if (!s) return <p className="text-sm text-neutral-400">Loading…</p>;

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Settings</h1>
        <p className="mt-1 text-neutral-500">Run limits and safety toggles.</p>
      </div>

      <section className="rounded-2xl border border-neutral-200 p-6 dark:border-neutral-800">
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="Max applications per run" hint="Per-run apply cap (1–100)">
            <TextInput
              type="number"
              min={1}
              max={100}
              value={s.max_applications_per_run}
              onChange={(e) => set("max_applications_per_run", Number(e.target.value))}
            />
          </Field>
          <Field label="Max results per site" hint="Search cap per site (1–200)">
            <TextInput
              type="number"
              min={1}
              max={200}
              value={s.max_results_per_site}
              onChange={(e) => set("max_results_per_site", Number(e.target.value))}
            />
          </Field>
        </div>

        <div className="mt-2 divide-y divide-neutral-200 dark:divide-neutral-800">
          <Toggle
            label="Dry run"
            hint="Fill every form but never click final submit — screenshots the filled form instead. Recommended while testing."
            checked={s.dry_run}
            onChange={(v) => set("dry_run", v)}
          />
          <Toggle
            label="Headless browser"
            hint="Off = visible browser so you can solve CAPTCHAs. On = hidden (not recommended)."
            checked={s.headless}
            onChange={(v) => set("headless", v)}
          />
        </div>
      </section>

      <div className="flex justify-end">
        <Button onClick={save} disabled={saving}>
          {saving ? "Saving…" : "Save settings"}
        </Button>
      </div>

      {toast && <Toast message={toast.message} tone={toast.tone} />}
    </div>
  );
}
