from os import getenv
from secrets import token_urlsafe
from threading import Lock
from time import monotonic
from typing import Annotated

from dotenv import dotenv_values
from fastapi import APIRouter, Cookie, Depends, Header, HTTPException, Response
from pwdlib import PasswordHash
from pydantic import BaseModel, Field, SecretStr
from sqlalchemy import select

from .db import DatabaseSession, env_path
from .models import MANAGER_ROLE_ID, User


COOKIE_NAME = "miracle_session"
COOKIE_PATH = "/"
SESSION_TTL = 8 * 60 * 60

config = dotenv_values(env_path, interpolate=False)
secure_cookie = getenv(
    "MANAGER_COOKIE_SECURE", config.get("MANAGER_COOKIE_SECURE")
) != "0"

password_hasher = PasswordHash.recommended()
dummy_hash = password_hasher.hash(token_urlsafe(32))

SessionCookie = Annotated[str | None, Cookie(alias=COOKIE_NAME)]
sessions: dict[str, tuple[int, float]] = {}
sessions_lock = Lock()

router = APIRouter(prefix="/manager/auth", tags=["Authentication"])


class Credentials(BaseModel):
    username: str = Field(min_length=1, max_length=128)
    password: SecretStr


class SessionResponse(BaseModel):
    username: str
    role_id: int


def verify_request(
    x_manager_request: Annotated[str | None, Header()] = None,
) -> None:
    if x_manager_request != "1":
        raise HTTPException(status_code=403)


def require_user(
    db: DatabaseSession,
    response: Response,
    session_id: SessionCookie = None,
) -> User:
    if session_id:
        with sessions_lock:
            entry = sessions.get(session_id)
            if entry is not None and entry[1] <= monotonic():
                sessions.pop(session_id)
                entry = None

        if entry is not None:
            user = db.get(User, entry[0])
            if user is not None:
                response.headers["Cache-Control"] = "no-store"
                return user

    raise HTTPException(
        status_code=401,
        detail="Sign-in required",
        headers={"Cache-Control": "no-store"},
    )


def require_manager(user: Annotated[User, Depends(require_user)]) -> User:
    if user.role_id != MANAGER_ROLE_ID:
        raise HTTPException(
            status_code=403,
            detail="Manager access required",
            headers={"Cache-Control": "no-store"},
        )

    return user


@router.post("/login", dependencies=[Depends(verify_request)])
def login(
    body: Credentials,
    db: DatabaseSession,
    response: Response,
    session_id: SessionCookie = None,
) -> SessionResponse:
    password = body.password.get_secret_value()
    if not 1 <= len(password) <= 1024:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    user = db.scalar(select(User).where(User.username == body.username))
    expected_hash = user.password_hash if user is not None else dummy_hash
    password_matches = password_hasher.verify(password, expected_hash)

    if user is None or not password_matches:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    new_session_id = token_urlsafe(32)
    now = monotonic()

    with sessions_lock:
        expired_ids = [
            key for key, (_, expires_at) in sessions.items() if expires_at <= now
        ]
        for expired_id in expired_ids:
            sessions.pop(expired_id)

        if session_id:
            sessions.pop(session_id, None)

        sessions[new_session_id] = (user.id, now + SESSION_TTL)

    response.headers["Cache-Control"] = "no-store"
    response.set_cookie(
        COOKIE_NAME,
        new_session_id,
        max_age=SESSION_TTL,
        path=COOKIE_PATH,
        secure=secure_cookie,
        httponly=True,
        samesite="strict",
    )

    return SessionResponse(username=user.username, role_id=user.role_id)


@router.get("/session")
def current_session(
    user: Annotated[User, Depends(require_user)],
) -> SessionResponse:
    return SessionResponse(username=user.username, role_id=user.role_id)


@router.post("/logout", status_code=204, dependencies=[Depends(verify_request)])
def logout(response: Response, session_id: SessionCookie = None) -> None:
    if session_id:
        with sessions_lock:
            sessions.pop(session_id, None)

    response.headers["Cache-Control"] = "no-store"
    response.delete_cookie(
        COOKIE_NAME,
        path=COOKIE_PATH,
        secure=secure_cookie,
        httponly=True,
        samesite="strict",
    )