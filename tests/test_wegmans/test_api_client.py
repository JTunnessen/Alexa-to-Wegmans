"""Tests for WegmansApiClient."""
from unittest.mock import MagicMock, patch

import pytest

from app.wegmans.api_client import WegmansApiClient
from app.wegmans.models import SearchResult


@pytest.fixture
def client():
    return WegmansApiClient(api_key="test-key", store_id="59")


def test_search_products_returns_results(client, wegmans_search_response):
    mock_resp = MagicMock()
    mock_resp.raise_for_status.return_value = None
    mock_resp.json.return_value = wegmans_search_response

    with patch.object(client.session, "get", return_value=mock_resp):
        results = client.search_products("milk", limit=5)

    assert len(results) == 2
    assert isinstance(results[0], SearchResult)
    assert results[0].name == "Wegmans Organic Whole Milk"
    assert results[0].product_id == "12345"
    assert results[0].price == 4.99


def test_search_products_api_error_returns_empty(client):
    import requests as req_lib

    with patch.object(
        client.session,
        "get",
        side_effect=req_lib.RequestException("connection error"),
    ):
        results = client.search_products("milk")

    assert results == []


def test_search_products_empty_data(client):
    mock_resp = MagicMock()
    mock_resp.raise_for_status.return_value = None
    mock_resp.json.return_value = {"data": [], "total": 0}

    with patch.object(client.session, "get", return_value=mock_resp):
        results = client.search_products("unobtainium")

    assert results == []
