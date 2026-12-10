from os import getenv
from typing import Annotated

from dotenv import dotenv_values
from fastapi import APIRouter, Depends, HTTPException, Response

from ..db import DatabaseSession, env_path
from ..users.models import User
from .dependencies import COOKIE_NAME, SessionCookie, require_user, verify_request
from .schemas import Credentials, SessionResponse
from .service import SESSION_TTL, authenticate, end_session, start_session


COOKIE_PATH = "/"
config = dotenv_values(env_path, interpolate=False)
secure_cookie = getenv(
    "MANAGER_COOKIE_SECURE", config.get("MANAGER_COOKIE_SECURE")
) != "0"

router = APIRouter(prefix="/manager/auth", tags=["Authentication"])


@router.post("/login", dependencies=[Depends(verify_request)])
def login(
    body: Credentials,
    db: DatabaseSession,
    response: Response,
    session_id: SessionCookie = None,
) -> SessionResponse:
    user = authenticate(db, body.username, body.password.get_secret_value())
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    new_session_id = start_session(user.id, session_id)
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
    end_session(session_id)

    response.headers["Cache-Control"] = "no-store"
    response.delete_cookie(
        COOKIE_NAME,
        path=COOKIE_PATH,
        secure=secure_cookie,
        httponly=True,
        samesite="strict",
    )
