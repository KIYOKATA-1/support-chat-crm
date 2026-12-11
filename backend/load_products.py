import csv
from pathlib import Path

from sqlalchemy.dialects.postgresql import insert

from app.db import engine
from app.products.models import Product


def main() -> None:
    if engine is None:
        raise SystemExit("Set POSTGRES_PASSWORD in .env")

    csv_path = Path(__file__).resolve().parent / "data" / "products.csv"
    with csv_path.open(encoding="utf-8", newline="") as source:
        products = list(csv.DictReader(source))

    for product in products:
        for field in ("model_year", "engine_cc", "price_kzt", "stock_quantity"):
            product[field] = int(product[field])

    statement = insert(Product)
    with engine.begin() as connection:
        connection.execute(
            statement.on_conflict_do_update(
                index_elements=[Product.sku],
                set_={
                    field: statement.excluded[field]
                    for field in ("name", "category", "model_year", "engine_cc", "description")
                },
            ),
            products,
        )
    print(f"Processed {len(products)} products.")


if __name__ == "__main__":
    main()
