from os import getenv
from secrets import compare_digest, token_urlsafe
from threading import Lock
from time import monotonic
from typing import Annotated

from dotenv import dotenv_values
from fastapi import APIRouter, Cookie, Depends, Header, HTTPException, Response, status
from pydantic import BaseModel, Field

from .db import env_path


config = dotenv_values(env_path, interpolate=False)
manager_username = getenv("MANAGER_USERNAME", config.get("MANAGER_USERNAME"))
manager_password = getenv("MANAGER_PASSWORD", config.get("MANAGER_PASSWORD"))
secure_cookie = getenv("MANAGER_COOKIE_SECURE", config.get("MANAGER_COOKIE_SECURE")) != "0"

COOKIE_NAME = "miracle_manager_session"
COOKIE_PATH = "/api/manager"
SESSION_TTL = 8 * 60 * 60
SessionCookie = Annotated[str | None, Cookie(alias=COOKIE_NAME)]

sessions: dict[str, float] = {}
sessions_lock = Lock()

router = APIRouter(prefix="/manager/auth", tags=["Manager authentication"])


class ManagerCredentials(BaseModel):
    username: str = Field(min_length=1, max_length=128)
    password: str = Field(min_length=1, max_length=1024)


class ManagerSession(BaseModel):
    username: str


def verify_request(
    x_manager_request: Annotated[str | None, Header()] = None,
) -> None:
    if x_manager_request != "1":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)


def require_manager(response: Response, session_id: SessionCookie = None) -> str:
    response.headers["Cache-Control"] = "no-store"
    if manager_username and session_id:
        with sessions_lock:
            expires_at = sessions.get(session_id)
            if expires_at is not None:
                if expires_at > monotonic():
                    return manager_username
                sessions.pop(session_id)
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Manager sign-in required",
        headers={"Cache-Control": "no-store"},
    )


@router.post("/login", dependencies=[Depends(verify_request)])
def login(
    body: ManagerCredentials, response: Response, session_id: SessionCookie = None
) -> ManagerSession:
    if not manager_username or not manager_password:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Manager account is not configured",
        )
    username_matches = compare_digest(body.username.encode(), manager_username.encode())
    password_matches = compare_digest(body.password.encode(), manager_password.encode())
    if not (username_matches and password_matches):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials"
        )

    now = monotonic()
    new_session_id = token_urlsafe(32)
    with sessions_lock:
        for expired_id in [key for key, expiry in sessions.items() if expiry <= now]:
            sessions.pop(expired_id)
        if session_id:
            sessions.pop(session_id, None)
        sessions[new_session_id] = now + SESSION_TTL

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
    return ManagerSession(username=manager_username)


@router.get("/session")
def current_session(username: Annotated[str, Depends(require_manager)]) -> ManagerSession:
    return ManagerSession(username=username)


@router.post("/logout", status_code=204, dependencies=[Depends(verify_request)])
def logout(response: Response, session_id: SessionCookie = None) -> None:
    if session_id:
        with sessions_lock:
            sessions.pop(session_id, None)
    response.headers["Cache-Control"] = "no-store"
    response.delete_cookie(
        COOKIE_NAME, path=COOKIE_PATH, secure=secure_cookie, httponly=True, samesite="strict"
    )
