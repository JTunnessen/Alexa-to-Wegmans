"""
Lazy singletons for services used by Alexa intent handlers.
Initialized on first use so tests can patch them cleanly.
"""
from functools import lru_cache

from flask import current_app


def _settings():
    return current_app.config["SETTINGS"]


@lru_cache(maxsize=1)
def _db():
    from app.gcp.firestore import get_client
    return get_client()


def get_list_service():
    from app.services.list_service import GroceryListService
    return GroceryListService(db=_db())


def get_cart_service():
    from app.services.cart_service import CartService
    from app.services.notification_service import NotificationService
    from app.wegmans.api_client import WegmansApiClient

    s = _settings()
    api_client = WegmansApiClient(
        api_key=s.WEGMANS_API_KEY,
        store_id=s.WEGMANS_STORE_ID,
    )
    notification_service = NotificationService(
        alexa_client_id=s.ALEXA_CLIENT_ID,
        alexa_client_secret=s.ALEXA_CLIENT_SECRET,
        telegram_bot_token=s.TELEGRAM_BOT_TOKEN,
        telegram_chat_id=s.TELEGRAM_CHAT_ID,
    )
    return CartService(
        db=_db(),
        api_client=api_client,
        wegmans_username=s.WEGMANS_USERNAME,
        wegmans_password=s.WEGMANS_PASSWORD,
        wegmans_store_id=s.WEGMANS_STORE_ID,
        notification_service=notification_service,
    )
