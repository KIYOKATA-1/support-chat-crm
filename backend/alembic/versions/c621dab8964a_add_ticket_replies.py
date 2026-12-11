"""Link manager messages to tickets."""

import sqlalchemy as sa
from alembic import op


revision = "c621dab8964a"
down_revision = "048ccef2a712"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("messages", sa.Column("ticket_id", sa.Integer(), nullable=True))
    op.create_foreign_key(
        "fk_messages_ticket_id_tickets", "messages", "tickets", ["ticket_id"], ["id"],
    )
    op.create_index("ix_messages_ticket_id", "messages", ["ticket_id"])
    op.drop_constraint("ck_messages_role", "messages", type_="check")
    op.create_check_constraint("ck_messages_role", "messages", "role IN ('user', 'assistant', 'manager')")
    op.create_check_constraint(
        "ck_messages_manager_ticket", "messages", "(role = 'manager') = (ticket_id IS NOT NULL)",
    )


def downgrade() -> None:
    op.drop_constraint("ck_messages_manager_ticket", "messages", type_="check")
    op.execute("UPDATE messages SET role = 'assistant' WHERE role = 'manager'")
    op.drop_constraint("ck_messages_role", "messages", type_="check")
    op.create_check_constraint("ck_messages_role", "messages", "role IN ('user', 'assistant')")
    op.drop_index("ix_messages_ticket_id", table_name="messages")
    op.drop_constraint("fk_messages_ticket_id_tickets", "messages", type_="foreignkey")
    op.drop_column("messages", "ticket_id")
