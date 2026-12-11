"""Add products and link conversations to products."""

import sqlalchemy as sa
from alembic import op


revision = "3ab025f0ce16"
down_revision = "91cd474f2a85"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "products",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("sku", sa.String(32), nullable=False, unique=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("category", sa.String(50), nullable=False),
        sa.Column("model_year", sa.Integer(), nullable=False),
        sa.Column("engine_cc", sa.Integer(), nullable=False),
        sa.Column("price_kzt", sa.Integer(), nullable=False),
        sa.Column("stock_quantity", sa.Integer(), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
    )
    op.add_column("conversations", sa.Column("product_id", sa.Integer(), nullable=True))
    op.create_foreign_key(
        "fk_conversations_product_id_products",
        "conversations",
        "products",
        ["product_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_conversations_product_id", "conversations", ["product_id"])


def downgrade() -> None:
    op.drop_index("ix_conversations_product_id", table_name="conversations")
    op.drop_constraint("fk_conversations_product_id_products", "conversations", type_="foreignkey")
    op.drop_column("conversations", "product_id")
    op.drop_table("products")
