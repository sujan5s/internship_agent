"""Password hashing (bcrypt), JWT create/verify, and Fernet credential encryption.

bcrypt is used directly rather than via passlib: passlib 1.7.4 misreads bcrypt>=4's
version and is noisy/fragile. bcrypt 4.x also rejects passwords longer than 72 bytes,
so we truncate to the 72-byte bcrypt limit before hashing/verifying.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import bcrypt
from cryptography.fernet import Fernet, InvalidToken
from jose import JWTError, jwt

from .config import settings

_BCRYPT_MAX_BYTES = 72


def _truncate(password: str) -> bytes:
    return password.encode("utf-8")[:_BCRYPT_MAX_BYTES]


def hash_password(password: str) -> str:
    return bcrypt.hashpw(_truncate(password), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(_truncate(password), password_hash.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(subject: str | int) -> str:
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.access_token_expire_minutes
    )
    payload = {"sub": str(subject), "exp": expire}
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict | None:
    try:
        return jwt.decode(
            token, settings.jwt_secret, algorithms=[settings.jwt_algorithm]
        )
    except JWTError:
        return None


# --- Fernet encryption for site credentials (§4, §10.6) ---
def _fernet() -> Fernet:
    key = settings.cred_encryption_key
    if not key:
        raise RuntimeError(
            "CRED_ENCRYPTION_KEY is not set — run scripts/gen_keys.py and add it to .env"
        )
    return Fernet(key.encode("utf-8") if isinstance(key, str) else key)


def encrypt_secret(plaintext: str) -> str:
    return _fernet().encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt_secret(token: str) -> str:
    try:
        return _fernet().decrypt(token.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise ValueError("Could not decrypt credential (wrong key or corrupt data)") from exc
