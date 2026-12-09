from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy import URL, create_engine

env_path = Path(__file__).resolve().parents[2] / ".env"
postgres_password = dotenv_values(env_path, interpolate=False).get("POSTGRES_PASSWORD")
engine = (
    create_engine(
        URL.create(
            drivername="postgresql+psycopg",
            username="support_chat",
            password=postgres_password,
            host="127.0.0.1",
            port=5433,
            database="support_chat",
        ),
        connect_args={"connect_timeout": 3},
        pool_pre_ping=True,
    )
    if postgres_password
    else None
)
