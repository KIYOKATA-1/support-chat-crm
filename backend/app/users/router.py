from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from ..auth.dependencies import require_manager, verify_request
from ..db import DatabaseSession
from . import service
from .models import User
from .schemas import ClientCreate, ClientResponse, ClientUpdate


router = APIRouter(
    prefix="/manager/users",
    tags=["Manager users"],
)
CurrentManager = Annotated[User, Depends(require_manager)]


@router.get("", response_model=list[ClientResponse])
def list_clients(db: DatabaseSession, manager: CurrentManager) -> list[User]:
    return service.list_clients(db, manager.id)


@router.get("/{user_id}", response_model=ClientResponse)
def read_client(user_id: int, db: DatabaseSession, manager: CurrentManager) -> User:
    client = service.get_client(db, user_id, manager.id)
    if client is None:
        raise HTTPException(status_code=404, detail="Client not found")
    return client


@router.post(
    "",
    response_model=ClientResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_request)],
)
def create_client(body: ClientCreate, db: DatabaseSession, manager: CurrentManager) -> User:
    try:
        return service.create_client(db, body.username, body.password.get_secret_value(), manager.id)
    except service.InvalidClient as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except service.UsernameTaken as exc:
        raise HTTPException(status_code=409, detail="Username already exists") from exc


@router.patch(
    "/{user_id}",
    response_model=ClientResponse,
    dependencies=[Depends(verify_request)],
)
def update_client(user_id: int, body: ClientUpdate, db: DatabaseSession, manager: CurrentManager) -> User:
    try:
        return service.update_client(db, user_id, body.username, manager.id)
    except service.ClientNotFound as exc:
        raise HTTPException(status_code=404, detail="Client not found") from exc
    except service.UsernameTaken as exc:
        raise HTTPException(status_code=409, detail="Username already exists") from exc


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(verify_request)],
)
def delete_client(user_id: int, db: DatabaseSession, manager: CurrentManager) -> None:
    try:
        service.delete_client(db, user_id, manager.id)
    except service.ClientNotFound as exc:
        raise HTTPException(status_code=404, detail="Client not found") from exc
