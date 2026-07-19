"""MockSiteAdapter — fake login/search/apply for Phase 3 (no real sites).

Exercises the full orchestrator + event/WS pipeline: a 2s login (optionally pausing
once for action_required), 5 hardcoded listings, and an apply that produces a real
PNG screenshot via Playwright.
"""
from __future__ import annotations

import asyncio
import os
import time

from ...storage import SCREENSHOTS_DIR
from .base import ApplyResult, BaseSiteAdapter, FoundInternship, InternshipRef

_ROLES = ["Backend", "Frontend", "Data Science", "Machine Learning", "DevOps"]


class MockSiteAdapter(BaseSiteAdapter):
    def __init__(self, *args, emit_action_required: bool = False, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.site = self.creds.site
        self._emit_action_required = emit_action_required

    async def login(self) -> None:
        await self.events.emit("info", f"Logging in to {self.site} (mock)…", self.site)
        await asyncio.sleep(2)
        if self._emit_action_required:
            await self.events.pause_for_user(
                "Solve the CAPTCHA in the browser window, then click Resume.",
                site=self.site,
            )
        await self.events.emit("info", f"Logged in to {self.site}.", self.site)

    async def search(self) -> list[FoundInternship]:
        await self.events.emit("info", f"Searching {self.site} (mock)…", self.site)
        await asyncio.sleep(1)
        listings: list[FoundInternship] = []
        for i, role in enumerate(_ROLES, start=1):
            listings.append(
                FoundInternship(
                    site=self.site,
                    external_id=f"{self.site}-mock-{i}",
                    title=f"{role} Intern",
                    company=f"Mock Company {i}",
                    url="https://example.com",
                    location="Remote",
                    stipend=f"₹{10000 + i * 2000}/month",
                    duration="3 months",
                    apply_by="2026-08-31",
                )
            )
        return listings

    async def apply(self, internship: InternshipRef) -> ApplyResult:
        await self.events.emit(
            "info",
            f"Applying to {internship.title} @ {internship.company} (mock)…",
            self.site,
        )
        await asyncio.sleep(1)

        filename = f"{self.site}_{internship.external_id}_{int(time.time() * 1000)}.png"
        path = os.path.join(SCREENSHOTS_DIR, filename)
        page = await self.context.new_page()
        try:
            try:
                await page.goto("https://example.com", wait_until="load", timeout=15000)
            except Exception:
                # Offline fallback so the mock still yields a screenshot.
                await page.set_content(
                    f"<h1>Mock application submitted</h1>"
                    f"<p>{internship.title} @ {internship.company}</p>"
                )
            await page.screenshot(path=path, full_page=True)
        finally:
            await page.close()

        qa_log = [
            {
                "question": "Why should we hire you?",
                "answer": "This is a mock answer generated in dry-run mode.",
                "source": "llm",
            }
        ]
        return ApplyResult(ok=True, screenshot_path=filename, qa_log=qa_log)
