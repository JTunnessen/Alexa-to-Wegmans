"""Tests for GroceryListService using a mock Firestore client."""
from unittest.mock import MagicMock, call, patch

import pytest

from app.services.list_service import GroceryListService


@pytest.fixture
def db():
    return MagicMock()


@pytest.fixture
def svc(db):
    return GroceryListService(db=db)


def test_add_item_writes_to_firestore(svc, db):
    item_id = svc.add_item("user-123", "whole milk")
    assert isinstance(item_id, str)
    # Verify the Firestore set() was called with the correct name
    set_call = db.collection().document().collection().document().set
    set_call.assert_called_once()
    args = set_call.call_args[0][0]
    assert args["name"] == "whole milk"


def test_remove_item_found(svc, db):
    mock_doc = MagicMock()
    db.collection().document().collection().where().limit().stream.return_value = [mock_doc]

    result = svc.remove_item("user-123", "eggs")

    assert result is True
    mock_doc.reference.delete.assert_called_once()


def test_remove_item_not_found(svc, db):
    db.collection().document().collection().where().limit().stream.return_value = []

    result = svc.remove_item("user-123", "eggs")

    assert result is False


def test_get_items_returns_names(svc, db):
    mock_docs = [
        MagicMock(**{"to_dict.return_value": {"name": "milk"}}),
        MagicMock(**{"to_dict.return_value": {"name": "eggs"}}),
    ]
    db.collection().document().collection().order_by().stream.return_value = mock_docs

    items = svc.get_items("user-123")

    assert items == ["milk", "eggs"]


def test_clear_list_deletes_all(svc, db):
    mock_docs = [MagicMock(), MagicMock(), MagicMock()]
    db.collection().document().collection().stream.return_value = mock_docs

    count = svc.clear_list("user-123")

    assert count == 3
    for doc in mock_docs:
        doc.reference.delete.assert_called_once()


def test_clear_list_empty(svc, db):
    db.collection().document().collection().stream.return_value = []

    count = svc.clear_list("user-123")

    assert count == 0
