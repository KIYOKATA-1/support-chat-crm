"""Attach client follow-ups to tickets and persist bot clarification context."""

import sqlalchemy as sa
from alembic import op


revision = "7a4e9c52d106"
down_revision = "4d2146b6b683"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("messages", sa.Column("expected_reply", sa.String(24), nullable=True))
    op.create_check_constraint(
        "ck_messages_expected_reply", "messages",
        "expected_reply IS NULL OR (role = 'assistant' AND expected_reply IN ('delivery_method', 'delivery_city'))",
    )
    op.drop_constraint("ck_messages_manager_ticket", "messages", type_="check")
    op.create_check_constraint(
        "ck_messages_ticket_role", "messages",
        "(role <> 'manager' OR ticket_id IS NOT NULL) AND (role <> 'assistant' OR ticket_id IS NULL)",
    )


def downgrade() -> None:
    op.drop_constraint("ck_messages_ticket_role", "messages", type_="check")
    op.execute("UPDATE messages SET ticket_id = NULL WHERE role = 'user' AND ticket_id IS NOT NULL")
    op.create_check_constraint(
        "ck_messages_manager_ticket", "messages", "(role = 'manager') = (ticket_id IS NOT NULL)",
    )
    op.drop_constraint("ck_messages_expected_reply", "messages", type_="check")
    op.drop_column("messages", "expected_reply")
