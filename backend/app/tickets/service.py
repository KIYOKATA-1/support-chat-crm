from sqlalchemy import select
from sqlalchemy.orm import Session

from ..conversations.models import Conversation, Message
from ..products.models import Product
from .models import ACTIVE_TICKET_STATUSES, Ticket
from .schemas import TicketDetail, TicketResponse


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


def read_ticket(session: Session, ticket_id: int) -> TicketDetail | None:
    row = session.execute(
        select(Ticket, Product)
        .join(Conversation, Conversation.id == Ticket.conversation_id)
        .outerjoin(Product, Product.id == Conversation.product_id)
        .where(Ticket.id == ticket_id)
    ).one_or_none()
    if row is None:
        return None

    ticket, product = row
    messages = list(session.scalars(
        select(Message)
        .where(Message.conversation_id == ticket.conversation_id)
        .order_by(Message.created_at, Message.id)
    ))
    return TicketDetail(
        **TicketResponse.model_validate(ticket).model_dump(),
        product=product,
        messages=messages,
    )
