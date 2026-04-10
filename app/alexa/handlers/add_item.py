from ask_sdk_core.dispatch_components import AbstractRequestHandler
from ask_sdk_core.handler_input import HandlerInput
from ask_sdk_core.utils import is_intent_name
from ask_sdk_model import Response

from app.alexa.dependencies import get_list_service


class AddItemIntentHandler(AbstractRequestHandler):
    def can_handle(self, handler_input: HandlerInput) -> bool:
        return is_intent_name("AddItemIntent")(handler_input)

    def handle(self, handler_input: HandlerInput) -> Response:
        user_id: str = handler_input.request_envelope.session.user.user_id
        slots = handler_input.request_envelope.request.intent.slots or {}
        item_slot = slots.get("item")

        if not item_slot or not item_slot.value:
            return (
                handler_input.response_builder
                .speak("What item would you like to add?")
                .ask("What should I add to your grocery list?")
                .response
            )

        item_name: str = item_slot.value.strip()
        get_list_service().add_item(user_id, item_name)

        return (
            handler_input.response_builder
            .speak(f"Added {item_name} to your list.")
            .ask("Anything else to add?")
            .set_should_end_session(False)
            .response
        )
