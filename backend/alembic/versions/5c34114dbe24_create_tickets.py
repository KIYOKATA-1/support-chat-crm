"""Create manager tickets."""

from alembic import op
import sqlalchemy as sa

revision = "5c34114dbe24"
down_revision = "2d60a9b1e751"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "tickets",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("conversation_id", sa.Integer(), nullable=False),
        sa.Column("request_text", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=11), server_default="new", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status IN ('new', 'in_progress', 'closed')",
            name="ck_tickets_status",
        ),
        sa.ForeignKeyConstraint(["conversation_id"], ["conversations.id"]),
    )
    op.create_index(
        "uq_tickets_active_conversation",
        "tickets",
        ["conversation_id"],
        unique=True,
        postgresql_where=sa.text("status IN ('new', 'in_progress')"),
    )


def downgrade() -> None:
    op.drop_index("uq_tickets_active_conversation", table_name="tickets")
    op.drop_table("tickets")