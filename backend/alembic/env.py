from alembic import context
from sqlalchemy.exc import SQLAlchemyError

from app.db import engine
from app.models import Base


def run_migrations_offline() -> None:
    context.configure(dialect_name="postgresql", target_metadata=Base.metadata)

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    if engine is None:
        raise SystemExit("Set POSTGRES_PASSWORD in the project root .env.")

    try:
        connection = engine.connect()
    except SQLAlchemyError:
        raise SystemExit("Could not connect to PostgreSQL.") from None

    with connection:
        context.configure(connection=connection, target_metadata=Base.metadata)

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
