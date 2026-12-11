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
DELIVERY = re.compile(r"доставк[ау](?:\s+в\s+(.+))?", re.IGNORECASE)
CITY = re.compile(r"[^\W\d_]+(?:[- ][^\W\d_]+){0,2}")
NOT_CITY = {"да", "нет", "не знаю", "доставка", "самовывоз", "оплата", "заказ", "возврат", "привет", "спасибо"}


def asks_ticket_status(text: str) -> bool:
    normalized = text.casefold().strip(" .?!")
    return bool(TICKET_WORD.search(normalized) and (
        TICKET_STATUS.search(normalized) or TICKET_WORD.fullmatch(normalized)
    ))


def city_name(text: str) -> str | None:
    name = re.sub(r"^(?:город\s+|г\.\s*|в\s+)", "", text.strip(" .!"), flags=re.IGNORECASE)
    if len(name) > 65 or not CITY.fullmatch(name) or name.casefold() in NOT_CITY:
        return None
    # Accept lowercase single names and name-like phrases such as «Нижний Новгород».
    if " " in name and not all(part[0].isupper() for part in name.split()):
        return None
    return name


def clarify_delivery(expected: str | None, text: str) -> tuple[str, str | None] | None:
    answer = text.strip(" .!")
    if expected and answer.casefold() == "самовывоз":
        return PICKUP_HANDOFF, None
    if expected == "delivery_method":
        delivery = DELIVERY.fullmatch(answer)
        if delivery:
            name = city_name(delivery[1]) if delivery[1] else None
            if name:
                return f"Город доставки - {name}. {DELIVERY_HANDOFF}", None
            return CITY_QUESTION, "delivery_city"
    elif expected == "delivery_city":
        name = city_name(answer)
        if name:
            return f"Город доставки - {name}. {DELIVERY_HANDOFF}", None
    return None
