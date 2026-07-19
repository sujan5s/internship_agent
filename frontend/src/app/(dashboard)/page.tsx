"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { api, ApiError } from "@/lib/api";
import type { EventLevel, Run, RunDetail, RunEvent, RunStats, RunStatus } from "@/lib/types";
import { isActive } from "@/lib/types";
import { openRunSocket } from "@/lib/ws";
import { Button, Toast } from "@/components/ui";

const STEPS: { key: RunStatus[]; label: string }[] = [
  { key: ["logging_in"], label: "Login" },
  { key: ["searching", "reviewing"], label: "Search" },
  { key: ["applying"], label: "Apply" },
];

const EMPTY_STATS: RunStats = { found: 0, applied: 0, failed: 0, skipped: 0 };

function phaseIndex(status: RunStatus | undefined): number {
  switch (status) {
    case "logging_in":
      return 0;
    case "searching":
    case "reviewing":
      return 1;
    case "applying":
      return 2;
    case "completed":
    case "failed":
    case "cancelled":
      return 3;
    default:
      return -1;
  }
}

const LEVEL_STYLES: Record<EventLevel, string> = {
  info: "text-neutral-300",
  warn: "text-amber-400",
  error: "text-red-400",
  action_required: "text-indigo-300 font-medium",
};

export default function HomePage() {
  const [runId, setRunId] = useState<number | null>(null);
  const [status, setStatus] = useState<RunStatus | undefined>(undefined);
  const [events, setEvents] = useState<RunEvent[]>([]);
  const [stats, setStats] = useState<RunStats>(EMPTY_STATS);
  const [phase, setPhase] = useState<number>(-1);
  const [starting, setStarting] = useState(false);
  const [toast, setToast] = useState<{ message: string; tone: "ok" | "err" } | null>(null);

  const wsRef = useRef<WebSocket | null>(null);
  const consoleRef = useRef<HTMLDivElement | null>(null);

  const closeWs = useCallback(() => {
    wsRef.current?.close();
    wsRef.current = null;
  }, []);

  const connect = useCallback(
    (id: number) => {
      closeWs();
      const ws = openRunSocket(id, (frame) => {
        if (frame.type === "state") {
          setStatus(frame.status);
          const idx = phaseIndex(frame.status);
          if (idx >= 0) setPhase(idx);
        } else if (frame.type === "event") {
          setEvents((prev) =>
            prev.some((e) => e.id === frame.event.id) ? prev : [...prev, frame.event]
          );
        } else if (frame.type === "stats") {
          setStats(frame.stats);
        }
      });
      wsRef.current = ws;
    },
    [closeWs]
  );

  // Load the latest run on mount; reconnect if it is still active.
  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const runs = await api<Run[]>("/runs");
        if (cancelled || runs.length === 0) return;
        const latest = runs[0];
        const detail = await api<RunDetail>(`/runs/${latest.id}`);
        if (cancelled) return;
        setRunId(detail.id);
        setStatus(detail.status);
        setEvents(detail.events);
        setStats(detail.stats ?? EMPTY_STATS);
        setPhase(phaseIndex(detail.status));
        if (isActive(detail.status)) connect(detail.id);
      } catch {
        /* no runs yet */
      }
    })();
    return () => {
      cancelled = true;
      closeWs();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Auto-scroll console.
  useEffect(() => {
    consoleRef.current?.scrollTo({ top: consoleRef.current.scrollHeight });
  }, [events]);

  useEffect(() => {
    if (toast) {
      const t = setTimeout(() => setToast(null), 3000);
      return () => clearTimeout(t);
    }
  }, [toast]);

  async function start() {
    setStarting(true);
    try {
      const run = await api<Run>("/runs", { method: "POST" });
      setRunId(run.id);
      setStatus(run.status);
      setEvents([]);
      setStats(EMPTY_STATS);
      setPhase(-1);
      connect(run.id);
    } catch (err) {
      setToast({
        message: err instanceof ApiError ? err.message : "Could not start run",
        tone: "err",
      });
    } finally {
      setStarting(false);
    }
  }

  async function stop() {
    if (runId == null) return;
    try {
      await api(`/runs/${runId}/cancel`, { method: "POST" });
      setToast({ message: "Stopping…", tone: "ok" });
    } catch (err) {
      setToast({ message: err instanceof ApiError ? err.message : "Stop failed", tone: "err" });
    }
  }

  async function resume() {
    if (runId == null) return;
    try {
      await api(`/runs/${runId}/resume`, { method: "POST" });
    } catch (err) {
      setToast({ message: err instanceof ApiError ? err.message : "Resume failed", tone: "err" });
    }
  }

  const active = isActive(status);
  const waiting = status === "waiting_user";

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Run</h1>
          <p className="mt-1 text-neutral-500">
            One click logs in, searches your domains, and applies.
          </p>
        </div>
        <div className="flex gap-3">
          {active ? (
            <Button variant="ghost" onClick={stop}>
              Stop
            </Button>
          ) : (
            <Button onClick={start} disabled={starting}>
              {starting ? "Starting…" : "▶ Start"}
            </Button>
          )}
        </div>
      </div>

      {/* Stepper */}
      <div className="flex items-center gap-2">
        {STEPS.map((step, i) => {
          const done = phase > i || status === "completed";
          const current = phase === i && active;
          return (
            <div key={step.label} className="flex flex-1 items-center gap-2">
              <div
                className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-sm ${
                  done
                    ? "bg-green-600 text-white"
                    : current
                      ? "bg-indigo-600 text-white"
                      : "bg-neutral-200 text-neutral-500 dark:bg-neutral-800"
                }`}
              >
                {done ? "✓" : i + 1}
              </div>
              <span className={`text-sm ${current ? "font-medium" : "text-neutral-500"}`}>
                {step.label}
              </span>
              {i < STEPS.length - 1 && (
                <div className="mx-1 h-px flex-1 bg-neutral-200 dark:bg-neutral-800" />
              )}
            </div>
          );
        })}
        <span className="ml-2 rounded-full bg-neutral-100 px-3 py-1 text-xs text-neutral-600 dark:bg-neutral-800 dark:text-neutral-300">
          {status ?? "idle"}
        </span>
      </div>

      {/* Waiting banner */}
      {waiting && (
        <div className="flex items-center justify-between rounded-xl border border-indigo-300 bg-indigo-50 px-4 py-3 dark:border-indigo-800 dark:bg-indigo-950/40">
          <p className="text-sm text-indigo-800 dark:text-indigo-200">
            Action needed — solve the CAPTCHA/OTP in the browser window, then resume.
          </p>
          <Button onClick={resume}>Resume</Button>
        </div>
      )}

      {/* Counters */}
      <div className="grid grid-cols-4 gap-3">
        {(
          [
            ["Found", stats.found, "text-neutral-900 dark:text-neutral-100"],
            ["Applied", stats.applied, "text-green-600"],
            ["Failed", stats.failed, "text-red-600"],
            ["Skipped", stats.skipped, "text-amber-600"],
          ] as const
        ).map(([label, value, cls]) => (
          <div
            key={label}
            className="rounded-xl border border-neutral-200 p-4 text-center dark:border-neutral-800"
          >
            <div className={`text-2xl font-semibold ${cls}`}>{value}</div>
            <div className="text-xs text-neutral-500">{label}</div>
          </div>
        ))}
      </div>

      {/* Console */}
      <div>
        <p className="mb-1 text-xs font-medium text-neutral-500">Live console</p>
        <div
          ref={consoleRef}
          className="h-80 overflow-auto rounded-xl bg-neutral-950 p-4 font-mono text-xs leading-relaxed"
        >
          {events.length === 0 ? (
            <p className="text-neutral-600">No activity yet. Press Start.</p>
          ) : (
            events.map((e) => (
              <div key={e.id} className="flex gap-2">
                <span className="shrink-0 text-neutral-600">
                  {new Date(e.ts).toLocaleTimeString()}
                </span>
                {e.site && <span className="shrink-0 text-neutral-500">[{e.site}]</span>}
                <span className={LEVEL_STYLES[e.level]}>{e.message}</span>
              </div>
            ))
          )}
        </div>
      </div>

      {toast && <Toast message={toast.message} tone={toast.tone} />}
    </div>
  );
}
