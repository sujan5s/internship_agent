"""Run lifecycle state machine (ARCHITECTURE §6).

Runs as an asyncio background task inside the FastAPI process. One run at a time.
Phase 3 wires every site to the MockSiteAdapter; Phase 4 swaps in real adapters via
the registry below.
"""
from __future__ import annotations

import asyncio
import random
from datetime import datetime, timezone

from sqlalchemy import select

from ..db import SessionLocal
from ..models import (
    Application,
    Internship,
    Notification,
    Profile,
    Resume,
    Run,
    Settings,
    SiteCredential,
)
from ..security import decrypt_secret
from .events import EventBus, get_bus, remove_bus
from .sites.base import DecryptedCreds, InternshipRef
from .sites.mock import MockSiteAdapter

# Phase 4 replaces MockSiteAdapter per key with the real adapter classes.
SITE_ADAPTERS: dict[str, type] = {}


def _now() -> datetime:
    return datetime.now(timezone.utc)


async def _set_status(run_id: int, status: str, bus: EventBus) -> None:
    async with SessionLocal() as session:
        run = await session.get(Run, run_id)
        run.status = status
        if status == "logging_in" and run.started_at is None:
            run.started_at = _now()
        if status in {"completed", "failed", "cancelled"}:
            run.finished_at = _now()
        await session.commit()
    await bus.emit_state(status)


async def _save_stats(run_id: int, stats: dict[str, int], bus: EventBus) -> None:
    async with SessionLocal() as session:
        run = await session.get(Run, run_id)
        run.stats = dict(stats)
        await session.commit()
    await bus.emit_stats(stats)


async def execute(run_id: int, user_id: int) -> None:
    bus = get_bus(run_id)
    if bus is None:
        bus = EventBus(run_id)  # defensive; normally created by the router

    stats = {"found": 0, "applied": 0, "failed": 0, "skipped": 0}
    browser = None
    pw = None

    try:
        # --- Setup ---
        async with SessionLocal() as session:
            profile = (
                await session.execute(select(Profile).where(Profile.user_id == user_id))
            ).scalar_one_or_none()
            resume = (
                await session.execute(
                    select(Resume)
                    .where(Resume.user_id == user_id)
                    .order_by(Resume.created_at.desc(), Resume.id.desc())
                )
            ).scalars().first()
            cred_rows = (
                await session.execute(
                    select(SiteCredential).where(SiteCredential.user_id == user_id)
                )
            ).scalars().all()
            settings_row = (
                await session.execute(select(Settings).where(Settings.user_id == user_id))
            ).scalar_one_or_none()

            creds = [
                DecryptedCreds(
                    site=c.site,
                    username=c.username,
                    password=decrypt_secret(c.password_encrypted),
                )
                for c in cred_rows
            ]

        headless = settings_row.headless if settings_row else False
        dry_run = settings_row.dry_run if settings_row else True
        apply_cap = settings_row.max_applications_per_run if settings_row else 10

        await bus.emit("info", "Run started.")
        if dry_run:
            await bus.emit("info", "Dry-run is ON — forms are filled but never submitted.")

        # --- Launch browser ---
        from playwright.async_api import async_playwright

        pw = await async_playwright().start()
        browser = await pw.chromium.launch(headless=headless)

        # Build one adapter (+context) per site with credentials. First site pauses once.
        adapters = []
        for idx, cred in enumerate(creds):
            context = await browser.new_context()
            adapter_cls = SITE_ADAPTERS.get(cred.site, MockSiteAdapter)
            kwargs = {}
            if adapter_cls is MockSiteAdapter:
                kwargs["emit_action_required"] = idx == 0
            adapter = adapter_cls(context, profile, resume, cred, bus, **kwargs)
            adapters.append((cred.site, adapter))

        # --- Login phase (sequential) ---
        await _set_status(run_id, "logging_in", bus)
        logged_in = []
        for site, adapter in adapters:
            if bus.cancelled:
                break
            try:
                await adapter.login()
                logged_in.append((site, adapter))
            except Exception as exc:  # includes InvalidCredentials
                await bus.emit("warn", f"Login failed on {site}: {exc}", site)
                async with SessionLocal() as session:
                    row = (
                        await session.execute(
                            select(SiteCredential).where(
                                SiteCredential.user_id == user_id,
                                SiteCredential.site == site,
                            )
                        )
                    ).scalar_one_or_none()
                    if row:
                        row.is_valid = False
                        await session.commit()

        if bus.cancelled:
            raise _Cancelled()

        # --- Search phase (sequential) ---
        await _set_status(run_id, "searching", bus)
        apply_targets: list[tuple[object, InternshipRef]] = []
        for site, adapter in logged_in:
            if bus.cancelled:
                break
            listings = await adapter.search()
            for fi in listings:
                ref = await _persist_found(user_id, run_id, fi)
                if ref is not None:
                    apply_targets.append((adapter, ref))
                    stats["found"] += 1
            await bus.emit("info", f"Found {len(listings)} listings on {site}.", site)
            await bus.emit_internship()
            await _save_stats(run_id, stats, bus)

        if bus.cancelled:
            raise _Cancelled()

        # --- Apply phase ---
        await _set_status(run_id, "applying", bus)
        for adapter, ref in apply_targets:
            if bus.cancelled:
                break
            if stats["applied"] >= apply_cap:
                await _mark_internship(ref.id, "skipped_limit", "Per-run apply cap reached")
                stats["skipped"] += 1
                await _save_stats(run_id, stats, bus)
                continue

            await _mark_internship(ref.id, "applying", None)
            await bus.emit_internship()
            try:
                result = await adapter.apply(ref)
            except Exception as exc:
                await bus.emit("error", f"Apply failed: {ref.title} — {exc}", ref.site)
                await _mark_internship(ref.id, "failed", str(exc)[:250])
                stats["failed"] += 1
                await _save_stats(run_id, stats, bus)
                continue

            if result.ok:
                await _record_application(user_id, run_id, ref, result)
                await _mark_internship(ref.id, "applied", None)
                stats["applied"] += 1
                await bus.emit(
                    "info", f"Applied to {ref.title} @ {ref.company}.", ref.site
                )
            else:
                reason = result.skip_reason or "skipped"
                status = "skipped_external" if reason == "external_redirect" else "failed"
                await _mark_internship(ref.id, status, reason)
                stats["skipped" if status == "skipped_external" else "failed"] += 1
            await bus.emit_internship()
            await _save_stats(run_id, stats, bus)

            # Human-like pacing between applications (short for the Phase 3 mock;
            # Phase 6 uses random.uniform(20, 45) for real sites).
            await asyncio.sleep(random.uniform(0.3, 0.8))

        if bus.cancelled:
            raise _Cancelled()

        # --- Finish ---
        await _save_stats(run_id, stats, bus)
        await _set_status(run_id, "completed", bus)
        await bus.emit(
            "info",
            f"Run complete — applied {stats['applied']}, "
            f"failed {stats['failed']}, skipped {stats['skipped']}.",
        )
        await _notify(user_id, "run_done", "Run complete", _summary(stats))

    except _Cancelled:
        await _save_stats(run_id, stats, bus)
        await _set_status(run_id, "cancelled", bus)
        await bus.emit("warn", "Run cancelled by user.")
    except Exception as exc:  # unhandled -> failed
        async with SessionLocal() as session:
            run = await session.get(Run, run_id)
            if run:
                run.error = str(exc)[:1000]
                await session.commit()
        await _set_status(run_id, "failed", bus)
        await bus.emit("error", f"Run failed: {exc}")
        await _notify(user_id, "error", "Run failed", str(exc)[:250])
    finally:
        if browser is not None:
            try:
                await browser.close()
            except Exception:
                pass
        if pw is not None:
            try:
                await pw.stop()
            except Exception:
                pass
        remove_bus(run_id)


class _Cancelled(Exception):
    pass


def _summary(stats: dict[str, int]) -> str:
    return (
        f"Found {stats['found']}, applied {stats['applied']}, "
        f"failed {stats['failed']}, skipped {stats['skipped']}."
    )


async def _persist_found(user_id: int, run_id: int, fi) -> InternshipRef | None:
    """Insert or re-attach a found internship. Returns a ref to apply to, or None if
    it was already applied in a previous run (never re-apply)."""
    async with SessionLocal() as session:
        existing = (
            await session.execute(
                select(Internship).where(
                    Internship.site == fi.site, Internship.external_id == fi.external_id
                )
            )
        ).scalar_one_or_none()
        if existing is not None:
            if existing.status == "applied":
                return None
            existing.run_id = run_id
            existing.status = "found"
            existing.skip_reason = None
            await session.commit()
            return InternshipRef(
                id=existing.id, site=existing.site, external_id=existing.external_id,
                title=existing.title, company=existing.company, url=existing.url,
            )

        row = Internship(
            user_id=user_id, run_id=run_id, site=fi.site, external_id=fi.external_id,
            title=fi.title, company=fi.company, url=fi.url, location=fi.location,
            stipend=fi.stipend, duration=fi.duration, apply_by=fi.apply_by, status="found",
        )
        session.add(row)
        await session.commit()
        await session.refresh(row)
        return InternshipRef(
            id=row.id, site=row.site, external_id=row.external_id,
            title=row.title, company=row.company, url=row.url,
        )


async def _mark_internship(internship_id: int, status: str, skip_reason: str | None) -> None:
    async with SessionLocal() as session:
        row = await session.get(Internship, internship_id)
        if row:
            row.status = status
            row.skip_reason = skip_reason
            await session.commit()


async def _record_application(user_id: int, run_id: int, ref: InternshipRef, result) -> None:
    async with SessionLocal() as session:
        app = Application(
            user_id=user_id,
            internship_id=ref.id,
            run_id=run_id,
            screenshot_path=result.screenshot_path,
            submitted_at=_now(),
            qa_log=result.qa_log,
        )
        session.add(app)
        note = Notification(
            user_id=user_id,
            type="applied",
            title=f"Applied: {ref.title}",
            body=f"{ref.title} @ {ref.company} ({ref.site})",
            internship_id=ref.id,
        )
        session.add(note)
        await session.commit()


async def _notify(user_id: int, type_: str, title: str, body: str) -> None:
    async with SessionLocal() as session:
        session.add(Notification(user_id=user_id, type=type_, title=title, body=body))
        await session.commit()
