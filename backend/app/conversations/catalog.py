import re
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..products.models import Product


BUDGET_AMOUNT = (
    r"(?P<amount>[0-9]{1,16}(?:[ \u00a0\u202f][0-9]{3})*(?:[.,][0-9]+)?)"
    r"(?:\s*(?P<unit>млн\.?|миллион\w*|тыс\.?|тысяч\w*))?(?!\w|[.,]\d)"
    r"(?:\s*(?:₸|тенге|kzt\b))?"
)
BUDGET = re.compile(
    r"\b(?:до|бюджет(?:ом)?\s*(?:в|:)?|не дороже|не больше|в пределах)\s*"
    + BUDGET_AMOUNT
)
BUDGET_FOLLOWUP = re.compile(BUDGET_AMOUNT)
BUDGET_QUESTION = "На какой бюджет рассчитываете?"
NON_PRICE_UNIT = re.compile(r"\s*(?:куб\w*|см[³3]?|км\w*|год\w*)\b")
SHOPPING = re.compile(r"\b(?:подбер\w*|подобр\w*|посоветуй\w*|порекомендуй\w*|ищу)\b")
MOTORCYCLE = re.compile(r"\b(?:мотоцикл\w*|мотик\w*|байк\w*|эндуро|круизер\w*)\b")
STOCK_ONLY = re.compile(r"\bв наличии\b")
BROWSE = re.compile(r"\b(?:что есть|какие|подбер\w*|покаж\w*|ищу)\b")
COMPARE = re.compile(r"\b(?:сравн\w*|отлича\w*|отличи\w*|разниц\w*)\b")
COMPARE_PREFIX = re.compile(
    r"^(?:пожалуйста,?\s+)?(?:сравни(?:те|ть)?|чем|в чем разница между|разница между|отличие)\s+"
)
COMPARE_SEPARATOR = re.compile(
    r"\s+(?:(?:отлича\w*\s+)?от|с|со|и|или|против|vs\.?)\s+|\s*,\s*"
)
SELECTED = re.compile(r"\b(?:выбранн\w*|этот мотоцикл|эту модель)\b")
CATEGORY_STEMS = {
    "дорожный": "дорожн",
    "спортивный": "спортивн",
    "туристический": "туристическ",
    "круизер": "круизер",
    "эндуро": "эндуро",
}


def normalize(text: str) -> str:
    return text.casefold().replace("ё", "е").strip()


def format_price(price: int) -> str:
    return f"{price:,} ₸".replace(",", " ")


def format_stock(quantity: int) -> str:
    return f"В наличии - {quantity} шт." if quantity > 0 else "Сейчас нет в наличии."


def browse_reply(
    session: Session, question: str, original: str | None = None,
) -> tuple[str, bool] | None:
    budget = BUDGET.search(question)
    if budget and NON_PRICE_UNIT.match(question, budget.end()):
        budget = None
    if original is not None and budget is None:
        budget = BUDGET_FOLLOWUP.fullmatch(question)

    stock_only = bool(STOCK_ONLY.search(question))
    if not budget and not (stock_only and BROWSE.search(question)):
        if original is None and SHOPPING.search(question) and MOTORCYCLE.search(question):
            return BUDGET_QUESTION, True
        return None

    statement = select(Product).where(Product.stock_quantity > 0)
    if budget:
        amount = Decimal(re.sub(r"\s+", "", budget["amount"]).replace(",", "."))
        unit = budget["unit"] or ""
        multiplier = 1_000_000 if unit.startswith(("млн", "миллион")) else (
            1000 if unit.startswith(("тыс", "тысяч")) else 1
        )
        limit = min(int(amount * multiplier), 2_147_483_647)
        statement = statement.where(Product.price_kzt <= limit)
    categories = {
        normalize(category): category
        for category in session.scalars(select(Product.category).distinct().order_by(Product.category))
    }
    for category in CATEGORY_STEMS:
        categories.setdefault(category, category.capitalize())
    requested = [
        label for category, label in categories.items()
        if re.search(rf"\b{re.escape(CATEGORY_STEMS.get(category, category))}"
                     + (r"\w*\b" if category in CATEGORY_STEMS else r"\b"),
                     f"{original or ''} {question}")
    ]
    if requested:
        statement = statement.where(Product.category.in_(requested))

    products = list(session.scalars(statement.order_by(Product.price_kzt, Product.sku).limit(3)))
    if not products:
        return "Подходящих моделей в наличии нет. Попробуйте увеличить бюджет или выбрать другую категорию.", False

    constraints = [f"до {format_price(limit)}"] if budget else []
    if requested:
        constraints.append(", ".join(requested))
    constraints.append("в наличии")
    lines = [f"Подходящие модели ({', '.join(constraints)})"]
    for product in products:
        detail = product.description.strip() or f"Категория - {product.category}."
        lines.append(
            f"• {product.name} - {format_price(product.price_kzt)}. {detail}"
        )
    return "\n".join(lines), False


def find_models(products: list[Product], query: str, selected: Product | None) -> list[Product]:
    if SELECTED.search(query):
        return [selected] if selected else []

    tokens = re.findall(r"[\w-]+", query)
    if not tokens:
        return []
    phrase = " ".join(tokens)
    exact = [
        product for product in products
        if phrase in (normalize(product.sku), normalize(product.name), normalize(product.name).removeprefix("miracle "))
    ]
    if exact:
        return exact

    needle = re.escape(phrase)
    return [
        product for product in products
        if re.search(rf"\b{needle}\b", normalize(product.name))
    ]


def comparison_parts(question: str) -> list[str]:
    return COMPARE_SEPARATOR.split(COMPARE_PREFIX.sub("", question.rstrip(" ?.!")), maxsplit=1)


def compare_reply(
    session: Session, question: str, selected: Product | None, original: str | None,
) -> tuple[str | None, bool]:
    products = list(session.scalars(select(Product).order_by(func.lower(Product.name), Product.sku)))
    parts = comparison_parts(original or question)
    matches = [find_models(products, part, selected) for part in parts]
    if original:
        corrections = [find_models(products, part, selected) for part in comparison_parts(question)]
        if len(corrections) == 2:
            matches = corrections
        elif len(matches) == 1:
            if len(matches[0]) == 1 and corrections[0] != matches[0]:
                matches.extend(corrections)
            else:
                matches = corrections
        else:
            unresolved = [index for index, candidates in enumerate(matches) if len(candidates) != 1]
            if len(unresolved) == 1:
                matches[unresolved[0]] = corrections[0]

    if len(matches) == 2 and all(len(candidates) == 1 for candidates in matches):
        first, second = (candidates[0] for candidates in matches)
        if first.id != second.id:
            return "\n\n".join(format_model(product) for product in (first, second)), False

    if original:
        return None, False
    if len(matches) == 2:
        for index, candidates in enumerate(matches):
            if len(candidates) != 1 and len(matches[1 - index]) == 1:
                options = ", ".join(f"{product.name} ({product.sku})" for product in candidates[:5])
                if options:
                    return f"Какую модель вы имели в виду: {options}?", True
                return f"Какую модель сравнить с {matches[1 - index][0].name}? Укажите название или артикул.", True
    if len(matches) == 1 and len(matches[0]) == 1:
        return f"С какой моделью сравнить {matches[0][0].name}?", True
    return "Какие две модели сравнить? Укажите их названия или артикулы.", True


def format_model(product: Product) -> str:
    details = [product.name, f"Цена - {format_price(product.price_kzt)}."]
    if product.category.strip():
        details.append(f"Категория - {product.category}.")
    if product.model_year:
        details.append(f"Модельный год - {product.model_year}.")
    if product.engine_cc:
        details.append(f"Объём двигателя - {product.engine_cc} см³.")
    details.append(format_stock(product.stock_quantity))
    if product.description.strip():
        details.append(product.description)
    return "\n".join(details)
