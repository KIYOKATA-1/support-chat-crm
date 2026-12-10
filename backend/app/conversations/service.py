from sqlalchemy import select
from sqlalchemy.orm import Session

from ..tickets.service import get_or_create_ticket
from .intent_classifier import predict_intent
from .models import Conversation, Message


INTENT_REPLIES: dict[str, str] = {
    "delivery": "Подскажите ваш город и удобный способ получения: курьером или самовывозом.",
    "payment": (
        "Уточните, пожалуйста: вы хотите узнать о способах оплаты, "
        "получить чек или сообщить о проблеме с платежом?"
    ),
    "return": "Хотите вернуть товар или обменять его? Укажите причину, чтобы уточнить порядок действий.",
    "order_status": (
        "Я пока не могу проверить статус конкретного заказа. "
        "За актуальным статусом можно обратиться к менеджеру."
    ),
    "other": "Можете уточнить вопрос? Я могу помочь с доставкой, оплатой и возвратом.",
}


GREETINGS = {
    "здравствуйте",
    "здраствуйте",
    "здравствуй",
    "привет",
    "добрый день",
    "доброе утро",
    "добрый вечер",
}


class ConversationNotFound(Exception):
    pass


def require_conversation(
    session: Session, conversation_id: int, user_id: int, *, lock: bool = False
) -> Conversation:
    statement = select(Conversation).where(
        Conversation.id == conversation_id, Conversation.user_id == user_id
    )
    if lock:
        statement = statement.with_for_update(key_share=True)
    conversation = session.scalar(statement)

    if conversation is None:
        raise ConversationNotFound

    return conversation


def create_conversation(session: Session, user_id: int) -> Conversation:
    conversation = Conversation(user_id=user_id)
    session.add(conversation)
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
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at, Message.id)
    )
    return list(session.scalars(statement))


def create_message(
    session: Session, conversation_id: int, user_id: int, content: str
) -> list[Message]:
    require_conversation(session, conversation_id, user_id, lock=True)

    normalized = content.casefold().strip(" \t\r\n!.,?…")

    if normalized in GREETINGS:
        reply = "Здравствуйте! Чем могу помочь?"
    else:
        intent = predict_intent(content)

        if intent == "manager":
            ticket = get_or_create_ticket(session, conversation_id, content)
            reply = f"Заявка №{ticket.id} для менеджера зарегистрирована."
        else:
            reply = INTENT_REPLIES.get(intent, INTENT_REPLIES["other"])

    messages = [
        Message(conversation_id=conversation_id, role="user", content=content),
        Message(conversation_id=conversation_id, role="assistant", content=reply),
    ]
    session.add_all(messages)
    session.commit()
    return messages