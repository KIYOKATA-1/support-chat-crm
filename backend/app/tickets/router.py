from fastapi import APIRouter, Depends, HTTPException, status

from ..auth.dependencies import require_manager, verify_request
from ..conversations.schemas import MessageCreate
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


@router.post(
    "/tickets/{ticket_id}/messages", response_model=TicketDetail,
    status_code=status.HTTP_201_CREATED, dependencies=[Depends(verify_request)],
)
def reply_to_ticket(ticket_id: int, body: MessageCreate, session: DatabaseSession) -> TicketDetail:
    try:
        detail = service.reply_to_ticket(session, ticket_id, body.content)
    except service.TicketClosed as exc:
        raise HTTPException(status_code=409, detail="Ticket is closed") from exc
    if detail is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return detail


@router.post(
    "/tickets/{ticket_id}/close", response_model=TicketDetail,
    dependencies=[Depends(verify_request)],
)
def close_ticket(ticket_id: int, session: DatabaseSession) -> TicketDetail:
    detail = service.close_ticket(session, ticket_id)
    if detail is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return detail
