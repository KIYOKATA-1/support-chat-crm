from collections.abc import Iterator
from dataclasses import dataclass


@dataclass(frozen=True)
class IncomingText:
    meta_id: str
    sender_id: str
    body: str


def objects(value: object) -> Iterator[dict]:
    if isinstance(value, list):
        yield from (item for item in value if isinstance(item, dict))


def incoming_texts(payload: object, phone_number_id: str) -> Iterator[IncomingText]:
    if not isinstance(payload, dict) or payload.get("object") != "whatsapp_business_account":
        return

    for entry in objects(payload.get("entry")):
        for change in objects(entry.get("changes")):
            value = change.get("value")
            if change.get("field") != "messages" or not isinstance(value, dict):
                continue
            metadata = value.get("metadata")
            if not isinstance(metadata, dict) or metadata.get("phone_number_id") != phone_number_id:
                continue

            for message in objects(value.get("messages")):
                if message.get("type") != "text":
                    continue
                text = message.get("text")
                body = text.get("body") if isinstance(text, dict) else None
                meta_id, sender_id = message.get("id"), message.get("from")
                if all(isinstance(item, str) and item for item in (meta_id, sender_id, body)):
                    yield IncomingText(meta_id, sender_id, body)
