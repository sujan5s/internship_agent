"""EventBus — per-run event fan-out.

Each active run has one EventBus that (1) persists every RunEvent to the DB (so the
console replays on reload) and (2) broadcasts JSON frames to subscribed WebSocket
clients. It also carries the pause/resume signal and cancel flag for the run.
"""
from __future__ import annotations

import asyncio
from typing import Any

from ..db import SessionLocal
from ..models import Run, RunEvent

TERMINAL_STATES = {"completed", "failed", "cancelled"}


class EventBus:
    def __init__(self, run_id: int) -> None:
        self.run_id = run_id
        self._subscribers: set[asyncio.Queue] = set()
        self._resume = asyncio.Event()
        self.cancelled = False
        self.task: asyncio.Task | None = None

    # --- WebSocket subscribers ---
    def subscribe(self) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue()
        self._subscribers.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue) -> None:
        self._subscribers.discard(q)

    async def _broadcast(self, payload: dict[str, Any]) -> None:
        for q in list(self._subscribers):
            await q.put(payload)

    # --- Frames ---
    async def emit(self, level: str, message: str, site: str | None = None) -> None:
        async with SessionLocal() as session:
            ev = RunEvent(run_id=self.run_id, level=level, site=site, message=message)
            session.add(ev)
            await session.commit()
            await session.refresh(ev)
            frame = {
                "type": "event",
                "event": {
                    "id": ev.id,
                    "ts": ev.ts.isoformat(),
                    "level": level,
                    "site": site,
                    "message": message,
                },
            }
        await self._broadcast(frame)

    async def emit_state(self, status: str) -> None:
        await self._broadcast({"type": "state", "status": status})

    async def emit_stats(self, stats: dict[str, int]) -> None:
        await self._broadcast({"type": "stats", "stats": stats})

    async def emit_internship(self) -> None:
        # Nudge listeners (Found page) that the internship list changed.
        await self._broadcast({"type": "internship"})

    # --- Pause / resume (CAPTCHA/OTP human-in-the-loop) ---
    def signal_resume(self) -> None:
        self._resume.set()

    async def pause_for_user(
        self, message: str, site: str | None = None, timeout: float = 300.0
    ) -> bool:
        """Emit action_required, flip the run to waiting_user, and block until the user
        clicks Resume (or timeout). Restores the prior status on return."""
        async with SessionLocal() as session:
            run = await session.get(Run, self.run_id)
            prior = run.status
            run.status = "waiting_user"
            await session.commit()

        await self.emit("action_required", message, site)
        await self.emit_state("waiting_user")

        self._resume.clear()
        resumed = True
        try:
            await asyncio.wait_for(self._resume.wait(), timeout)
        except asyncio.TimeoutError:
            resumed = False

        async with SessionLocal() as session:
            run = await session.get(Run, self.run_id)
            run.status = prior
            await session.commit()
        await self.emit_state(prior)

        if self.cancelled:
            await self.emit("warn", "Run cancelled while waiting.", site)
            return False
        if resumed:
            await self.emit("info", "Resumed by user.", site)
        else:
            await self.emit("warn", f"No response in {int(timeout)}s — skipping.", site)
        return resumed


# --- Process-global registry of active runs ---
_buses: dict[int, EventBus] = {}


def create_bus(run_id: int) -> EventBus:
    bus = EventBus(run_id)
    _buses[run_id] = bus
    return bus


def get_bus(run_id: int) -> EventBus | None:
    return _buses.get(run_id)


def remove_bus(run_id: int) -> None:
    _buses.pop(run_id, None)


def active_run_ids() -> list[int]:
    return list(_buses.keys())
