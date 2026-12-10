from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import ACTIVE_TICKET_STATUSES, Ticket


def get_or_create_ticket(
    session: Session, conversation_id: int, request_text: str
) -> Ticket:
    """Reuse or create a ticket while the caller holds the conversation row lock."""
    ticket = session.scalars(
        select(Ticket).where(
            Ticket.conversation_id == conversation_id,
            Ticket.status.in_(ACTIVE_TICKET_STATUSES),
        )
    ).one_or_none()

    if ticket is None:
        ticket = Ticket(
            conversation_id=conversation_id,
            request_text=request_text,
        )
        session.add(ticket)
        session.flush()

    return ticket


def list_tickets(session: Session) -> list[Ticket]:
    statement = select(Ticket).order_by(
        Ticket.created_at.desc(),
        Ticket.id.desc(),
    )
    return list(session.scalars(statement))
