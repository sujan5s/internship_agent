"""Per-user run settings: apply cap, results cap, headless, dry_run."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings as app_settings
from ..db import get_session
from ..deps import get_current_user
from ..models import Settings as SettingsModel
from ..models import User
from ..schemas import SettingsIn, SettingsOut

router = APIRouter(prefix="/api/settings", tags=["settings"])


async def _get_or_create(session: AsyncSession, user_id: int) -> SettingsModel:
    result = await session.execute(
        select(SettingsModel).where(SettingsModel.user_id == user_id)
    )
    row = result.scalar_one_or_none()
    if row is None:
        # Seed headless default from the app config; other caps from column defaults.
        row = SettingsModel(user_id=user_id, headless=app_settings.headless)
        session.add(row)
        await session.commit()
        await session.refresh(row)
    return row


@router.get("", response_model=SettingsOut)
async def get_settings(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    row = await _get_or_create(session, user.id)
    return SettingsOut.model_validate(row)


@router.put("", response_model=SettingsOut)
async def update_settings(
    payload: SettingsIn,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    row = await _get_or_create(session, user.id)
    row.max_applications_per_run = payload.max_applications_per_run
    row.max_results_per_site = payload.max_results_per_site
    row.headless = payload.headless
    row.dry_run = payload.dry_run
    await session.commit()
    await session.refresh(row)
    return SettingsOut.model_validate(row)
