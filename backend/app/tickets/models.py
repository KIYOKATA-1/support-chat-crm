from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from ..model_base import Base


ACTIVE_TICKET_STATUSES = ("new", "in_progress")


class Ticket(Base):
    __tablename__ = "tickets"

    id: Mapped[int] = mapped_column(primary_key=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id"))
    product_id: Mapped[int | None] = mapped_column(
        ForeignKey("products.id", name="fk_tickets_product_id_products", ondelete="SET NULL"),
    )
    request_text: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(11), server_default="new")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('new', 'in_progress', 'closed')",
            name="ck_tickets_status",
        ),
        Index(
            "uq_tickets_active_conversation",
            conversation_id,
            unique=True,
            postgresql_where=status.in_(ACTIVE_TICKET_STATUSES),
        ),
    )
