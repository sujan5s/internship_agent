"""Site credentials: list (masked) and upsert per site. Passwords are Fernet-encrypted
at rest and never returned by the API."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db import get_session
from ..deps import get_current_user
from ..models import SiteCredential, User
from ..schemas import CredentialIn, CredentialOut
from ..security import encrypt_secret

router = APIRouter(prefix="/api/credentials", tags=["credentials"])


@router.get("", response_model=list[CredentialOut])
async def list_credentials(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    result = await session.execute(
        select(SiteCredential)
        .where(SiteCredential.user_id == user.id)
        .order_by(SiteCredential.site)
    )
    return [CredentialOut.model_validate(c) for c in result.scalars().all()]


@router.put("", response_model=CredentialOut)
async def upsert_credential(
    payload: CredentialIn,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    result = await session.execute(
        select(SiteCredential).where(
            SiteCredential.user_id == user.id, SiteCredential.site == payload.site
        )
    )
    cred = result.scalar_one_or_none()
    encrypted = encrypt_secret(payload.password)
    if cred is None:
        cred = SiteCredential(
            user_id=user.id,
            site=payload.site,
            username=payload.username,
            password_encrypted=encrypted,
            is_valid=True,
        )
        session.add(cred)
    else:
        cred.username = payload.username
        cred.password_encrypted = encrypted
        cred.is_valid = True  # re-entered credentials are assumed valid until proven otherwise
    await session.commit()
    await session.refresh(cred)
    return CredentialOut.model_validate(cred)
