from functools import lru_cache

from google.cloud import firestore


@lru_cache(maxsize=1)
def get_client() -> firestore.Client:
    """Return a cached Firestore client (one per process)."""
    return firestore.Client()
