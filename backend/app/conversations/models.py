from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Text, false, func
from sqlalchemy.orm import Mapped, mapped_column

from ..model_base import Base


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", name="fk_conversations_user_id_users", ondelete="SET NULL"),
        index=True,
    )
    product_id: Mapped[int | None] = mapped_column(
        ForeignKey("products.id", name="fk_conversations_product_id_products", ondelete="SET NULL"),
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    is_primary: Mapped[bool] = mapped_column(server_default=false())

    __table_args__ = (
        Index("uq_conversations_primary_user", user_id, unique=True, postgresql_where=is_primary),
    )


class Message(Base):
    __tablename__ = "messages"
    __table_args__ = (
        CheckConstraint("role IN ('user', 'assistant', 'manager')", name="ck_messages_role"),
        CheckConstraint(
            "(role <> 'manager' OR ticket_id IS NOT NULL) AND (role <> 'assistant' OR ticket_id IS NULL)",
            name="ck_messages_ticket_role",
        ),
        CheckConstraint(
            "expected_reply IS NULL OR (role = 'assistant' AND expected_reply IN ('delivery_method', 'delivery_city'))",
            name="ck_messages_expected_reply",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id"), index=True)
    ticket_id: Mapped[int | None] = mapped_column(
        ForeignKey("tickets.id", name="fk_messages_ticket_id_tickets"), index=True,
    )
    product_id: Mapped[int | None] = mapped_column(
        ForeignKey("products.id", name="fk_messages_product_id_products", ondelete="SET NULL"),
    )
    role: Mapped[str] = mapped_column(String(9))
    content: Mapped[str] = mapped_column(Text)
    is_clarification: Mapped[bool] = mapped_column(server_default=false())
    expected_reply: Mapped[str | None] = mapped_column(String(24))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
