"""Tests for SendToWegmansIntentHandler."""
import json
from unittest.mock import MagicMock, patch

import pytest


def test_send_to_wegmans_empty_list(client, send_to_wegmans_request, mock_firestore):
    """When the list is empty, the handler says so and does NOT enqueue a job."""
    mock_list_svc = MagicMock()
    mock_list_svc.get_items.return_value = []
    mock_cart_svc = MagicMock()

    with patch("app.alexa.dependencies.get_list_service", return_value=mock_list_svc), \
         patch("app.alexa.dependencies.get_cart_service", return_value=mock_cart_svc):
        resp = client.post(
            "/alexa",
            data=json.dumps(send_to_wegmans_request),
            content_type="application/json",
        )

    assert resp.status_code == 200
    body = resp.get_json()
    output = body["response"]["outputSpeech"]["text"]
    assert "empty" in output.lower()
    mock_cart_svc.enqueue_cart_job.assert_not_called()


def test_send_to_wegmans_enqueues_job(client, send_to_wegmans_request, mock_firestore):
    """When items exist, enqueue_cart_job is called and the response acknowledges it."""
    mock_list_svc = MagicMock()
    mock_list_svc.get_items.return_value = ["whole milk", "eggs", "bread"]
    mock_cart_svc = MagicMock()
    mock_cart_svc.enqueue_cart_job.return_value = "test-job-id"

    with patch("app.alexa.dependencies.get_list_service", return_value=mock_list_svc), \
         patch("app.alexa.dependencies.get_cart_service", return_value=mock_cart_svc), \
         patch("app.alexa.handlers.send_to_wegmans._send_progressive_response"):
        resp = client.post(
            "/alexa",
            data=json.dumps(send_to_wegmans_request),
            content_type="application/json",
        )

    assert resp.status_code == 200
    mock_cart_svc.enqueue_cart_job.assert_called_once()
    body = resp.get_json()
    output = body["response"]["outputSpeech"]["text"]
    assert "3" in output or "cart" in output.lower()
