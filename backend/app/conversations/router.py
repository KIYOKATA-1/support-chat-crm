from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from ..auth.dependencies import require_client
from ..db import DatabaseSession
from ..users.models import User
from . import service
from .models import Conversation, Message
from .schemas import ConversationResponse, MessageCreate, MessageResponse


router = APIRouter(prefix="/conversations", tags=["Conversations"])
CurrentClient = Annotated[User, Depends(require_client)]


def conversation_not_found() -> HTTPException:
    return HTTPException(
        status_code=404,
        detail="Conversation not found",
        headers={"Cache-Control": "no-store"},
    )


@router.post("", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
def create_conversation(session: DatabaseSession, client: CurrentClient) -> Conversation:
    return service.create_conversation(session, client.id)


@router.get("/{id}", response_model=ConversationResponse)
def get_conversation(id: int, session: DatabaseSession, client: CurrentClient) -> Conversation:
    try:
        return service.require_conversation(session, id, client.id)
    except service.ConversationNotFound as exc:
        raise conversation_not_found() from exc


@router.get("", response_model=list[ConversationResponse])
def list_conversations(session: DatabaseSession, client: CurrentClient) -> list[Conversation]:
    return service.list_conversations(session, client.id)


@router.post(
    "/{id}/messages",
    response_model=list[MessageResponse],
    status_code=status.HTTP_201_CREATED,
)
def create_message(
    id: int, body: MessageCreate, session: DatabaseSession, client: CurrentClient
) -> list[Message]:
    try:
        return service.create_message(session, id, client.id, body.content)
    except service.ConversationNotFound as exc:
        raise conversation_not_found() from exc


@router.get("/{id}/messages", response_model=list[MessageResponse])
def list_messages(id: int, session: DatabaseSession, client: CurrentClient) -> list[Message]:
    try:
        return service.list_messages(session, id, client.id)
    except service.ConversationNotFound as exc:
        raise conversation_not_found() from exc
