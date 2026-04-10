from ask_sdk_core.dispatch_components import AbstractRequestHandler
from ask_sdk_core.handler_input import HandlerInput
from ask_sdk_core.utils import is_request_type
from ask_sdk_model import Response


class LaunchRequestHandler(AbstractRequestHandler):
    def can_handle(self, handler_input: HandlerInput) -> bool:
        return is_request_type("LaunchRequest")(handler_input)

    def handle(self, handler_input: HandlerInput) -> Response:
        speech = (
            "Welcome to Wegmans Shopper! "
            "You can add items to your grocery list, view your list, "
            "or send it to Wegmans to fill your cart. "
            "What would you like to do?"
        )
        return (
            handler_input.response_builder
            .speak(speech)
            .ask("What would you like to add to your list?")
            .response
        )
