from fastapi import APIRouter, Depends
from sqlalchemy import select

from .conversations import DatabaseSession
from .manager_auth import require_manager
from .models import Ticket
from .schemas import TicketResponse


router = APIRouter(
    prefix="/manager",
    tags=["Tickets"],
    dependencies=[Depends(require_manager)],
)


@router.get("/tickets", response_model=list[TicketResponse])
def list_tickets(session: DatabaseSession) -> list[Ticket]:
    statement = select(Ticket).order_by(
        Ticket.created_at.desc(),
        Ticket.id.desc(),
    )
    return list(session.scalars(statement))