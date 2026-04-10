import logging
import uuid
from typing import List

from google.cloud import firestore

logger = logging.getLogger(__name__)


class GroceryListService:
    """Manages per-user grocery lists stored in Firestore."""

    def __init__(self, db: firestore.Client):
        self.db = db

    def _list_ref(self, user_id: str):
        return (
            self.db.collection("users")
            .document(user_id)
            .collection("grocery_list")
        )

    def add_item(self, user_id: str, item_name: str) -> str:
        """Add an item to the user's grocery list. Returns the new item_id."""
        item_id = str(uuid.uuid4())
        self._list_ref(user_id).document(item_id).set({
            "item_id": item_id,
            "name": item_name.strip().lower(),
            "added_at": firestore.SERVER_TIMESTAMP,
            "quantity": 1,
        })
        logger.info("Added %r to list for user %s", item_name, user_id[:8])
        return item_id

    def remove_item(self, user_id: str, item_name: str) -> bool:
        """Remove the first item matching name. Returns True if found."""
        docs = (
            self._list_ref(user_id)
            .where("name", "==", item_name.strip().lower())
            .limit(1)
            .stream()
        )
        for doc in docs:
            doc.reference.delete()
            logger.info("Removed %r from list for user %s", item_name, user_id[:8])
            return True
        return False

    def get_items(self, user_id: str) -> List[str]:
        """Return item names ordered by add time (oldest first)."""
        docs = self._list_ref(user_id).order_by("added_at").stream()
        return [doc.to_dict()["name"] for doc in docs]

    def clear_list(self, user_id: str) -> int:
        """Delete all items. Returns count deleted."""
        docs = list(self._list_ref(user_id).stream())
        for doc in docs:
            doc.reference.delete()
        logger.info("Cleared %d items for user %s", len(docs), user_id[:8])
        return len(docs)
