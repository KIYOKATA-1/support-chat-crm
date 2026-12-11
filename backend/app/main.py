from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from .conversations.router import router as conversations_router
from .db import engine
from .auth.router import router as auth_router
from .products.router import router as products_router
from .tickets.router import router as tickets_router
from .users.router import router as users_router

app = FastAPI(title="Miracle")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-Manager-Request"],
)
app.include_router(conversations_router)
app.include_router(auth_router)
app.include_router(tickets_router)
app.include_router(products_router)
app.include_router(users_router)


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
