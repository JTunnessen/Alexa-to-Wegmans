import logging
import time
import uuid
from datetime import datetime, timedelta, timezone

import requests

logger = logging.getLogger(__name__)

LWA_TOKEN_URL = "https://api.amazon.com/auth/o2/token"
ALEXA_PROACTIVE_EVENTS_URL = "https://api.amazonalexa.com/v1/proactiveEvents"
TELEGRAM_API_BASE = "https://api.telegram.org"


class NotificationService:
    """
    Sends cart-ready notifications via:
      1. Alexa Proactive Events API (Echo chime + announcement)
      2. Telegram Bot API (message with cart link)
    """

    def __init__(
        self,
        alexa_client_id: str,
        alexa_client_secret: str,
        telegram_bot_token: str,
        telegram_chat_id: str,
    ):
        self.alexa_client_id = alexa_client_id
        self.alexa_client_secret = alexa_client_secret
        self.telegram_bot_token = telegram_bot_token
        self.telegram_chat_id = telegram_chat_id

        self._alexa_access_token: str | None = None
        self._alexa_token_expiry: float = 0

    # ─── Public API ───────────────────────────────────────────────────────────

    def notify_cart_ready(
        self,
        user_id: str,
        filled_count: int,
        total_count: int,
        review_url: str = "",
    ) -> None:
        """Fire both notifications. Errors in one do not suppress the other."""
        self._send_alexa_notification(user_id, filled_count, total_count, review_url)
        self.send_telegram_notification(filled_count, total_count, review_url)

    # ─── Alexa Proactive Events ───────────────────────────────────────────────

    def _send_alexa_notification(
        self,
        user_id: str,
        filled_count: int,
        total_count: int,
        review_url: str = "",
    ) -> None:
        try:
            token = self._get_alexa_access_token()
            now = datetime.now(timezone.utc)
            payload = {
                "timestamp": now.isoformat(),
                "referenceId": str(uuid.uuid4()),
                "expiryTime": (now + timedelta(hours=1)).isoformat(),
                "event": {
                    "name": "AMAZON.MessageAlert.Activated",
                    "payload": {
                        "messageGroup": {
                            "creator": {"name": "Wegmans Shopper"},
                            "count": 1,
                            "urgency": "URGENT",
                        },
                        "state": {"status": "UNREAD"},
                    },
                },
                "localizedAttributes": [
                    {
                        "locale": "en-US",
                        "creatorName": "Wegmans Shopper",
                        "messageSummary": self._cart_message(
                            filled_count, total_count, review_url
                        ),
                    }
                ],
                "relevantAudience": {
                    "type": "Unicast",
                    "payload": {"user": user_id},
                },
            }
            resp = requests.post(
                ALEXA_PROACTIVE_EVENTS_URL,
                json=payload,
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                },
                timeout=10,
            )
            if resp.status_code not in (200, 202):
                logger.error(
                    "Alexa proactive event failed: %d %s",
                    resp.status_code,
                    resp.text,
                )
            else:
                logger.info("Alexa proactive event sent for user %s", user_id[:8])
        except Exception as exc:
            logger.error("Alexa notification error: %s", exc)

    def _get_alexa_access_token(self) -> str:
        if self._alexa_access_token and time.time() < self._alexa_token_expiry - 60:
            return self._alexa_access_token

        resp = requests.post(
            LWA_TOKEN_URL,
            data={
                "grant_type": "client_credentials",
                "client_id": self.alexa_client_id,
                "client_secret": self.alexa_client_secret,
                "scope": "alexa::proactive_events",
            },
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
        self._alexa_access_token = data["access_token"]
        self._alexa_token_expiry = time.time() + data["expires_in"]
        return self._alexa_access_token

    # ─── Telegram ─────────────────────────────────────────────────────────────

    def send_telegram_notification(
        self, filled_count: int, total_count: int, review_url: str = ""
    ) -> None:
        if not self.telegram_bot_token or not self.telegram_chat_id:
            logger.warning("Telegram credentials not configured, skipping")
            return

        try:
            review_line = (
                f"\n[See what was added]({review_url})" if review_url else ""
            )
            message = (
                f"*Wegmans cart ready!*\n"
                f"{filled_count}/{total_count} items added."
                f"{review_line}\n"
                f"[Open Wegmans cart](https://www.wegmans.com/cart)"
            )
            resp = requests.post(
                f"{TELEGRAM_API_BASE}/bot{self.telegram_bot_token}/sendMessage",
                json={
                    "chat_id": self.telegram_chat_id,
                    "text": message,
                    "parse_mode": "Markdown",
                    "disable_web_page_preview": False,
                },
                timeout=10,
            )
            if not resp.ok:
                logger.error(
                    "Telegram notification failed: %d %s",
                    resp.status_code,
                    resp.text,
                )
            else:
                logger.info("Telegram notification sent")
        except Exception as exc:
            logger.error("Telegram notification error: %s", exc)

    # ─── Helpers ──────────────────────────────────────────────────────────────

    @staticmethod
    def _cart_message(filled_count: int, total_count: int, review_url: str = "") -> str:
        review_hint = f" Review at: {review_url}" if review_url else ""
        if filled_count == total_count:
            return (
                f"Your Wegmans cart is ready! All {total_count} items have been added."
                f"{review_hint} Then open the Wegmans app to checkout."
            )
        return (
            f"Your Wegmans cart is partially filled. "
            f"{filled_count} of {total_count} items were added."
            f"{review_hint} Open the Wegmans app to complete your order."
        )
