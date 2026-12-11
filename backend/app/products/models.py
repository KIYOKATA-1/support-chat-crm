from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column

from ..model_base import Base


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True)
    sku: Mapped[str] = mapped_column(String(32), unique=True)
    name: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(String(50))
    model_year: Mapped[int]
    engine_cc: Mapped[int]
    price_kzt: Mapped[int]
    stock_quantity: Mapped[int]
    description: Mapped[str] = mapped_column(Text)
