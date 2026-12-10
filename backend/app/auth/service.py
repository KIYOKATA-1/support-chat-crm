from secrets import token_urlsafe
from threading import Lock
from time import monotonic

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..users.models import User
from .passwords import password_hasher


SESSION_TTL = 8 * 60 * 60
dummy_hash = password_hasher.hash(token_urlsafe(32))
sessions: dict[str, tuple[int, float]] = {}
sessions_lock = Lock()


def get_session_user(db: Session, session_id: str | None) -> User | None:
    if session_id is None:
        return None

    with sessions_lock:
        entry = sessions.get(session_id)
        if entry is not None and entry[1] <= monotonic():
            sessions.pop(session_id)
            return None

    return db.get(User, entry[0]) if entry is not None else None


def authenticate(db: Session, username: str, password: str) -> User | None:
    if not 1 <= len(password) <= 1024:
        return None

    user = db.scalar(select(User).where(User.username == username))
    expected_hash = user.password_hash if user is not None else dummy_hash
    password_matches = password_hasher.verify(password, expected_hash)
    return user if password_matches else None


def start_session(user_id: int, previous_id: str | None) -> str:
    new_session_id = token_urlsafe(32)
    now = monotonic()

    with sessions_lock:
        expired_ids = [
            key for key, (_, expires_at) in sessions.items() if expires_at <= now
        ]
        for expired_id in expired_ids:
            sessions.pop(expired_id)

        if previous_id:
            sessions.pop(previous_id, None)

        sessions[new_session_id] = (user_id, now + SESSION_TTL)

    return new_session_id


def end_session(session_id: str | None) -> None:
    if session_id:
        with sessions_lock:
            sessions.pop(session_id, None)
