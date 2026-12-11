import re


INTENT_REPLIES = {
    "manager": "Если хотите передать вопрос менеджеру, нажмите «Позвать менеджера».",
    "payment": "Условия оплаты уточнит менеджер. Нажмите «Позвать менеджера», чтобы передать вопрос.",
    "return": "Условия возврата и обмена уточнит менеджер. Нажмите «Позвать менеджера», чтобы передать вопрос.",
    "order_status": (
        "В чате нет доступа к статусу заказа. Нажмите «Позвать менеджера», чтобы передать вопрос о заказе."
    ),
    "other": (
        "Я не смог определить тему. Напишите, ваш вопрос о доставке, оплате или возврате, "
        "или нажмите «Позвать менеджера»."
    ),
}
GREETINGS = {"здравствуйте", "здраствуйте", "привет", "добрый день"}
GREETING_REPLY = "Здравствуйте! Чем могу помочь?"
BOT_UNAVAILABLE = (
    "Бот временно недоступен. Сообщение сохранено. Нажмите «Позвать менеджера», чтобы передать вопрос."
)
DELIVERY_QUESTION = "Что вас интересует: доставка или самовывоз?"
CITY_QUESTION = "В какой город нужна доставка?"
DELIVERY_HANDOFF = "Условия доставки уточнит менеджер. Нажмите «Позвать менеджера», чтобы передать вопрос."
PICKUP_HANDOFF = "Условия самовывоза уточнит менеджер. Нажмите «Позвать менеджера», чтобы передать вопрос."

TICKET_WORD = re.compile(r"\bзаявк\w*\b")
TICKET_STATUS = re.compile(r"\b(?:статус\w*|номер\w*|этап\w*|что с|как там|где|есть ли|когда)\b")
DELIVERY = re.compile(r"\b(?:доставк\w*|доставит\w*|доставля\w*|привез\w*)\b", re.IGNORECASE)
PICKUP = re.compile(r"\b(?:самовывоз\w*|забрать (?:самому|самостоятельно))\b", re.IGNORECASE)
RECEIVING_OPTIONS = re.compile(r"\b(?:вариант\w*|способ\w*)\s+получения\b", re.IGNORECASE)
RECEIVING_TOPIC = re.compile(
    r"(?:у меня\s+)?вопрос\s+(?:по|о|про|насч[её]т)\s+(?:доставк\w*|самовывоз\w*)",
    re.IGNORECASE,
)
COST = re.compile(r"\b(?:стоимост\w*|стои[тм]\w*|цен[ауые]|тариф\w*|платн\w*|бесплатн\w*|обойд[её]тся)\b", re.IGNORECASE)
DESTINATION = re.compile(
    r"\b(?:[Вв]|[Дд]о)\s+(?:(?:город|г\.)\s+)?([А-ЯЁа-яёA-Za-z]+(?:-[А-ЯЁа-яёA-Za-z]+)*"
    r"(?:\s+[А-ЯЁA-Z][а-яёa-z]+(?:-[а-яёa-z]+)*){0,2})"
)
CITY = re.compile(r"[^\W\d_]+(?:[- ][^\W\d_]+){0,2}")
NOT_CITY = {
    "да", "нет", "не знаю", "доставка", "самовывоз", "оплата", "заказ", "возврат", "привет", "спасибо",
    "стоимость", "цена", "сколько", "город", "мой", "ваш", "наш", "какой", "пункт", "наличии", "гарантия",
}


def asks_ticket_status(text: str) -> bool:
    normalized = text.casefold().strip(" .?!")
    return bool(TICKET_WORD.search(normalized) and (
        TICKET_STATUS.search(normalized) or TICKET_WORD.fullmatch(normalized)
    ))


def is_receiving_topic(text: str) -> bool:
    return bool(RECEIVING_OPTIONS.search(text) or RECEIVING_TOPIC.fullmatch(text.strip(" .?!…")))


def city_name(text: str) -> str | None:
    name = re.sub(r"^(?:город\s+|г\.\s*|в\s+)", "", text.strip(" .!"), flags=re.IGNORECASE)
    if len(name) > 65 or not CITY.fullmatch(name) or name.casefold() in NOT_CITY:
        return None
    # Accept lowercase single names and name-like phrases such as «Нижний Новгород».
    if " " in name and not all(part[0].isupper() for part in name.split()):
        return None
    return name


def delivery_city(text: str) -> str | None:
    for match in DESTINATION.finditer(text):
        name = city_name(match[1])
        if name:
            return name
    return None


def delivery_reply(text: str, previous: str = "") -> tuple[str, str | None]:
    method = None
    city = None
    wants_cost = False
    turns = [*previous.splitlines(), text]
    for index, turn in enumerate(turns):
        shipping = bool(DELIVERY.search(turn))
        pickup = bool(PICKUP.search(turn))
        if shipping != pickup:
            method = "delivery" if shipping else "pickup"
        city = delivery_city(turn) or (city_name(turn) if index else None) or city
        wants_cost = wants_cost or bool(COST.search(turn))

    if method is None:
        return DELIVERY_QUESTION, "delivery_method"
    if method == "pickup":
        if wants_cost:
            return "Стоимость самовывоза уточнит менеджер. Хотите передать ему вопрос?", None
        return PICKUP_HANDOFF, None
    if city is None:
        return CITY_QUESTION, "delivery_city"
    if wants_cost:
        # A city supplied on its own is often in the nominative case.
        city = city[0].upper() + city[1:]
        ending = {"а": "у", "я": "ю"}.get(city[-1])
        destination = city[:-1] + ending if ending else city
        return f"Стоимость доставки в {destination} уточнит менеджер. Хотите передать ему вопрос?", None
    return f"Город доставки — {city}. {DELIVERY_HANDOFF}", None


def is_delivery_followup(text: str) -> bool:
    return bool(DELIVERY.search(text) or PICKUP.search(text) or COST.search(text) or delivery_city(text)
                or ("?" not in text and city_name(text)))
