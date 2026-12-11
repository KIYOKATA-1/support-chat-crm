"""Add approved store rules and persist pending clarifications."""

import sqlalchemy as sa
from alembic import op


revision = "048ccef2a712"
down_revision = "3ab025f0ce16"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "knowledge_rules",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("topic", sa.String(16), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("city", sa.String(100), nullable=True),
        sa.CheckConstraint(
            "topic IN ('delivery', 'payment', 'warranty', 'return', 'maintenance')",
            name="ck_knowledge_rules_topic",
        ),
    )
    op.create_index("ix_knowledge_rules_topic", "knowledge_rules", ["topic"])
    op.add_column(
        "messages",
        sa.Column("is_clarification", sa.Boolean(), nullable=False, server_default=sa.false()),
    )


def downgrade() -> None:
    op.drop_column("messages", "is_clarification")
    op.drop_index("ix_knowledge_rules_topic", table_name="knowledge_rules")
    op.drop_table("knowledge_rules")
