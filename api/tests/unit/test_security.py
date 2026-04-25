from datetime import timedelta

import pytest

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_hash_password_returns_bcrypt_hash() -> None:
    hashed = hash_password("senha123")
    assert hashed != "senha123"
    assert hashed.startswith("$2b$") or hashed.startswith("$2a$")


def test_verify_password_accepts_correct_password() -> None:
    hashed = hash_password("senha123")
    assert verify_password("senha123", hashed) is True


def test_verify_password_rejects_wrong_password() -> None:
    hashed = hash_password("senha123")
    assert verify_password("errada", hashed) is False


def test_create_access_token_embeds_claims() -> None:
    token = create_access_token(subject="user-123", role="admin")
    payload = decode_token(token)
    assert payload["sub"] == "user-123"
    assert payload["role"] == "admin"
    assert payload["type"] == "access"


def test_access_token_expires() -> None:
    token = create_access_token(
        subject="user-123", role="admin", expires_delta=timedelta(seconds=-1)
    )
    with pytest.raises(ValueError, match="expired"):
        decode_token(token)


def test_refresh_token_has_type_refresh() -> None:
    token = create_refresh_token(subject="user-123")
    payload = decode_token(token)
    assert payload["type"] == "refresh"


def test_decode_invalid_token_raises() -> None:
    with pytest.raises(ValueError):
        decode_token("nao-eh-um-jwt")


def test_refresh_token_expires(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.core import security

    monkeypatch.setattr(security.settings, "JWT_REFRESH_EXPIRE_DAYS", -1)
    token = create_refresh_token(subject="user-123")
    with pytest.raises(ValueError, match="expired"):
        decode_token(token)


def test_decode_rejects_token_with_wrong_signature() -> None:
    from jose import jwt as jose_jwt

    forged = jose_jwt.encode({"sub": "x", "type": "access"}, "wrong-secret", algorithm="HS256")
    with pytest.raises(ValueError, match="invalid"):
        decode_token(forged)
