from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Index, SmallInteger, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from ..model_base import Base


MANAGER_ROLE_ID = 0
CLIENT_ROLE_ID = 1


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(128), unique=True)
    password_hash: Mapped[str] = mapped_column(Text)
    role_id: Mapped[int] = mapped_column(SmallInteger)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    __table_args__ = (
        CheckConstraint("role_id IN (0, 1)", name="ck_users_role_id"),
        Index(
            "uq_users_single_manager",
            role_id,
            unique=True,
            postgresql_where=role_id == MANAGER_ROLE_ID,
        ),
    )
