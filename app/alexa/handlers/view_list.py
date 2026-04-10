from ask_sdk_core.dispatch_components import AbstractRequestHandler
from ask_sdk_core.handler_input import HandlerInput
from ask_sdk_core.utils import is_intent_name
from ask_sdk_model import Response

from app.alexa.dependencies import get_list_service


class ViewListIntentHandler(AbstractRequestHandler):
    def can_handle(self, handler_input: HandlerInput) -> bool:
        return is_intent_name("ViewListIntent")(handler_input)

    def handle(self, handler_input: HandlerInput) -> Response:
        user_id: str = handler_input.request_envelope.session.user.user_id
        items = get_list_service().get_items(user_id)

        if not items:
            speech = "Your grocery list is empty. Try adding some items."
        elif len(items) == 1:
            speech = f"You have 1 item on your list: {items[0]}."
        else:
            joined = ", ".join(items[:-1]) + f", and {items[-1]}"
            speech = f"You have {len(items)} items on your list: {joined}."

        return (
            handler_input.response_builder
            .speak(speech)
            .set_should_end_session(False)
            .response
        )
