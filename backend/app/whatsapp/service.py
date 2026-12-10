from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from ..conversations.intent_classifier import predict_intent
from ..conversations.models import Conversation, Message
from ..tickets.service import get_or_create_ticket
from .payload import IncomingText


def store_incoming_text(session: Session, phone_number_id: str, message: IncomingText) -> None:
    with session.begin():
        session.execute(
            insert(Conversation)
            .values(
                source="whatsapp",
                whatsapp_phone_number_id=phone_number_id,
                whatsapp_sender_id=message.sender_id,
            )
            .on_conflict_do_nothing(index_elements=[
                Conversation.whatsapp_phone_number_id, Conversation.whatsapp_sender_id,
            ])
        )
        conversation_id = session.execute(
            select(Conversation.id)
            .where(
                Conversation.whatsapp_phone_number_id == phone_number_id,
                Conversation.whatsapp_sender_id == message.sender_id,
            )
            .with_for_update(key_share=True)
        ).scalar_one()

        inserted_id = session.scalar(
            insert(Message)
            .values(
                conversation_id=conversation_id,
                role="user",
                content=message.body,
                meta_message_id=message.meta_id,
            )
            .on_conflict_do_nothing(index_elements=[Message.meta_message_id])
            .returning(Message.id)
        )
        if inserted_id is None:
            # A replay can use a different sender ID. Discard any new dialog as well.
            session.rollback()
            return

        if predict_intent(message.body) == "manager":
            get_or_create_ticket(session, conversation_id, message.body)
