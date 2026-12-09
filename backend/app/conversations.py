from collections.abc import Iterator
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from .db import engine
from .models import Conversation, Message
from .schemas import ConversationResponse, MessageCreate, MessageResponse

router = APIRouter(prefix="/conversations", tags=["Conversations"])


def get_session() -> Iterator[Session]:
    if engine is None:
        raise HTTPException(status_code=503, detail="Database unavailable")

    with Session(engine, expire_on_commit=False) as session:
        yield session


DatabaseSession = Annotated[Session, Depends(get_session)]


def require_conversation(session: Session, conversation_id: int) -> Conversation:
    conversation = session.get(Conversation, conversation_id)

    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")

    return conversation

@router.post(
    "", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED
)
def create_conversation(session: DatabaseSession) -> Conversation:
    conversation = Conversation()
    with session.begin():
        session.add(conversation)
    return conversation


@router.get("/{id}", response_model=ConversationResponse)
def get_conversation(id: int, session: DatabaseSession) -> Conversation:
    return require_conversation(session, id)

@router.get("", response_model=list[ConversationResponse])
def list_conversations(session: DatabaseSession) -> list[Conversation]:
    statement = select(Conversation).order_by(
        Conversation.created_at.desc(),
        Conversation.id.desc(),
    )
    return list(session.scalars(statement))

@router.post(
    "/{id}/messages",
    response_model=list[MessageResponse],
    status_code=status.HTTP_201_CREATED,
)
def create_message(id: int, body: MessageCreate, session: DatabaseSession) -> list[Message]:
    with session.begin():
        require_conversation(session, id)
        messages = [
            Message(conversation_id=id, role="user", content=body.content),
            Message(conversation_id=id, role="assistant", content="Сообщение получено."),
        ]
        session.add_all(messages)
    return messages


@router.get("/{id}/messages", response_model=list[MessageResponse])
def list_messages(id: int, session: DatabaseSession) -> list[Message]:
    require_conversation(session, id)
    statement = (
        select(Message)
        .where(Message.conversation_id == id)
        .order_by(Message.created_at, Message.id)
    )
    return list(session.scalars(statement))


