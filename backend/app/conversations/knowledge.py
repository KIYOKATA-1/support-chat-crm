from sqlalchemy import CheckConstraint, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from ..model_base import Base


class KnowledgeRule(Base):
    """A customer-facing rule approved for use by the store."""

    __tablename__ = "knowledge_rules"
    __table_args__ = (
        CheckConstraint(
            "topic IN ('delivery', 'payment', 'warranty', 'return', 'maintenance')",
            name="ck_knowledge_rules_topic",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    topic: Mapped[str] = mapped_column(String(16), index=True)
    title: Mapped[str] = mapped_column(String(200))
    content: Mapped[str] = mapped_column(Text)
    city: Mapped[str | None] = mapped_column(String(100))
