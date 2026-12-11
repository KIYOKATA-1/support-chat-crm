import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from .catalog import normalize
from .knowledge import KnowledgeRule
from .models import Message


TOPIC_PATTERNS = {
    "delivery": r"достав|самовывоз|курьер|отправ|привез|shipping|deliver",
    "payment": r"плат|рассроч|кредит|карт[аоуеы]|наличн|payment|pay\b",
    "warranty": r"гарант|warranty",
    "return": r"возврат|верну|обмен|refund|return",
    "maintenance": r"обслуж|ремонт|сервис|масл|регламент|замен|maintenance|service",
}
DELIVERY_CITY_QUESTION = "В какой город нужна доставка?"
DELIVERY_DESTINATION = re.compile(
    r"\b(?:в|до)\s+(?!(?:мо[йеё]|наш|ваш|какой|любой|другой)\s+город\b)"
    r"(?:город\s+|г\.\s*)?([а-яa-z][а-яa-z-]*(?:\s+[а-яa-z][а-яa-z-]*){0,2})"
)
TARIFF = re.compile(r"тариф|стоим|цен[ауые]|сколько\s+(?:обойдет|будет|стоит)|бесплатн|₸")


def delivery_tariff_reply(
    session: Session, question: str, history: list[Message]
) -> tuple[str | None, bool]:
    pending_city = bool(history and history[-1].is_clarification
                        and history[-1].content == DELIVERY_CITY_QUESTION)
    normalized = normalize(history[-2].content if pending_city and len(history) >= 2 else question)
    delivery_mention = re.search(TOPIC_PATTERNS["delivery"], normalized)
    if not delivery_mention:
        return None, False

    destination = DELIVERY_DESTINATION.search(normalized, delivery_mention.end())
    city_reply = normalize(question).strip(" .!?") if pending_city else None
    if not (destination or pending_city or TARIFF.search(normalized)):
        return None, False
    if not destination and not pending_city:
        return DELIVERY_CITY_QUESTION, True

    city = city_reply if pending_city else destination[1]
    rules = session.scalars(select(KnowledgeRule).where(
        KnowledgeRule.topic == "delivery", KnowledgeRule.city.is_not(None),
    ).order_by(KnowledgeRule.id))
    matching = [
        rule for rule in rules
        if city and rule.city and re.match(rf"{city_pattern(rule.city)}\b", city)
        and rule.content.strip()
    ]
    if TARIFF.search(normalized):
        matching = [rule for rule in matching if TARIFF.search(normalize(f"{rule.title} {rule.content}"))]
    if not matching:
        return None, False
    if len(matching) == 1 and TARIFF.search(normalized):
        rule = matching[0]
        remaining = normalized[destination.start(1):].strip(" ?.!") if destination else city_reply
        if rule.city and remaining and re.fullmatch(city_pattern(rule.city), remaining):
            return rule.content, False
    return None, False


def city_pattern(city: str) -> str:
    city = normalize(city)
    if city.endswith("а"):
        return re.escape(city[:-1]) + "[ауеы]"
    if city.endswith("я"):
        return re.escape(city[:-1]) + "[яюеи]"
    return re.escape(city)
