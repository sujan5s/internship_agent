"""Round-trip tests for password hashing and Fernet credential encryption."""
from __future__ import annotations

import pytest
from cryptography.fernet import Fernet

from app import security


@pytest.fixture(autouse=True)
def _deterministic_fernet_key(monkeypatch):
    # Keep the test independent of whatever is in .env.
    monkeypatch.setattr(security.settings, "cred_encryption_key", Fernet.generate_key().decode())


def test_password_hash_roundtrip():
    pw = "correct horse battery staple"
    hashed = security.hash_password(pw)

    assert hashed != pw
    assert security.verify_password(pw, hashed) is True
    assert security.verify_password("wrong password", hashed) is False


def test_password_hash_is_salted():
    pw = "same-password"
    assert security.hash_password(pw) != security.hash_password(pw)


def test_password_over_72_bytes_does_not_crash():
    # bcrypt caps at 72 bytes; hashing/verifying must not raise.
    pw = "a" * 200
    hashed = security.hash_password(pw)
    assert security.verify_password(pw, hashed) is True


def test_credential_encrypt_decrypt_roundtrip():
    secret = "s3cr3t-site-password!"
    token = security.encrypt_secret(secret)

    assert token != secret
    assert security.decrypt_secret(token) == secret


def test_credential_ciphertext_is_nondeterministic():
    secret = "same-secret"
    assert security.encrypt_secret(secret) != security.encrypt_secret(secret)


def test_decrypt_garbage_raises_value_error():
    with pytest.raises(ValueError):
        security.decrypt_secret("not-a-valid-fernet-token")
