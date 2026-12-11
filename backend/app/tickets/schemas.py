from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

from ..conversations.schemas import MessageResponse


class TicketResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    conversation_id: int
    request_text: str
    status: Literal["new", "in_progress", "closed"]
    created_at: datetime


class TicketProduct(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sku: str
    name: str


class TicketClient(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str


class TicketDetail(TicketResponse):
    client: TicketClient | None
    product: TicketProduct | None
    messages: list[MessageResponse]
