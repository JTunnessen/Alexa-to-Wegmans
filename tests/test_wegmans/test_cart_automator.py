"""Tests for WegmansCartAutomator (browser-based search)."""
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.wegmans.cart_automator import WegmansCartAutomator
from app.wegmans.models import CartResult


@pytest.fixture
def automator():
    return WegmansCartAutomator(
        username="test@example.com",
        password="password",
        store_id="59",
    )


def test_cart_result_added():
    r = CartResult(item_query="milk", product_name="Wegmans Milk", added=True)
    assert r.added is True
    assert r.item_query == "milk"


def test_cart_result_not_added():
    r = CartResult(
        item_query="dragon fruit",
        product_name=None,
        added=False,
        error="No search result found",
    )
    assert r.added is False
    assert r.error is not None


def test_automator_initialises(automator):
    assert automator.username == "test@example.com"
    assert automator.store_id == "59"
    assert automator.final_storage_state is None
