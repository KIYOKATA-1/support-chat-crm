from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, SmallInteger, String, Text, func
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
    manager_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", name="fk_users_manager_id_users"), index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    __table_args__ = (
        CheckConstraint("role_id IN (0, 1)", name="ck_users_role_id"),
        CheckConstraint(
            "(role_id = 1 OR manager_id IS NULL) AND manager_id <> id",
            name="ck_users_manager_assignment",
        ),
        Index(
            "uq_users_single_manager",
            role_id,
            unique=True,
            postgresql_where=role_id == MANAGER_ROLE_ID,
        ),
    )
