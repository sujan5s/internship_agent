"""Profile CRUD + resume upload/parse."""
from __future__ import annotations

import os
import re
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..agent.resume_parser import (
    SUPPORTED_EXTENSIONS,
    UnsupportedResumeType,
    parse_resume,
)
from ..db import get_session
from ..deps import get_current_user
from ..models import Profile, Resume, User
from ..schemas import ProfileIn, ProfileOut, ResumeOut
from ..storage import RESUMES_DIR

router = APIRouter(prefix="/api/profile", tags=["profile"])

_MAX_RESUME_BYTES = 10 * 1024 * 1024  # 10 MB


async def _get_profile(session: AsyncSession, user_id: int) -> Profile | None:
    result = await session.execute(select(Profile).where(Profile.user_id == user_id))
    return result.scalar_one_or_none()


async def _get_latest_resume(session: AsyncSession, user_id: int) -> Resume | None:
    result = await session.execute(
        select(Resume)
        .where(Resume.user_id == user_id)
        .order_by(Resume.created_at.desc(), Resume.id.desc())
    )
    return result.scalars().first()


@router.get("", response_model=ProfileOut)
async def get_profile(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    profile = await _get_profile(session, user.id)
    if profile is None:
        return ProfileOut()  # empty defaults; id=None means "not saved yet"
    return ProfileOut.model_validate(profile)


@router.put("", response_model=ProfileOut)
async def upsert_profile(
    payload: ProfileIn,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    profile = await _get_profile(session, user.id)
    data = payload.model_dump()
    if profile is None:
        profile = Profile(user_id=user.id, **data)
        session.add(profile)
    else:
        for key, value in data.items():
            setattr(profile, key, value)
    await session.commit()
    await session.refresh(profile)
    return ProfileOut.model_validate(profile)


def _safe_filename(name: str) -> str:
    base = os.path.basename(name or "resume")
    return re.sub(r"[^A-Za-z0-9._-]", "_", base) or "resume"


@router.post("/resume", response_model=ResumeOut, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    original = file.filename or "resume"
    ext = os.path.splitext(original.lower())[1]
    if ext not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{ext or '?'}'. Upload a PDF or DOCX.",
        )

    contents = await file.read()
    if len(contents) > _MAX_RESUME_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Resume file is too large (max 10 MB).",
        )

    safe = _safe_filename(original)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    stored_name = f"{user.id}_{stamp}_{safe}"
    stored_path = os.path.join(RESUMES_DIR, stored_name)
    with open(stored_path, "wb") as f:
        f.write(contents)

    try:
        parsed_text = parse_resume(stored_path, original)
    except UnsupportedResumeType as exc:
        os.remove(stored_path)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except Exception as exc:  # pragma: no cover - corrupt file
        os.remove(stored_path)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Could not read the resume file: {exc}",
        )

    resume = Resume(
        user_id=user.id,
        file_path=stored_path,
        original_filename=original,
        parsed_text=parsed_text,
        parsed_at=datetime.now(timezone.utc),
    )
    session.add(resume)
    await session.commit()
    await session.refresh(resume)
    return ResumeOut.model_validate(resume)


@router.get("/resume", response_model=ResumeOut | None)
async def get_resume(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    resume = await _get_latest_resume(session, user.id)
    if resume is None:
        return None
    return ResumeOut.model_validate(resume)
