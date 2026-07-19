import { API_BASE, getToken } from "./api";
import type { RunEvent, RunStats, RunStatus } from "./types";

export type RunFrame =
  | { type: "state"; status: RunStatus }
  | { type: "event"; event: RunEvent }
  | { type: "stats"; stats: RunStats }
  | { type: "internship" };

/** Open a WebSocket to the live run stream. Caller owns closing it. */
export function openRunSocket(
  runId: number,
  onFrame: (frame: RunFrame) => void
): WebSocket {
  const wsBase = API_BASE.replace(/^http/, "ws");
  const token = getToken() ?? "";
  const ws = new WebSocket(`${wsBase}/ws/runs/${runId}?token=${encodeURIComponent(token)}`);
  ws.onmessage = (e) => {
    try {
      onFrame(JSON.parse(e.data) as RunFrame);
    } catch {
      /* ignore malformed frame */
    }
  };
  return ws;
}
