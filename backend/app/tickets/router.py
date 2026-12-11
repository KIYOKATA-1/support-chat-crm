from fastapi import APIRouter, Depends, HTTPException

from ..auth.dependencies import require_manager
from ..db import DatabaseSession
from . import service
from .models import Ticket
from .schemas import TicketDetail, TicketResponse


router = APIRouter(
    prefix="/manager",
    tags=["Tickets"],
    dependencies=[Depends(require_manager)],
)


@router.get("/tickets", response_model=list[TicketResponse])
def list_tickets(session: DatabaseSession) -> list[Ticket]:
    return service.list_tickets(session)


@router.get("/tickets/{ticket_id}", response_model=TicketDetail)
def read_ticket(ticket_id: int, session: DatabaseSession) -> TicketDetail:
    detail = service.read_ticket(session, ticket_id)
    if detail is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return detail
