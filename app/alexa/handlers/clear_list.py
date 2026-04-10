from ask_sdk_core.dispatch_components import AbstractRequestHandler
from ask_sdk_core.handler_input import HandlerInput
from ask_sdk_core.utils import is_intent_name
from ask_sdk_model import Response

from app.alexa.dependencies import get_list_service


class ClearListIntentHandler(AbstractRequestHandler):
    def can_handle(self, handler_input: HandlerInput) -> bool:
        return is_intent_name("ClearListIntent")(handler_input)

    def handle(self, handler_input: HandlerInput) -> Response:
        user_id: str = handler_input.request_envelope.session.user.user_id
        count = get_list_service().clear_list(user_id)

        if count == 0:
            speech = "Your grocery list is already empty."
        elif count == 1:
            speech = "Done! I removed 1 item from your list."
        else:
            speech = f"Done! I cleared all {count} items from your list."

        return (
            handler_input.response_builder
            .speak(speech)
            .set_should_end_session(False)
            .response
        )
