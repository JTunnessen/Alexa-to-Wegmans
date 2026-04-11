"""Tests for NotificationService."""
from unittest.mock import MagicMock, patch

import pytest

from app.services.notification_service import NotificationService


@pytest.fixture
def svc():
    return NotificationService(
        alexa_client_id="test-client-id",
        alexa_client_secret="test-client-secret",
        telegram_bot_token="test-bot-token",
        telegram_chat_id="123456789",
    )


def test_telegram_notification_sent(svc):
    mock_resp = MagicMock()
    mock_resp.ok = True

    with patch("app.services.notification_service.requests.post", return_value=mock_resp) as mock_post:
        svc.send_telegram_notification(
            filled_count=5,
            total_count=5,
            review_url="https://myapp.run.app/cart-review/abc123",
        )

    mock_post.assert_called_once()
    call_kwargs = mock_post.call_args[1]
    payload = call_kwargs["json"]
    assert payload["chat_id"] == "123456789"
    assert "5" in payload["text"]
    assert "wegmans.com/cart" in payload["text"]
    assert "cart-review" in payload["text"]


def test_telegram_skipped_if_no_token():
    svc = NotificationService(
        alexa_client_id="id",
        alexa_client_secret="secret",
        telegram_bot_token="",
        telegram_chat_id="",
    )
    with patch("app.services.notification_service.requests.post") as mock_post:
        svc.send_telegram_notification(filled_count=3, total_count=5)
    mock_post.assert_not_called()


def test_cart_message_full():
    msg = NotificationService._cart_message(5, 5)
    assert "all 5" in msg.lower()
    assert "ready" in msg.lower()


def test_cart_message_partial():
    msg = NotificationService._cart_message(3, 5)
    assert "3 of 5" in msg.lower()
    assert "partial" in msg.lower()
