import logging

from ask_sdk_core.dispatch_components import AbstractResponseInterceptor
from ask_sdk_core.handler_input import HandlerInput
from ask_sdk_model import Response

logger = logging.getLogger(__name__)


class ResponseLoggerInterceptor(AbstractResponseInterceptor):
    def process(self, handler_input: HandlerInput, response: Response) -> None:
        speech = getattr(
            getattr(response, "output_speech", None), "ssml", None
        ) or getattr(
            getattr(response, "output_speech", None), "text", "—"
        )
        logger.info("Alexa response: %s", speech)
