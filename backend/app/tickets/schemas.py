from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class TicketResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    conversation_id: int
    request_text: str
    status: Literal["new", "in_progress", "closed"]
    created_at: datetime
