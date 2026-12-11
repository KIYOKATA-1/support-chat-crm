from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..auth.passwords import password_hasher
from .models import CLIENT_ROLE_ID, User


class InvalidClient(ValueError):
    pass


class UsernameTaken(Exception):
    pass


class ClientNotFound(Exception):
    pass


def list_clients(db: Session, manager_id: int) -> list[User]:
    statement = (
        select(User)
        .where(User.role_id == CLIENT_ROLE_ID, User.manager_id == manager_id)
        .order_by(User.id)
    )
    return list(db.scalars(statement))


def get_client(db: Session, user_id: int, manager_id: int) -> User | None:
    return db.scalar(select(User).where(
        User.id == user_id, User.role_id == CLIENT_ROLE_ID, User.manager_id == manager_id,
    ))


def create_client(db: Session, username: str, password: str, manager_id: int) -> User:
    username = username.strip()

    if not username:
        raise InvalidClient("Username is required")
    if not 15 <= len(password) <= 1024:
        raise InvalidClient("Password must contain 15 to 1024 characters")

    client = User(
        username=username,
        password_hash=password_hasher.hash(password),
        role_id=CLIENT_ROLE_ID,
        manager_id=manager_id,
    )
    db.add(client)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if getattr(exc.orig, "sqlstate", None) == "23505":
            raise UsernameTaken from exc
        raise

    return client


def update_client(db: Session, user_id: int, username: str, manager_id: int) -> User:
    statement = (
        update(User)
        .where(User.id == user_id, User.role_id == CLIENT_ROLE_ID, User.manager_id == manager_id)
        .values(username=username)
        .returning(User)
    )

    try:
        client = db.scalar(statement)
        if client is None:
            raise ClientNotFound
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if getattr(exc.orig, "sqlstate", None) == "23505":
            raise UsernameTaken from exc
        raise

    return client


def delete_client(db: Session, user_id: int, manager_id: int) -> None:
    statement = (
        delete(User)
        .where(User.id == user_id, User.role_id == CLIENT_ROLE_ID, User.manager_id == manager_id)
        .returning(User.id)
    )

    if db.scalar(statement) is None:
        raise ClientNotFound

    db.commit()
