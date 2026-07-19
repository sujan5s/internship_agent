"use client";

import { useEffect, useState } from "react";

import { api, ApiError } from "@/lib/api";
import type { Profile, Resume } from "@/lib/types";
import ResumeUpload from "@/components/ResumeUpload";
import {
  Button,
  ChipsInput,
  Field,
  Select,
  TextArea,
  TextInput,
  Toast,
} from "@/components/ui";

type Pair = { question: string; answer: string };

const EMPTY: Profile = {
  full_name: "", phone: "", city: "", current_education: "", college: "",
  degree: "", branch: "", graduation_year: null, skills: [], preferred_domains: [],
  internship_type: "any", preferred_locations: [], expected_stipend_min: null,
  availability: "full-time", start_date: "", duration_months: null, portfolio_url: "",
  github_url: "", linkedin_url: "", cover_letter_base: "", extra_answers: {},
};

export default function ProfilePage() {
  const [form, setForm] = useState<Profile>(EMPTY);
  const [pairs, setPairs] = useState<Pair[]>([]);
  const [resume, setResume] = useState<Resume | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [toast, setToast] = useState<{ message: string; tone: "ok" | "err" } | null>(null);

  useEffect(() => {
    Promise.all([api<Profile>("/profile"), api<Resume | null>("/profile/resume")])
      .then(([p, r]) => {
        setForm({ ...EMPTY, ...p });
        setPairs(Object.entries(p.extra_answers ?? {}).map(([q, a]) => ({ question: q, answer: a })));
        setResume(r);
      })
      .catch(() => setToast({ message: "Failed to load profile", tone: "err" }))
      .finally(() => setLoading(false));
  }, []);

  function set<K extends keyof Profile>(key: K, value: Profile[K]) {
    setForm((f) => ({ ...f, [key]: value }));
  }

  function num(v: string): number | null {
    return v === "" ? null : Number(v);
  }

  useEffect(() => {
    if (toast) {
      const t = setTimeout(() => setToast(null), 2500);
      return () => clearTimeout(t);
    }
  }, [toast]);

  async function save() {
    setSaving(true);
    const extra_answers: Record<string, string> = {};
    for (const { question, answer } of pairs) {
      if (question.trim()) extra_answers[question.trim()] = answer;
    }
    try {
      const saved = await api<Profile>("/profile", {
        method: "PUT",
        body: { ...form, extra_answers },
      });
      setForm({ ...EMPTY, ...saved });
      setToast({ message: "Profile saved", tone: "ok" });
    } catch (err) {
      setToast({
        message: err instanceof ApiError ? err.message : "Save failed",
        tone: "err",
      });
    } finally {
      setSaving(false);
    }
  }

  if (loading) {
    return <p className="text-sm text-neutral-400">Loading…</p>;
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Profile & Resume</h1>
        <p className="mt-1 text-neutral-500">
          Seed data the agent uses to fill applications and ground the LLM.
        </p>
      </div>

      {/* Resume */}
      <section className="rounded-2xl border border-neutral-200 p-6 dark:border-neutral-800">
        <h2 className="mb-4 text-lg font-medium">Resume</h2>
        <ResumeUpload initial={resume} onUploaded={setResume} />
      </section>

      {/* Personal */}
      <section className="rounded-2xl border border-neutral-200 p-6 dark:border-neutral-800">
        <h2 className="mb-4 text-lg font-medium">Personal</h2>
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="Full name">
            <TextInput value={form.full_name ?? ""} onChange={(e) => set("full_name", e.target.value)} />
          </Field>
          <Field label="Phone">
            <TextInput value={form.phone ?? ""} onChange={(e) => set("phone", e.target.value)} />
          </Field>
          <Field label="City">
            <TextInput value={form.city ?? ""} onChange={(e) => set("city", e.target.value)} />
          </Field>
          <Field label="Current education">
            <TextInput value={form.current_education ?? ""} onChange={(e) => set("current_education", e.target.value)} placeholder="e.g. Undergraduate" />
          </Field>
          <Field label="College">
            <TextInput value={form.college ?? ""} onChange={(e) => set("college", e.target.value)} />
          </Field>
          <Field label="Degree">
            <TextInput value={form.degree ?? ""} onChange={(e) => set("degree", e.target.value)} placeholder="e.g. B.Tech" />
          </Field>
          <Field label="Branch">
            <TextInput value={form.branch ?? ""} onChange={(e) => set("branch", e.target.value)} placeholder="e.g. Computer Science" />
          </Field>
          <Field label="Graduation year">
            <TextInput type="number" value={form.graduation_year ?? ""} onChange={(e) => set("graduation_year", num(e.target.value))} />
          </Field>
        </div>
      </section>

      {/* Preferences */}
      <section className="rounded-2xl border border-neutral-200 p-6 dark:border-neutral-800">
        <h2 className="mb-4 text-lg font-medium">Internship preferences</h2>
        <div className="space-y-4">
          <Field label="Skills" hint="Press Enter or comma to add">
            <ChipsInput value={form.skills} onChange={(v) => set("skills", v)} placeholder="Python, React…" />
          </Field>
          <Field label="Preferred domains" hint="Drives which internships are searched">
            <ChipsInput value={form.preferred_domains} onChange={(v) => set("preferred_domains", v)} placeholder="Web Development, Data Science…" />
          </Field>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Internship type">
              <Select value={form.internship_type ?? "any"} onChange={(e) => set("internship_type", e.target.value as Profile["internship_type"])}>
                <option value="any">Any</option>
                <option value="remote">Remote</option>
                <option value="in-office">In-office</option>
              </Select>
            </Field>
            <Field label="Availability">
              <Select value={form.availability ?? "full-time"} onChange={(e) => set("availability", e.target.value as Profile["availability"])}>
                <option value="full-time">Full-time</option>
                <option value="part-time">Part-time</option>
              </Select>
            </Field>
          </div>
          <Field label="Preferred locations">
            <ChipsInput value={form.preferred_locations} onChange={(v) => set("preferred_locations", v)} placeholder="Remote, Bengaluru…" />
          </Field>
          <div className="grid gap-4 sm:grid-cols-3">
            <Field label="Expected stipend (₹/month)">
              <TextInput type="number" value={form.expected_stipend_min ?? ""} onChange={(e) => set("expected_stipend_min", num(e.target.value))} />
            </Field>
            <Field label="Start date">
              <TextInput value={form.start_date ?? ""} onChange={(e) => set("start_date", e.target.value)} placeholder="Immediately / 2026-08" />
            </Field>
            <Field label="Duration (months)">
              <TextInput type="number" value={form.duration_months ?? ""} onChange={(e) => set("duration_months", num(e.target.value))} />
            </Field>
          </div>
        </div>
      </section>

      {/* Links */}
      <section className="rounded-2xl border border-neutral-200 p-6 dark:border-neutral-800">
        <h2 className="mb-4 text-lg font-medium">Links</h2>
        <div className="grid gap-4 sm:grid-cols-3">
          <Field label="Portfolio">
            <TextInput value={form.portfolio_url ?? ""} onChange={(e) => set("portfolio_url", e.target.value)} placeholder="https://" />
          </Field>
          <Field label="GitHub">
            <TextInput value={form.github_url ?? ""} onChange={(e) => set("github_url", e.target.value)} placeholder="https://github.com/…" />
          </Field>
          <Field label="LinkedIn">
            <TextInput value={form.linkedin_url ?? ""} onChange={(e) => set("linkedin_url", e.target.value)} placeholder="https://linkedin.com/in/…" />
          </Field>
        </div>
      </section>

      {/* Answers */}
      <section className="rounded-2xl border border-neutral-200 p-6 dark:border-neutral-800">
        <h2 className="mb-1 text-lg font-medium">Cover letter & pre-seeded answers</h2>
        <p className="mb-4 text-sm text-neutral-500">
          A base cover letter and any question→answer overrides. Pre-seeded answers are used
          verbatim (no LLM call) when a form asks a matching question.
        </p>
        <Field label="Base cover letter (optional)">
          <TextArea rows={4} value={form.cover_letter_base ?? ""} onChange={(e) => set("cover_letter_base", e.target.value)} />
        </Field>

        <div className="mt-4 space-y-3">
          {pairs.map((p, i) => (
            <div key={i} className="grid gap-2 sm:grid-cols-[1fr_1fr_auto]">
              <TextInput
                placeholder="Question"
                value={p.question}
                onChange={(e) =>
                  setPairs((ps) => ps.map((x, j) => (j === i ? { ...x, question: e.target.value } : x)))
                }
              />
              <TextInput
                placeholder="Answer"
                value={p.answer}
                onChange={(e) =>
                  setPairs((ps) => ps.map((x, j) => (j === i ? { ...x, answer: e.target.value } : x)))
                }
              />
              <Button type="button" variant="ghost" onClick={() => setPairs((ps) => ps.filter((_, j) => j !== i))}>
                Remove
              </Button>
            </div>
          ))}
          <Button type="button" variant="ghost" onClick={() => setPairs((ps) => [...ps, { question: "", answer: "" }])}>
            + Add answer
          </Button>
        </div>
      </section>

      <div className="flex justify-end">
        <Button onClick={save} disabled={saving}>
          {saving ? "Saving…" : "Save profile"}
        </Button>
      </div>

      {toast && <Toast message={toast.message} tone={toast.tone} />}
    </div>
  );
}
