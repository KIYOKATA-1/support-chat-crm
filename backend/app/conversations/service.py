import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..products.models import Product
from ..tickets.service import find_active_ticket, get_or_create_ticket
from ..users.models import CLIENT_ROLE_ID, User
from .dialogue import (
    BOT_UNAVAILABLE, GREETING_REPLY, GREETINGS, INTENT_REPLIES,
    asks_ticket_status, delivery_reply, is_delivery_followup, is_receiving_topic,
)
from .intent_classifier import predict_intent
from .models import Conversation, Message


logger = logging.getLogger(__name__)

TICKET_STATUS_LABELS = {"new": "Новая", "in_progress": "В работе"}


class ConversationNotFound(Exception):
    pass


class ProductNotFound(Exception):
    pass


def require_conversation(
    session: Session, conversation_id: int, user_id: int,
) -> Conversation:
    statement = select(Conversation).where(
        Conversation.id == conversation_id, Conversation.user_id == user_id
    )
    conversation = session.scalar(statement)

    if conversation is None:
        raise ConversationNotFound

    return conversation


def primary_conversation(session: Session, user_id: int) -> Conversation:
    # Serialize primary creation and all new client messages for this account.
    user = session.scalar(select(User).where(
        User.id == user_id, User.role_id == CLIENT_ROLE_ID,
    ).with_for_update(key_share=True))
    if user is None:
        raise ConversationNotFound
    conversation = session.scalar(select(Conversation).where(
        Conversation.user_id == user_id, Conversation.is_primary,
    ))
    if conversation is None:
        conversation = Conversation(user_id=user_id, is_primary=True)
        session.add(conversation)
        session.flush()
    return conversation


def create_conversation(session: Session, user_id: int) -> Conversation:
    conversation = primary_conversation(session, user_id)
    session.commit()
    return conversation


def list_conversations(session: Session, user_id: int) -> list[Conversation]:
    statement = (
        select(Conversation)
        .where(Conversation.user_id == user_id)
        .order_by(Conversation.created_at.desc(), Conversation.id.desc())
    )
    return list(session.scalars(statement))


def list_messages(session: Session, conversation_id: int, user_id: int) -> list[Message]:
    require_conversation(session, conversation_id, user_id)
    statement = (
        select(Message)
        .join(Conversation, Conversation.id == Message.conversation_id)
        .where(Conversation.user_id == user_id)
        .order_by(Message.created_at, Message.id)
    )
    return list(session.scalars(statement))


def recent_turns(session: Session, conversation_id: int) -> list[Message]:
    return list(session.scalars(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.id.desc())
        .limit(6)
    ))


def handoff_question(history: list[Message], fallback: str) -> str:
    context = []
    for message in history:
        if message.ticket_id is not None or message.role == "manager":
            break
        if message.role == "user":
            context.append(message.content)
        elif context and not message.expected_reply:
            break
    return "\n".join(reversed(context)) or fallback


def bot_reply(content: str, history: list[Message]) -> tuple[str, str | None]:
    if content.casefold().strip(" \t\r\n.,!?…") in GREETINGS:
        return GREETING_REPLY, None

    expected = history[0].expected_reply if history else None
    previous = handoff_question(history, "") if expected else ""
    if expected and is_delivery_followup(content):
        return delivery_reply(content, previous)

    try:
        intent = predict_intent(content)
        if intent == "delivery" or (intent == "other" and is_receiving_topic(content)):
            return delivery_reply(content, previous)
        return INTENT_REPLIES[intent], None
    except Exception:
        logger.exception("RuBERT intent classification failed")
        return BOT_UNAVAILABLE, None


def create_message(
    session: Session, conversation_id: int, user_id: int, content: str,
    product_id: int | None = None, *, handoff: bool = False,
) -> list[Message]:
    require_conversation(session, conversation_id, user_id)
    conversation = primary_conversation(session, user_id)
    conversation_id = conversation.id

    active = find_active_ticket(session, user_id, lock=True)
    if active is not None and handoff:
        return []

    if product_id is not None:
        product = session.get(Product, product_id, with_for_update={"read": True, "key_share": True})
        if product is None:
            raise ProductNotFound

    reply = None
    expected = None
    if handoff:
        request_text = handoff_question(recent_turns(session, conversation_id), content)
        active = get_or_create_ticket(session, conversation, request_text, product_id)
    elif asks_ticket_status(content):
        reply = (
            f"Заявка №{active.id} · статус «{TICKET_STATUS_LABELS[active.status]}»."
            if active is not None else "Сейчас у вас нет активной заявки. При необходимости нажмите «Позвать менеджера»."
        )
    elif active is None:
        reply, expected = bot_reply(content, recent_turns(session, conversation_id))

    messages = [Message(
        conversation_id=conversation_id, product_id=product_id, role="user", content=content,
        ticket_id=active.id if active is not None else None,
    )]
    if reply is not None:
        messages.append(Message(
            conversation_id=conversation_id, product_id=product_id, role="assistant", content=reply,
            expected_reply=expected, is_clarification=expected is not None,
        ))
    session.add_all(messages)
    session.commit()
    return messages
