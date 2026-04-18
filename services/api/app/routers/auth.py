from sqlalchemy import select
from sqlalchemy.orm import Session

from fastapi import APIRouter, Depends, HTTPException

from app.db import get_db
from app.deps_auth import get_current_user_required
from app.models import User
from app.schemas import LoginIn, TokenOut, UserPublic
from app.security import create_access_token, verify_password

router = APIRouter(prefix="/auth")


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.execute(select(User).where(User.username == body.username.strip().lower())).scalar_one_or_none()
    if user is None or user.disabled or not verify_password(body.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect username or password")
    token = create_access_token(user_id=user.id, username=user.username, role=user.role)
    return TokenOut(access_token=token, role=user.role, username=user.username)


@router.get("/me", response_model=UserPublic)
def me(user: User = Depends(get_current_user_required)):
    return UserPublic(id=user.id, username=user.username, role=user.role)
