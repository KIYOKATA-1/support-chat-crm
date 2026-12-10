from fastapi import APIRouter, Depends

from ..auth.dependencies import require_manager
from ..db import DatabaseSession
from . import service
from .models import Ticket
from .schemas import TicketResponse


router = APIRouter(
    prefix="/manager",
    tags=["Tickets"],
    dependencies=[Depends(require_manager)],
)


@router.get("/tickets", response_model=list[TicketResponse])
def list_tickets(session: DatabaseSession) -> list[Ticket]:
    return service.list_tickets(session)
