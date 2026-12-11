from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


class ConversationCreate(BaseModel):
    product_id: Annotated[int, Field(strict=True, gt=0)] | None = None


class ConversationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int | None
    is_primary: bool
    created_at: datetime


class MessageCreate(BaseModel):
    content: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)
    ]


class ClientMessageCreate(MessageCreate):
    product_id: Annotated[int, Field(strict=True, gt=0)] | None = None
    action: Literal["message", "handoff"] = "message"


class MessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    conversation_id: int
    ticket_id: int | None
    product_id: int | None
    role: Literal["user", "assistant", "manager"]
    content: str
    created_at: datetime


class ActiveTicketResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: Literal["new", "in_progress"]


class ChatResponse(BaseModel):
    messages: list[MessageResponse]
    active_ticket: ActiveTicketResponse | None
