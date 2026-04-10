import logging

from ask_sdk_core.dispatch_components import AbstractExceptionHandler
from ask_sdk_core.handler_input import HandlerInput
from ask_sdk_model import Response

logger = logging.getLogger(__name__)


class GenericErrorHandler(AbstractExceptionHandler):
    def can_handle(self, handler_input: HandlerInput, exception: Exception) -> bool:
        return True

    def handle(self, handler_input: HandlerInput, exception: Exception) -> Response:
        logger.error("Unhandled exception: %s", exception, exc_info=True)
        return (
            handler_input.response_builder
            .speak(
                "Sorry, something went wrong. Please try again."
            )
            .ask("What would you like to do?")
            .response
        )
