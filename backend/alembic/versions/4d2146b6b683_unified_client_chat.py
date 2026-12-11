"""Assign clients to a manager and establish one primary conversation per client."""

import sqlalchemy as sa
from alembic import op


revision = "4d2146b6b683"
down_revision = "c621dab8964a"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("manager_id", sa.Integer(), nullable=True))
    op.create_foreign_key("fk_users_manager_id_users", "users", "users", ["manager_id"], ["id"])
    op.create_index("ix_users_manager_id", "users", ["manager_id"])
    op.create_check_constraint(
        "ck_users_manager_assignment", "users", "(role_id = 1 OR manager_id IS NULL) AND manager_id <> id",
    )
    op.execute("""
        UPDATE users AS client SET manager_id = manager.id
        FROM users AS manager WHERE client.role_id = 1 AND manager.role_id = 0
    """)
    op.execute("""
        CREATE FUNCTION validate_manager_assignment() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            IF NEW.role_id = 1 AND NEW.manager_id IS NULL THEN
                SELECT id INTO NEW.manager_id FROM users WHERE role_id = 0;
            END IF;
            IF NEW.manager_id IS NOT NULL AND NOT EXISTS (
                SELECT 1 FROM users WHERE id = NEW.manager_id AND role_id = 0
            ) THEN
                RAISE EXCEPTION 'manager_id must reference a manager' USING ERRCODE = '23514';
            END IF;
            IF TG_OP = 'UPDATE' AND OLD.role_id = 0 AND NEW.role_id <> 0
                AND EXISTS (SELECT 1 FROM users WHERE manager_id = OLD.id) THEN
                RAISE EXCEPTION 'manager has assigned clients' USING ERRCODE = '23514';
            END IF;
            RETURN NEW;
        END;
        $$
    """)
    op.execute("""
        CREATE TRIGGER validate_manager_assignment
        BEFORE INSERT OR UPDATE OF manager_id, role_id ON users
        FOR EACH ROW EXECUTE FUNCTION validate_manager_assignment()
    """)
    op.execute("""
        CREATE FUNCTION assign_existing_clients() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            UPDATE users SET manager_id = NEW.id WHERE role_id = 1 AND manager_id IS NULL;
            RETURN NEW;
        END;
        $$
    """)
    op.execute("""
        CREATE TRIGGER assign_existing_clients
        AFTER INSERT ON users FOR EACH ROW WHEN (NEW.role_id = 0)
        EXECUTE FUNCTION assign_existing_clients()
    """)

    op.add_column("conversations", sa.Column("is_primary", sa.Boolean(), server_default=sa.false(), nullable=False))
    op.execute("""
        UPDATE conversations SET is_primary = true WHERE id IN (
            SELECT DISTINCT ON (conversation.user_id) conversation.id
            FROM conversations AS conversation JOIN users ON users.id = conversation.user_id
            WHERE conversation.product_id IS NULL AND users.role_id = 1
            ORDER BY conversation.user_id, conversation.created_at DESC, conversation.id DESC
        )
    """)
    op.execute("""
        INSERT INTO conversations (user_id, is_primary)
        SELECT users.id, true FROM users WHERE users.role_id = 1 AND NOT EXISTS (
            SELECT 1 FROM conversations WHERE user_id = users.id AND is_primary
        )
    """)
    op.create_index(
        "uq_conversations_primary_user", "conversations", ["user_id"],
        unique=True, postgresql_where=sa.text("is_primary"),
    )

    for table in ("messages", "tickets"):
        op.add_column(table, sa.Column("product_id", sa.Integer(), nullable=True))
        op.create_foreign_key(
            f"fk_{table}_product_id_products", table, "products",
            ["product_id"], ["id"], ondelete="SET NULL",
        )
        op.execute(f"""
            UPDATE {table} SET product_id = conversations.product_id
            FROM conversations WHERE {table}.conversation_id = conversations.id
                AND conversations.product_id IS NOT NULL
        """)


def downgrade() -> None:
    for table in ("tickets", "messages"):
        op.drop_constraint(f"fk_{table}_product_id_products", table, type_="foreignkey")
        op.drop_column(table, "product_id")

    op.drop_index("uq_conversations_primary_user", table_name="conversations")
    op.drop_column("conversations", "is_primary")
    op.execute("DROP TRIGGER assign_existing_clients ON users")
    op.execute("DROP FUNCTION assign_existing_clients()")
    op.execute("DROP TRIGGER validate_manager_assignment ON users")
    op.execute("DROP FUNCTION validate_manager_assignment()")
    op.drop_constraint("ck_users_manager_assignment", "users", type_="check")
    op.drop_index("ix_users_manager_id", table_name="users")
    op.drop_constraint("fk_users_manager_id_users", "users", type_="foreignkey")
    op.drop_column("users", "manager_id")
