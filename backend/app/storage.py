"""Filesystem paths for gitignored runtime data (backend/data/*)."""
from __future__ import annotations

import os

# app/storage.py -> app -> backend
BACKEND_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BACKEND_ROOT, "data")
RESUMES_DIR = os.path.join(DATA_DIR, "resumes")
SCREENSHOTS_DIR = os.path.join(DATA_DIR, "screenshots")
ERROR_SHOTS_DIR = os.path.join(SCREENSHOTS_DIR, "errors")
STORAGE_STATE_DIR = os.path.join(DATA_DIR, "storage_state")

for _d in (DATA_DIR, RESUMES_DIR, SCREENSHOTS_DIR, ERROR_SHOTS_DIR, STORAGE_STATE_DIR):
    os.makedirs(_d, exist_ok=True)
