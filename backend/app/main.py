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
from .routers import auth, credentials, profile, settings_router
from .storage import SCREENSHOTS_DIR  # created at import time so StaticFiles can mount it


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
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


@app.get("/api/health")
async def health() -> dict:
    return {"status": "ok", "service": "internagent", "version": app.version}
