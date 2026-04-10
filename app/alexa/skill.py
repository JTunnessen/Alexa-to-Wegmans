from ask_sdk_core.skill_builder import SkillBuilder
from flask_ask_sdk.skill_adapter import SkillAdapter

from app.alexa.handlers.add_item import AddItemIntentHandler
from app.alexa.handlers.cancel_stop import CancelAndStopIntentHandler
from app.alexa.handlers.clear_list import ClearListIntentHandler
from app.alexa.handlers.error import GenericErrorHandler
from app.alexa.handlers.help import HelpIntentHandler
from app.alexa.handlers.launch import LaunchRequestHandler
from app.alexa.handlers.remove_item import RemoveItemIntentHandler
from app.alexa.handlers.send_to_wegmans import SendToWegmansIntentHandler
from app.alexa.handlers.view_list import ViewListIntentHandler
from app.alexa.interceptors.request_logger import RequestLoggerInterceptor
from app.alexa.interceptors.response_logger import ResponseLoggerInterceptor
from app.config import Settings


def build_skill_adapter(settings: Settings) -> SkillAdapter:
    """Assemble the Alexa SkillBuilder and return a Flask-compatible adapter."""
    sb = SkillBuilder()

    # Request handlers (checked in registration order)
    sb.add_request_handler(LaunchRequestHandler())
    sb.add_request_handler(AddItemIntentHandler())
    sb.add_request_handler(RemoveItemIntentHandler())
    sb.add_request_handler(ViewListIntentHandler())
    sb.add_request_handler(ClearListIntentHandler())
    sb.add_request_handler(SendToWegmansIntentHandler())
    sb.add_request_handler(HelpIntentHandler())
    sb.add_request_handler(CancelAndStopIntentHandler())

    # Exception handler
    sb.add_exception_handler(GenericErrorHandler())

    # Interceptors
    sb.add_global_request_interceptor(RequestLoggerInterceptor())
    sb.add_global_response_interceptor(ResponseLoggerInterceptor())

    return SkillAdapter(
        skill=sb.create(),
        skill_id=settings.ALEXA_SKILL_ID,
        app=None,  # registered later via skill_adapter.register(app=app)
    )
