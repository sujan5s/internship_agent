"""Generate the two secrets needed in backend/.env.

Usage (from backend/):
    python scripts/gen_keys.py

Prints a JWT_SECRET and a Fernet CRED_ENCRYPTION_KEY. Copy them into .env.
"""
from __future__ import annotations

import secrets

from cryptography.fernet import Fernet


def main() -> None:
    jwt_secret = secrets.token_urlsafe(48)
    cred_key = Fernet.generate_key().decode()

    print("# Paste these into backend/.env")
    print(f"JWT_SECRET={jwt_secret}")
    print(f"CRED_ENCRYPTION_KEY={cred_key}")


if __name__ == "__main__":
    main()
