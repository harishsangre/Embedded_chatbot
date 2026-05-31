from datetime import datetime, timedelta, timezone
from typing import Any
from jose import JWTError, jwt
from passlib.context import CryptContext
from app.core.config import get_settings

password_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def create_token(subject: str, tenant_id: str, token_type: str, expires_delta: timedelta) -> str:
    settings = get_settings()
    payload: dict[str, Any] = {
        "sub": subject,
        "tenantId": tenant_id,
        "type": token_type,
        "exp": utcnow() + expires_delta,
        "iat": utcnow(),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def create_access_token(user_id: str, tenant_id: str) -> str:
    return create_token(user_id, tenant_id, "access", timedelta(minutes=get_settings().access_token_minutes))


def create_refresh_token(user_id: str, tenant_id: str) -> str:
    return create_token(user_id, tenant_id, "refresh", timedelta(days=get_settings().refresh_token_days))


def decode_token(token: str, expected_type: str = "access") -> dict[str, Any]:
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except JWTError as exc:
        raise ValueError("Invalid token") from exc
    if payload.get("type") != expected_type:
        raise ValueError("Invalid token type")
    return payload


def hash_token(token: str) -> str:
    return password_context.hash(token)


def verify_token_hash(token: str, hashed: str) -> bool:
    return password_context.verify(token, hashed)
