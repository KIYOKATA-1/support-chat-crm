from fastapi import APIRouter, Depends, HTTPException, status
from pwdlib import PasswordHash
from pydantic import BaseModel, ConfigDict, Field, SecretStr
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError

from .db import DatabaseSession
from .manager_auth import require_manager, verify_request
from .models import CLIENT_ROLE_ID, User


router = APIRouter(
    prefix="/manager/users",
    tags=["Manager users"],
    dependencies=[Depends(require_manager)],
)

password_hasher = PasswordHash.recommended()


class ClientCreate(BaseModel):
    username: str = Field(min_length=1, max_length=128)
    password: SecretStr


class ClientResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    role_id: int


@router.get("", response_model=list[ClientResponse])
def list_clients(db: DatabaseSession) -> list[User]:
    statement = (
        select(User)
        .where(User.role_id == CLIENT_ROLE_ID)
        .order_by(User.id)
    )
    return list(db.scalars(statement))


@router.post(
    "",
    response_model=ClientResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_request)],
)
def create_client(body: ClientCreate, db: DatabaseSession) -> User:
    username = body.username.strip()
    password = body.password.get_secret_value()

    if not username:
        raise HTTPException(status_code=422, detail="Username is required")
    if not 15 <= len(password) <= 1024:
        raise HTTPException(
            status_code=422,
            detail="Password must contain 15 to 1024 characters",
        )

    client = User(
        username=username,
        password_hash=password_hasher.hash(password),
        role_id=CLIENT_ROLE_ID,
    )
    db.add(client)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Username already exists") from None

    return client


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(verify_request)],
)
def delete_client(user_id: int, db: DatabaseSession) -> None:
    statement = (
        delete(User)
        .where(User.id == user_id, User.role_id == CLIENT_ROLE_ID)
        .returning(User.id)
    )

    if db.scalar(statement) is None:
        raise HTTPException(status_code=404, detail="Client not found")

    db.commit()