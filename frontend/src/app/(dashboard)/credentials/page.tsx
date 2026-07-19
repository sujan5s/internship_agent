"use client";

import { useEffect, useState } from "react";

import { api, ApiError } from "@/lib/api";
import { SITES, type Credential, type Site } from "@/lib/types";
import { Button, Field, TextInput, Toast } from "@/components/ui";

function SiteCard({
  site,
  label,
  help,
  existing,
  onSaved,
}: {
  site: Site;
  label: string;
  help: string;
  existing: Credential | undefined;
  onSaved: (c: Credential) => void;
}) {
  const [username, setUsername] = useState(existing?.username ?? "");
  const [password, setPassword] = useState("");
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  async function save() {
    setErr(null);
    setSaving(true);
    try {
      const c = await api<Credential>("/credentials", {
        method: "PUT",
        body: { site, username, password },
      });
      setPassword("");
      onSaved(c);
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : "Save failed");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="rounded-2xl border border-neutral-200 p-6 dark:border-neutral-800">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <h2 className="text-lg font-medium">{label}</h2>
          <p className="text-xs text-neutral-500">{help}</p>
        </div>
        {existing ? (
          existing.is_valid ? (
            <span className="rounded-full bg-green-100 px-2 py-0.5 text-xs text-green-700 dark:bg-green-950 dark:text-green-300">
              Saved
            </span>
          ) : (
            <span className="rounded-full bg-red-100 px-2 py-0.5 text-xs text-red-700 dark:bg-red-950 dark:text-red-300">
              Login failed
            </span>
          )
        ) : (
          <span className="rounded-full bg-neutral-100 px-2 py-0.5 text-xs text-neutral-500 dark:bg-neutral-800">
            Not set
          </span>
        )}
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <Field label="Username / email">
          <TextInput value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="off" />
        </Field>
        <Field
          label="Password"
          hint={existing ? "Stored (encrypted). Enter to replace." : "Encrypted at rest."}
        >
          <TextInput
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder={existing ? existing.password_masked : ""}
            autoComplete="new-password"
          />
        </Field>
      </div>

      {err && <p className="mt-2 text-sm text-red-600">{err}</p>}

      <div className="mt-4 flex items-center gap-3">
        <Button onClick={save} disabled={saving || !username || !password}>
          {saving ? "Saving…" : "Save"}
        </Button>
        {/* Test login is enabled in Phase 4 (needs the site adapter). */}
        <Button variant="ghost" disabled title="Available after the adapter lands (Phase 4)">
          Test login
        </Button>
      </div>
    </div>
  );
}

export default function CredentialsPage() {
  const [creds, setCreds] = useState<Credential[]>([]);
  const [loading, setLoading] = useState(true);
  const [toast, setToast] = useState<{ message: string; tone: "ok" | "err" } | null>(null);

  useEffect(() => {
    api<Credential[]>("/credentials")
      .then(setCreds)
      .catch(() => setToast({ message: "Failed to load credentials", tone: "err" }))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (toast) {
      const t = setTimeout(() => setToast(null), 2500);
      return () => clearTimeout(t);
    }
  }, [toast]);

  function onSaved(c: Credential) {
    setCreds((prev) => {
      const others = prev.filter((x) => x.site !== c.site);
      return [...others, c];
    });
    setToast({ message: "Credentials saved", tone: "ok" });
  }

  if (loading) return <p className="text-sm text-neutral-400">Loading…</p>;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Credentials</h1>
        <p className="mt-1 text-neutral-500">
          Site logins. Passwords are encrypted at rest and never shown again.
        </p>
      </div>

      {SITES.map((s) => (
        <SiteCard
          key={s.key}
          site={s.key}
          label={s.label}
          help={s.help}
          existing={creds.find((c) => c.site === s.key)}
          onSaved={onSaved}
        />
      ))}

      {toast && <Toast message={toast.message} tone={toast.tone} />}
    </div>
  );
}
