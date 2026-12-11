from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ..conversations.models import Conversation, Message
from ..products.models import Product
from ..users.models import User
from .models import ACTIVE_TICKET_STATUSES, Ticket
from .schemas import TicketDetail, TicketResponse


class TicketClosed(Exception):
    pass


def find_active_ticket(session: Session, user_id: int, *, lock: bool = False) -> Ticket | None:
    statement = (
        select(Ticket)
        .join(Conversation, Conversation.id == Ticket.conversation_id)
        .where(
            Conversation.user_id == user_id,
            Ticket.status.in_(ACTIVE_TICKET_STATUSES),
        )
        .order_by(Ticket.created_at.desc(), Ticket.id.desc())
        .limit(1)
    )
    if lock:
        statement = statement.with_for_update(of=Ticket)
    return session.scalar(statement)


def get_or_create_ticket(
    session: Session, conversation: Conversation, request_text: str, product_id: int | None,
) -> Ticket:
    """Reuse an active ticket while the caller holds the client row lock."""
    ticket = find_active_ticket(session, conversation.user_id, lock=True)

    if ticket is None:
        ticket = Ticket(
            conversation_id=conversation.id,
            product_id=product_id,
            request_text=request_text,
        )
        session.add(ticket)
        session.flush()
    return ticket


def scoped_tickets(statement, manager_id: int):
    return (
        statement.join(Conversation, Conversation.id == Ticket.conversation_id)
        .outerjoin(User, User.id == Conversation.user_id)
        .where(or_(Conversation.user_id.is_(None), User.manager_id == manager_id))
    )


def list_tickets(session: Session, manager_id: int) -> list[Ticket]:
    statement = scoped_tickets(select(Ticket), manager_id).order_by(
        Ticket.created_at.desc(),
        Ticket.id.desc(),
    )
    return list(session.scalars(statement))


def read_ticket(session: Session, ticket_id: int, manager_id: int) -> TicketDetail | None:
    row = session.execute(
        scoped_tickets(select(Ticket, Product, User), manager_id)
        .outerjoin(Product, Product.id == Ticket.product_id)
        .where(Ticket.id == ticket_id)
    ).one_or_none()
    if row is None:
        return None

    ticket, product, client = row
    messages = list(session.scalars(
        select(Message)
        .where(Message.ticket_id == ticket.id)
        .order_by(Message.created_at, Message.id)
    ))
    return TicketDetail(
        **TicketResponse.model_validate(ticket).model_dump(),
        client=client,
        product=product,
        messages=messages,
    )


def lock_ticket(session: Session, ticket_id: int, manager_id: int) -> Ticket | None:
    return session.scalar(scoped_tickets(select(Ticket), manager_id)
                          .where(Ticket.id == ticket_id).with_for_update(of=Ticket))


def reply_to_ticket(session: Session, ticket_id: int, content: str, manager_id: int) -> TicketDetail | None:
    ticket = lock_ticket(session, ticket_id, manager_id)
    if ticket is None:
        return None
    if ticket.status == "closed":
        raise TicketClosed

    session.add(Message(
        conversation_id=ticket.conversation_id,
        ticket_id=ticket.id,
        product_id=ticket.product_id,
        role="manager",
        content=content,
    ))
    if ticket.status == "new":
        ticket.status = "in_progress"
    detail = read_ticket(session, ticket.id, manager_id)
    session.commit()
    return detail


def close_ticket(session: Session, ticket_id: int, manager_id: int) -> TicketDetail | None:
    ticket = lock_ticket(session, ticket_id, manager_id)
    if ticket is None:
        return None
    ticket.status = "closed"
    detail = read_ticket(session, ticket.id, manager_id)
    session.commit()
    return detail
