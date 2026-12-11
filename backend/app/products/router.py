from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select

from ..auth.dependencies import require_client
from ..db import DatabaseSession
from .models import Product


class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sku: str
    name: str
    category: str
    model_year: int
    engine_cc: int
    price_kzt: int
    stock_quantity: int
    description: str


router = APIRouter(prefix="/products", tags=["Products"], dependencies=[Depends(require_client)])


@router.get("", response_model=list[ProductResponse])
def list_products(session: DatabaseSession) -> list[Product]:
    return list(session.scalars(select(Product).order_by(Product.sku)))
