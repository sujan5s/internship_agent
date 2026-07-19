"""FastAPI application entrypoint.

IMPORTANT (Windows): Playwright drives a subprocess-based browser, which requires the
Proactor event loop. Set the policy at import time — before uvicorn creates the loop.
"""
from __future__ import annotations

import asyncio
import sys

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import settings
from .db import init_db
from .routers import auth

# backend/data/screenshots (gitignored). Created at import time so StaticFiles can mount it.
BACKEND_ROOT = os.path.dirname(os.path.dirname(__file__))
SCREENSHOTS_DIR = os.path.join(BACKEND_ROOT, "data", "screenshots")
os.makedirs(SCREENSHOTS_DIR, exist_ok=True)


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


@app.get("/api/health")
async def health() -> dict:
    return {"status": "ok", "service": "internagent", "version": app.version}
