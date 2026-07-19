"""FastAPI application entrypoint.

IMPORTANT (Windows): Playwright drives a subprocess-based browser, which requires the
Proactor event loop. Set the policy at import time — before uvicorn creates the loop.
"""
from __future__ import annotations

import asyncio
import sys

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import settings
from .db import init_db
from .routers import auth, credentials, internships, profile, runs, settings_router
from .storage import SCREENSHOTS_DIR  # created at import time so StaticFiles can mount it


async def _sweep_orphaned_runs() -> None:
    """A run left non-terminal by a previous process can never resume — its in-memory
    orchestrator/EventBus is gone. Mark such runs failed on startup."""
    from datetime import datetime, timezone

    from sqlalchemy import select, update

    from .db import SessionLocal
    from .agent.events import TERMINAL_STATES
    from .models import Run

    async with SessionLocal() as session:
        result = await session.execute(
            select(Run.id).where(Run.status.notin_(TERMINAL_STATES))
        )
        orphan_ids = [r[0] for r in result.all()]
        if orphan_ids:
            await session.execute(
                update(Run)
                .where(Run.id.in_(orphan_ids))
                .values(
                    status="failed",
                    error="Interrupted by a server restart.",
                    finished_at=datetime.now(timezone.utc),
                )
            )
            await session.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    await _sweep_orphaned_runs()
    yield


app = FastAPI(title="InternAgent API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static screenshots (Phase 0: directory exists; auth middleware added later).
app.mount("/screenshots", StaticFiles(directory=SCREENSHOTS_DIR), name="screenshots")

app.include_router(auth.router)
app.include_router(profile.router)
app.include_router(credentials.router)
app.include_router(settings_router.router)
app.include_router(runs.router)
app.include_router(internships.router)
app.include_router(runs.ws_router)  # /ws/runs/{id} (no /api prefix)


@app.get("/api/health")
async def health() -> dict:
    return {"status": "ok", "service": "internagent", "version": app.version}
