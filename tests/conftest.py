"""
Shared pytest fixtures for all test modules.
All GCP / external calls are mocked — tests run fully offline.
"""
import json
import os
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# Force signature/timestamp verification off for all tests
os.environ.setdefault("VERIFY_SIGNATURE", "false")
os.environ.setdefault("VERIFY_TIMESTAMP", "false")
os.environ.setdefault("ALEXA_SKILL_ID", "amzn1.ask.skill.test-skill-id")
os.environ.setdefault("GCP_PROJECT_ID", "test-project")
os.environ.setdefault("WEGMANS_API_KEY", "test-key")
os.environ.setdefault("WEGMANS_STORE_ID", "59")
os.environ.setdefault("WEGMANS_USERNAME", "test@example.com")
os.environ.setdefault("WEGMANS_PASSWORD", "test-password")
os.environ.setdefault("ALEXA_CLIENT_ID", "test-alexa-client-id")
os.environ.setdefault("ALEXA_CLIENT_SECRET", "test-alexa-client-secret")
os.environ.setdefault("OPENCLAW_HOOK_TOKEN", "test-hook-token")
os.environ.setdefault("TELEGRAM_BOT_TOKEN", "test-telegram-token")
os.environ.setdefault("TELEGRAM_CHAT_ID", "123456789")


FIXTURES_DIR = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> dict:
    return json.loads((FIXTURES_DIR / name).read_text())


@pytest.fixture
def mock_firestore():
    """Return a mock Firestore client."""
    mock_db = MagicMock()
    with patch("app.gcp.firestore.get_client", return_value=mock_db):
        yield mock_db


@pytest.fixture
def mock_wegmans_api():
    """Return a mock WegmansApiClient."""
    mock_client = MagicMock()
    with patch(
        "app.wegmans.api_client.WegmansApiClient.search_products",
        return_value=[],
    ):
        yield mock_client


@pytest.fixture
def flask_app(mock_firestore):
    """Minimal Flask app for testing (no real GCP connections)."""
    from app import create_app
    app = create_app()
    app.config["TESTING"] = True
    return app


@pytest.fixture
def client(flask_app):
    return flask_app.test_client()


@pytest.fixture
def add_item_request():
    return load_fixture("alexa_add_item_request.json")


@pytest.fixture
def send_to_wegmans_request():
    return load_fixture("alexa_send_to_wegmans_request.json")


@pytest.fixture
def wegmans_search_response():
    return load_fixture("wegmans_search_response.json")
