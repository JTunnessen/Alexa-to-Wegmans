from ask_sdk_core.dispatch_components import AbstractRequestHandler
from ask_sdk_core.handler_input import HandlerInput
from ask_sdk_core.utils import is_intent_name
from ask_sdk_model import Response

from app.alexa.dependencies import get_list_service


class RemoveItemIntentHandler(AbstractRequestHandler):
    def can_handle(self, handler_input: HandlerInput) -> bool:
        return is_intent_name("RemoveItemIntent")(handler_input)

    def handle(self, handler_input: HandlerInput) -> Response:
        user_id: str = handler_input.request_envelope.session.user.user_id
        slots = handler_input.request_envelope.request.intent.slots or {}
        item_slot = slots.get("item")

        if not item_slot or not item_slot.value:
            return (
                handler_input.response_builder
                .speak("What item would you like to remove?")
                .ask("Which item should I remove from your list?")
                .response
            )

        item_name: str = item_slot.value.strip()
        removed = get_list_service().remove_item(user_id, item_name)

        if removed:
            speech = f"Removed {item_name} from your list."
        else:
            speech = f"I couldn't find {item_name} on your list."

        return (
            handler_input.response_builder
            .speak(speech)
            .set_should_end_session(False)
            .response
        )
