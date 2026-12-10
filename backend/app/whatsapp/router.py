import hmac
import json
import logging
from os import getenv
from typing import Annotated

from dotenv import dotenv_values
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import PlainTextResponse

from ..db import env_path, open_session
from .payload import IncomingText, incoming_texts
from .service import store_incoming_text


WEBHOOK_PATH = "/webhooks/whatsapp"
config = dotenv_values(env_path, interpolate=False)
verify_token = getenv("WHATSAPP_VERIFY_TOKEN", config.get("WHATSAPP_VERIFY_TOKEN"))
app_secret = getenv("WHATSAPP_APP_SECRET", config.get("WHATSAPP_APP_SECRET"))
phone_number_id = getenv("WHATSAPP_PHONE_NUMBER_ID", config.get("WHATSAPP_PHONE_NUMBER_ID"))

logger = logging.getLogger(__name__)
router = APIRouter(tags=["WhatsApp"])


class WebhookAccessLogFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        # Uvicorn logs the query string, which contains Meta's verification token.
        if isinstance(record.args, tuple) and len(record.args) == 5:
            client, method, url, version, status = record.args
            path = url.partition("?")[0]
            if path.rstrip("/").endswith(WEBHOOK_PATH):
                record.args = (client, method, path, version, status)
        return True


logging.getLogger("uvicorn.access").addFilter(WebhookAccessLogFilter())


@router.get(WEBHOOK_PATH, response_class=PlainTextResponse)
def verify_webhook(request: Request) -> PlainTextResponse:
    if not verify_token:
        raise HTTPException(status_code=503, detail="WhatsApp webhook unavailable")

    query = request.query_params
    token = query.get("hub.verify_token", "")
    challenge = query.get("hub.challenge")
    if (
        query.get("hub.mode") != "subscribe"
        or not hmac.compare_digest(token.encode(), verify_token.encode())
        or not challenge
    ):
        raise HTTPException(status_code=403, detail="Webhook verification failed")

    return PlainTextResponse(challenge, headers={"Cache-Control": "no-store"})


async def authenticate_delivery(request: Request) -> list[IncomingText]:
    if not app_secret or not phone_number_id:
        raise HTTPException(status_code=503, detail="WhatsApp webhook unavailable")

    body = await request.body()
    expected = b"sha256=" + hmac.digest(app_secret.encode(), body, "sha256").hex().encode()
    provided = request.headers.get("X-Hub-Signature-256", "").encode()
    if not hmac.compare_digest(provided, expected):
        raise HTTPException(status_code=403, detail="Invalid webhook signature")

    try:
        payload = json.loads(body)
    except (ValueError, RecursionError):
        raise HTTPException(status_code=400, detail="Invalid webhook JSON") from None

    return list(incoming_texts(payload, phone_number_id))


@router.post(WEBHOOK_PATH, response_class=Response)
def receive_webhook(messages: Annotated[list[IncomingText], Depends(authenticate_delivery)]) -> Response:
    if messages:
        try:
            with open_session() as session:
                for message in messages:
                    store_incoming_text(session, phone_number_id, message)
        except Exception:
            # Database and classifier errors can contain payload data.
            logger.error("WhatsApp delivery could not be processed")
            raise HTTPException(status_code=503, detail="WhatsApp delivery could not be processed") from None

    return Response(status_code=200)
