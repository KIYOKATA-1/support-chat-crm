import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..products.models import Product
from ..tickets.service import get_or_create_ticket
from ..users.models import CLIENT_ROLE_ID, User
from .intent_classifier import predict_intent
from .models import Conversation, Message


logger = logging.getLogger(__name__)

INTENT_REPLIES = {
    "delivery": "Уточните, пожалуйста, вас интересует доставка или самовывоз?",
    "payment": "Уточните, пожалуйста, ваш вопрос об оплате",
    "return": "Уточните, пожалуйста, вы хотите вернуть или обменять товар?",
    "order_status": "Укажите номер заказа, чтобы менеджер мог проверить его статус",
    "other": "Можете уточнить вопрос? Я могу помочь с доставкой, оплатой, возвратом или связать вас с менеджером",
}
BOT_UNAVAILABLE = "Бот временно недоступен. Пожалуйста, попробуйте отправить сообщение позже."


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


def create_message(
    session: Session, conversation_id: int, user_id: int, content: str,
    product_id: int | None = None,
) -> list[Message]:
    require_conversation(session, conversation_id, user_id)
    conversation = primary_conversation(session, user_id)
    conversation_id = conversation.id
    if product_id is not None:
        product = session.get(Product, product_id, with_for_update={"read": True, "key_share": True})
        if product is None:
            raise ProductNotFound

    try:
        intent = predict_intent(content)
        reply = INTENT_REPLIES[intent] if intent != "manager" else None
    except Exception:
        logger.exception("RuBERT intent classification failed")
        reply = BOT_UNAVAILABLE

    if reply is None:
        ticket, created = get_or_create_ticket(session, conversation, content, product_id)
        reply = (
            f"Заявка №{ticket.id} для менеджера зарегистрирована."
            if created else f"У вас уже есть активная заявка №{ticket.id}."
        )

    messages = [
        Message(conversation_id=conversation_id, product_id=product_id, role="user", content=content),
        Message(conversation_id=conversation_id, product_id=product_id, role="assistant", content=reply),
    ]
    session.add_all(messages)
    session.commit()
    return messages
