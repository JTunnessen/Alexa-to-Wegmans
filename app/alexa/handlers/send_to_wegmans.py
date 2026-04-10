import logging

import requests
from ask_sdk_core.dispatch_components import AbstractRequestHandler
from ask_sdk_core.handler_input import HandlerInput
from ask_sdk_core.utils import is_intent_name
from ask_sdk_model import Response

from app.alexa.dependencies import get_cart_service, get_list_service

logger = logging.getLogger(__name__)


class SendToWegmansIntentHandler(AbstractRequestHandler):
    def can_handle(self, handler_input: HandlerInput) -> bool:
        return is_intent_name("SendToWegmansIntent")(handler_input)

    def handle(self, handler_input: HandlerInput) -> Response:
        user_id: str = handler_input.request_envelope.session.user.user_id
        items = get_list_service().get_items(user_id)

        if not items:
            return (
                handler_input.response_builder
                .speak(
                    "Your grocery list is empty. "
                    "Add some items first, then ask me to send them to Wegmans."
                )
                .response
            )

        # Fire a progressive response immediately so Alexa doesn't time out
        # while the background cart-fill job starts
        _send_progressive_response(
            handler_input,
            f"Got it! I'm searching Wegmans for your {len(items)} "
            f"{'item' if len(items) == 1 else 'items'}. "
            "I'll notify you when your cart is ready.",
        )

        # Start the background cart-fill job (non-blocking)
        api_access_token: str = (
            handler_input.request_envelope.context.system.api_access_token
        )
        get_cart_service().enqueue_cart_job(
            user_id=user_id,
            items=items,
            api_access_token=api_access_token,
        )

        item_word = "item" if len(items) == 1 else "items"
        return (
            handler_input.response_builder
            .speak(
                f"I've started filling your cart with {len(items)} {item_word}. "
                "Your Echo will chime and you'll get a Telegram message when "
                "the cart is ready to review in the Wegmans app."
            )
            .response
        )


def _send_progressive_response(handler_input: HandlerInput, text: str) -> None:
    """
    Call Alexa's Progressive Response API (fire-and-forget).
    This lets Alexa speak an interim message while the main handler
    continues processing — important because cart fill takes 30–120 seconds
    and Alexa times out skill responses after 8 seconds.
    """
    try:
        context = handler_input.request_envelope.context
        request = handler_input.request_envelope.request
        api_endpoint = context.system.api_endpoint
        api_token = context.system.api_access_token
        request_id = request.request_id

        requests.post(
            f"{api_endpoint}/v1/directives",
            json={
                "header": {"requestId": request_id},
                "directive": {
                    "type": "VoicePlayer.Speak",
                    "speech": text,
                },
            },
            headers={
                "Authorization": f"Bearer {api_token}",
                "Content-Type": "application/json",
            },
            timeout=3,
        )
    except Exception as exc:
        logger.warning("Progressive response failed: %s", exc)
