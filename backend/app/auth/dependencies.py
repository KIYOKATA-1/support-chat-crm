from typing import Annotated

from fastapi import Cookie, Depends, Header, HTTPException, Response

from ..db import DatabaseSession
from ..users.models import CLIENT_ROLE_ID, MANAGER_ROLE_ID, User
from .service import get_session_user


COOKIE_NAME = "miracle_session"
SessionCookie = Annotated[str | None, Cookie(alias=COOKIE_NAME)]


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
    user = get_session_user(db, session_id)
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


def require_client(user: Annotated[User, Depends(require_user)]) -> User:
    if user.role_id != CLIENT_ROLE_ID:
        raise HTTPException(
            status_code=403,
            detail="Client access required",
            headers={"Cache-Control": "no-store"},
        )

    return user
