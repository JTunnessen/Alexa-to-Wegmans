import logging

from ask_sdk_core.dispatch_components import AbstractRequestInterceptor
from ask_sdk_core.handler_input import HandlerInput

logger = logging.getLogger(__name__)


class RequestLoggerInterceptor(AbstractRequestInterceptor):
    def process(self, handler_input: HandlerInput) -> None:
        request_type = handler_input.request_envelope.request.object_type
        logger.info("Alexa request: %s", request_type)
