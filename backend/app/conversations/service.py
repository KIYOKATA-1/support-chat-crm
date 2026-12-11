import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..products.models import Product
from ..tickets.service import get_or_create_ticket
from ..users.models import CLIENT_ROLE_ID, User
from .assistant import TOPIC_PATTERNS, delivery_tariff_reply
from .catalog import BUDGET_QUESTION, COMPARE, browse_reply, compare_reply, format_price, format_stock
from .models import Conversation, Message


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


MANAGER_REQUEST = re.compile(
    r"\b(?:позови(?:те)?|пригласи(?:те)?|подключи(?:те)?|позвать|пригласить|"
    r"соедини(?:те)?|переключи(?:те)?|свяжи(?:те)?|связаться|поговорить|пообщаться|"
    r"нуж[еа]н|хочу|дайте|попросите)\b[^.!?\n]{0,65}"
    r"\b(?:менеджер\w*|оператор\w*|сотрудник\w*|(?:жив\w*\s+)?консультант\w*|человек\w*)\b"
    r"|^(?:менеджер|оператор|консультант)[ау]?(?:\s+пожалуйста)?$"
)
PRODUCT_QUESTIONS = (
    ("price_kzt", re.compile(r"\b(?:сколько\s+стоит\w*|цен[ауые]|стоимост[ьи])\b")),
    ("stock_quantity", re.compile(r"\b(?:в\s+наличии|наличие|остат(?:ок|ки))\b")),
    ("engine_cc", re.compile(r"\b(?:объем\b.*\b(?:двигателя|мотора)|сколько\s+кубов)\b")),
)
CHOOSE_PRODUCT = "О каком мотоцикле вопрос? Выберите модель в каталоге и нажмите «Узнать подробнее»."


def product_reply(product: Product | None, question: str) -> str | None:
    topics = [topic for topic, pattern in PRODUCT_QUESTIONS if pattern.search(question)]
    if not topics and "вопрос по мотоциклу" not in question:
        return None

    if product is None:
        return CHOOSE_PRODUCT

    if topics:
        replies = {
            "price_kzt": f"Цена - {format_price(product.price_kzt)}.",
            "stock_quantity": format_stock(product.stock_quantity),
            "engine_cc": f"Объём двигателя - {product.engine_cc} см³.",
        }
        return f"{product.name}. " + " ".join(replies[topic] for topic in topics)
    return f"Что вы хотите узнать о {product.name}?"


def create_message(
    session: Session, conversation_id: int, user_id: int, content: str,
    product_id: int | None = None,
) -> list[Message]:
    require_conversation(session, conversation_id, user_id)
    conversation = primary_conversation(session, user_id)
    conversation_id = conversation.id
    product = None
    if product_id is not None:
        product = session.get(Product, product_id, with_for_update={"read": True, "key_share": True})
        if product is None:
            raise ProductNotFound

    normalized = content.casefold().replace("ё", "е").strip(" \t\r\n!.,?…")
    history = list(reversed(list(session.scalars(
        select(Message)
        .where(Message.conversation_id == conversation_id, Message.role != "manager")
        .order_by(Message.id.desc())
        .limit(6)
    ))))
    pending = bool(history and history[-1].is_clarification)
    clarification = False
    request_text = history[-2].content if pending and len(history) >= 2 else content

    manager_request = MANAGER_REQUEST.search(normalized)
    if manager_request:
        reply = None
        if not pending and not normalized[manager_request.end():].strip(" ,"):
            request_text = next(
                (
                    message.content for message in reversed(history)
                    if message.role == "user"
                    and not MANAGER_REQUEST.search(message.content.casefold().replace("ё", "е"))
                    and message.content.casefold().strip(" !.,?…") not in GREETINGS
                ),
                content,
            )
    elif normalized in GREETINGS and not pending:
        reply = "Здравствуйте! Чем могу помочь?"
    else:
        store_question = any(re.search(pattern, normalized) for pattern in TOPIC_PATTERNS.values())
        previous_comparison = (
            request_text.casefold().replace("ё", "е")
            if pending and COMPARE.search(request_text.casefold()) else None
        )
        if previous_comparison or COMPARE.search(normalized):
            reply, clarification = compare_reply(session, normalized, product, previous_comparison)
        else:
            browse = None
            if pending and history[-1].content == BUDGET_QUESTION:
                browse = browse_reply(session, normalized, request_text.casefold().replace("ё", "е"))
            elif not pending and not store_question:
                browse = browse_reply(session, normalized)
            if browse is not None:
                reply, clarification = browse
            else:
                reply = None if pending or store_question else product_reply(product, normalized)
                if reply is None:
                    reply, clarification = delivery_tariff_reply(session, content, history)

    if reply is None:
        ticket, created = get_or_create_ticket(session, conversation, request_text, product_id)
        reply = (
            f"Заявка №{ticket.id} для менеджера зарегистрирована."
            if created else f"У вас уже есть активная заявка №{ticket.id}."
        )

    messages = [
        Message(conversation_id=conversation_id, product_id=product_id, role="user", content=content),
        Message(
            conversation_id=conversation_id, product_id=product_id, role="assistant", content=reply,
            is_clarification=clarification,
        ),
    ]
    session.add_all(messages)
    session.commit()
    return messages
