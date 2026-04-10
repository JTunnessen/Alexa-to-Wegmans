"""Tests for AddItemIntentHandler."""
import json
from unittest.mock import MagicMock, patch

import pytest


def test_add_item_returns_confirmation(client, add_item_request, mock_firestore):
    """Adding an item returns a speech confirmation containing the item name."""
    # Patch the list service so Firestore is not actually called
    mock_svc = MagicMock()
    with patch("app.alexa.dependencies.get_list_service", return_value=mock_svc):
        resp = client.post(
            "/alexa",
            data=json.dumps(add_item_request),
            content_type="application/json",
        )

    assert resp.status_code == 200
    body = resp.get_json()
    output = body["response"]["outputSpeech"]["text"]
    assert "whole milk" in output.lower()
    mock_svc.add_item.assert_called_once()


def test_add_item_missing_slot_prompts_user(client, add_item_request, mock_firestore):
    """When the item slot is empty, the handler asks the user what to add."""
    request_copy = json.loads(json.dumps(add_item_request))
    request_copy["request"]["intent"]["slots"]["item"]["value"] = None

    mock_svc = MagicMock()
    with patch("app.alexa.dependencies.get_list_service", return_value=mock_svc):
        resp = client.post(
            "/alexa",
            data=json.dumps(request_copy),
            content_type="application/json",
        )

    assert resp.status_code == 200
    body = resp.get_json()
    output = body["response"]["outputSpeech"]["text"]
    assert "what item" in output.lower() or "what would you like" in output.lower()
    mock_svc.add_item.assert_not_called()
