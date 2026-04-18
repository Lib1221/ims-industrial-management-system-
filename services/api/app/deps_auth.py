from typing import Annotated

from sqlalchemy import select
from sqlalchemy.orm import Session

from fastapi import Depends, Header, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.db import get_db
from app.models import User
from app.security import decode_access_token

security_bearer = HTTPBearer(auto_error=False)


def _user_from_token(db: Session, token: str) -> User | None:
    try:
        payload = decode_access_token(token)
        uid = int(payload.get("sub", 0))
    except Exception:
        return None
    if not uid:
        return None
    user = db.get(User, uid)
    if user is None or user.disabled:
        return None
    return user


def get_current_user_optional(
    db: Session = Depends(get_db),
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security_bearer)] = None,
) -> User | None:
    if credentials is None or credentials.scheme.lower() != "bearer":
        return None
    return _user_from_token(db, credentials.credentials)


def get_current_user_required(
    db: Session = Depends(get_db),
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security_bearer)] = None,
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Not authenticated")
    user = _user_from_token(db, credentials.credentials)
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return user


def require_roles(*roles: str):
    def checker(user: User = Depends(get_current_user_required)) -> User:
        if user.role not in roles:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return user

    return checker


async def verify_device_api_key_optional(
    x_device_api_key: Annotated[str | None, Header(alias="X-Device-Api-Key")] = None,
):
    """When DEVICE_API_KEY is configured, telemetry ingress must send matching header."""
    from app.config import settings

    expected = settings.device_api_key
    if not expected:
        return
    if x_device_api_key != expected:
        raise HTTPException(status_code=401, detail="Invalid or missing device API key")
