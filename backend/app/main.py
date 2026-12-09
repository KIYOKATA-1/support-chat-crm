from pathlib import Path

from dotenv import dotenv_values
from fastapi import FastAPI, HTTPException
from sqlalchemy import URL, create_engine, text
from sqlalchemy.exc import SQLAlchemyError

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

app = FastAPI(title="Support Chat API")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/db")
def health_db() -> dict[str, str]:
    if engine is None:
        raise HTTPException(status_code=503, detail="Database unavailable")

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError:
        raise HTTPException(status_code=503, detail="Database unavailable") from None

    return {"status": "ok", "database": "ok"}
