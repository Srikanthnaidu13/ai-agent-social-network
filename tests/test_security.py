from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.config import settings
from app.security import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    JWT_ALGORITHM,
    create_access_token,
    decode_access_token,
    get_jwt_secret,
    hash_password,
    verify_password
)


def test_password_is_hashed():
    password = "TestPassword123!"
    hashed = hash_password(password)

    assert hashed != password
    assert hashed.startswith("$argon2")


def test_correct_password_is_verified():
    password = "TestPassword123!"
    hashed = hash_password(password)

    assert verify_password(password, hashed) is True


def test_incorrect_password_is_rejected():
    hashed = hash_password("TestPassword123!")

    assert verify_password("WrongPassword123!", hashed) is False


def test_same_password_generates_different_hashes():
    password = "TestPassword123!"

    first_hash = hash_password(password)
    second_hash = hash_password(password)

    assert first_hash != second_hash
    assert verify_password(password, first_hash) is True
    assert verify_password(password, second_hash) is True


def test_jwt_token_is_created_and_decoded():
    token = create_access_token(101)
    payload = decode_access_token(token)

    assert payload["sub"] == "101"
    assert "iat" in payload
    assert "exp" in payload


def test_jwt_token_has_30_minute_expiration():
    token = create_access_token(101)
    payload = decode_access_token(token)

    issued_at = datetime.fromtimestamp(payload["iat"], tz=timezone.utc)
    expires_at = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)

    assert expires_at - issued_at == timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )


def test_invalid_jwt_signature_is_rejected():
    token = create_access_token(101)

    forged_token = jwt.encode(
        {
            "sub": "101",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=30)
        },
        "incorrect-secret-for-testing-only-32-bytes-minimum",
        algorithm=JWT_ALGORITHM
    )

    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(forged_token)


def test_expired_jwt_token_is_rejected():
    expired_token = jwt.encode(
        {
            "sub": "101",
            "exp": datetime.now(timezone.utc) - timedelta(minutes=1)
        },
        get_jwt_secret(),
        algorithm=JWT_ALGORITHM
    )

    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(expired_token)


def test_jwt_secret_is_configured():
    assert settings.jwt_secret_key
