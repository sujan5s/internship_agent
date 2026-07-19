"""Runs: start / history / status+events / cancel / resume, plus the live WebSocket."""
from __future__ import annotations

import asyncio

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    WebSocket,
    WebSocketDisconnect,
    status,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..agent import orchestrator
from ..agent.events import TERMINAL_STATES, create_bus, get_bus
from ..db import SessionLocal, get_session
from ..deps import get_current_user
from ..models import Profile, Resume, Run, RunEvent, SiteCredential, User
from ..schemas import RunDetail, RunEventOut, RunOut
from ..security import decode_access_token

router = APIRouter(prefix="/api/runs", tags=["runs"])


async def _active_run(session: AsyncSession, user_id: int) -> Run | None:
    result = await session.execute(
        select(Run)
        .where(Run.user_id == user_id, Run.status.notin_(TERMINAL_STATES))
        .order_by(Run.id.desc())
    )
    return result.scalars().first()


@router.post("", response_model=RunOut, status_code=status.HTTP_201_CREATED)
async def start_run(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    # Single active run guard.
    if await _active_run(session, user.id) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A run is already active")

    # Preconditions: profile + resume + >= 1 credential.
    profile = (
        await session.execute(select(Profile).where(Profile.user_id == user.id))
    ).scalar_one_or_none()
    resume = (
        await session.execute(select(Resume).where(Resume.user_id == user.id))
    ).scalars().first()
    cred_count = len(
        (
            await session.execute(
                select(SiteCredential).where(SiteCredential.user_id == user.id)
            )
        ).scalars().all()
    )
    missing = []
    if profile is None:
        missing.append("profile")
    if resume is None:
        missing.append("resume")
    if cred_count == 0:
        missing.append("at least one site credential")
    if missing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot start a run — missing: {', '.join(missing)}.",
        )

    run = Run(user_id=user.id, status="queued", stats={})
    session.add(run)
    await session.commit()
    await session.refresh(run)

    bus = create_bus(run.id)
    bus.task = asyncio.create_task(orchestrator.execute(run.id, user.id))
    return RunOut.model_validate(run)


@router.get("", response_model=list[RunOut])
async def list_runs(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    result = await session.execute(
        select(Run).where(Run.user_id == user.id).order_by(Run.id.desc())
    )
    return [RunOut.model_validate(r) for r in result.scalars().all()]


@router.get("/{run_id}", response_model=RunDetail)
async def get_run(
    run_id: int,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    run = await session.get(Run, run_id)
    if run is None or run.user_id != user.id:
        raise HTTPException(status_code=404, detail="Run not found")
    events = (
        await session.execute(
            select(RunEvent).where(RunEvent.run_id == run_id).order_by(RunEvent.id.asc())
        )
    ).scalars().all()
    # Build from scalar columns (avoid lazy-loading the async `events` relationship).
    return RunDetail(
        **RunOut.model_validate(run).model_dump(),
        events=[RunEventOut.model_validate(e) for e in events],
    )


@router.post("/{run_id}/cancel", response_model=RunOut)
async def cancel_run(
    run_id: int,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    run = await session.get(Run, run_id)
    if run is None or run.user_id != user.id:
        raise HTTPException(status_code=404, detail="Run not found")
    if run.status in TERMINAL_STATES:
        raise HTTPException(status_code=409, detail="Run is already finished")
    bus = get_bus(run_id)
    if bus is not None:
        bus.cancelled = True
        bus.signal_resume()  # unblock a waiting_user pause so it can exit
    return RunOut.model_validate(run)


@router.post("/{run_id}/resume", response_model=RunOut)
async def resume_run(
    run_id: int,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    run = await session.get(Run, run_id)
    if run is None or run.user_id != user.id:
        raise HTTPException(status_code=404, detail="Run not found")
    if run.status != "waiting_user":
        raise HTTPException(status_code=409, detail="Run is not waiting for input")
    bus = get_bus(run_id)
    if bus is not None:
        bus.signal_resume()
    return RunOut.model_validate(run)


# --- WebSocket (mounted without the /api prefix) ---
ws_router = APIRouter()


async def _user_from_token(token: str | None) -> User | None:
    if not token:
        return None
    payload = decode_access_token(token)
    if payload is None or "sub" not in payload:
        return None
    try:
        user_id = int(payload["sub"])
    except (TypeError, ValueError):
        return None
    async with SessionLocal() as session:
        return await session.get(User, user_id)


@ws_router.websocket("/ws/runs/{run_id}")
async def ws_run(websocket: WebSocket, run_id: int):
    token = websocket.query_params.get("token")
    user = await _user_from_token(token)
    if user is None:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    async with SessionLocal() as session:
        run = await session.get(Run, run_id)
        if run is None or run.user_id != user.id:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return
        current_status = run.status

    await websocket.accept()
    await websocket.send_json({"type": "state", "status": current_status})

    bus = get_bus(run_id)
    if bus is None:
        # Run already finished — nothing live to stream.
        await websocket.close()
        return

    # Subscribe BEFORE replaying so no live event slips through the gap; the client
    # dedupes by event id, so a replay/live overlap is harmless.
    queue = bus.subscribe()
    try:
        async with SessionLocal() as session:
            run = await session.get(Run, run_id)
            events = (
                await session.execute(
                    select(RunEvent)
                    .where(RunEvent.run_id == run_id)
                    .order_by(RunEvent.id.asc())
                )
            ).scalars().all()
            stats = dict(run.stats) if run and run.stats else None
        for e in events:
            await websocket.send_json(
                {
                    "type": "event",
                    "event": {
                        "id": e.id,
                        "ts": e.ts.isoformat(),
                        "level": e.level,
                        "site": e.site,
                        "message": e.message,
                    },
                }
            )
        if stats:
            await websocket.send_json({"type": "stats", "stats": stats})

        while True:
            payload = await queue.get()
            await websocket.send_json(payload)
    except WebSocketDisconnect:
        pass
    finally:
        bus.unsubscribe(queue)
