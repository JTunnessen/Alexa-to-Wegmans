from ask_sdk_core.dispatch_components import AbstractRequestHandler
from ask_sdk_core.handler_input import HandlerInput
from ask_sdk_core.utils import is_intent_name
from ask_sdk_model import Response


class HelpIntentHandler(AbstractRequestHandler):
    def can_handle(self, handler_input: HandlerInput) -> bool:
        return is_intent_name("AMAZON.HelpIntent")(handler_input)

    def handle(self, handler_input: HandlerInput) -> Response:
        speech = (
            "Here's what you can do with Wegmans Shopper: "
            "Say 'add milk' to add an item to your list. "
            "Say 'what's on my list' to hear your items. "
            "Say 'remove eggs' to take something off. "
            "Say 'clear my list' to start fresh. "
            "And say 'send my list to Wegmans' when you're ready to fill your cart. "
            "What would you like to do?"
        )
        return (
            handler_input.response_builder
            .speak(speech)
            .ask("What would you like to do?")
            .response
        )
