import asyncio
import dataclasses
import logging
import threading
import uuid
from typing import List

from google.cloud import firestore

from app.services.notification_service import NotificationService
from app.wegmans.cart_automator import WegmansCartAutomator

logger = logging.getLogger(__name__)

WEGMANS_CART_URL = "https://www.wegmans.com/cart"


class CartService:
    """
    Orchestrates grocery cart filling entirely through browser automation:
      1. Persist a cart job to Firestore
      2. Background thread: run Playwright to search + add each item
      3. Notify user when done (Alexa + Telegram with review page link)
    """

    def __init__(
        self,
        db: firestore.Client,
        wegmans_username: str,
        wegmans_password: str,
        wegmans_store_id: str,
        notification_service: NotificationService,
        service_base_url: str,
    ):
        self.db = db
        self.wegmans_username = wegmans_username
        self.wegmans_password = wegmans_password
        self.wegmans_store_id = wegmans_store_id
        self.notification_service = notification_service
        self.service_base_url = service_base_url  # used to build review page URL

    # ─── Public API ───────────────────────────────────────────────────────────

    def enqueue_cart_job(
        self,
        user_id: str,
        items: List[str],
        api_access_token: str,
    ) -> str:
        """
        Persist a cart job and start a background thread to fill the cart.
        Returns the job_id immediately (non-blocking).
        """
        job_id = str(uuid.uuid4())

        self.db.collection("cart_jobs").document(job_id).set({
            "job_id": job_id,
            "user_id": user_id,
            "status": "pending",
            "items": items,
            "total_items": len(items),
            "filled_items": 0,
            "results": [],
            "review_url": self._review_url(job_id),
            "created_at": firestore.SERVER_TIMESTAMP,
            "completed_at": None,
        })

        thread = threading.Thread(
            target=asyncio.run,
            args=(self._run_cart_job(job_id, user_id, items, api_access_token),),
            daemon=False,
            name=f"cart-{job_id[:8]}",
        )
        thread.start()
        logger.info("Cart job %s enqueued (%d items) for user %s",
                    job_id[:8], len(items), user_id[:8])
        return job_id

    def get_job(self, job_id: str) -> dict:
        """Return the cart job document, or {} if not found."""
        doc = self.db.collection("cart_jobs").document(job_id).get()
        return doc.to_dict() if doc.exists else {}

    # ─── Background worker ────────────────────────────────────────────────────

    async def _run_cart_job(
        self,
        job_id: str,
        user_id: str,
        items: List[str],
        api_access_token: str,
    ) -> None:
        self._update_job(job_id, {"status": "running"})

        # Load cached Playwright session (avoids re-login)
        saved_state = self._load_session(user_id)

        automator = WegmansCartAutomator(
            username=self.wegmans_username,
            password=self.wegmans_password,
            store_id=self.wegmans_store_id,
            saved_storage_state=saved_state,
        )

        # Run browser automation — searches wegmans.com for each item
        cart_results = await automator.fill_cart(items)

        # Persist updated session cookies
        if automator.final_storage_state:
            self._save_session(user_id, automator.final_storage_state)

        # Summarise results
        filled = sum(1 for r in cart_results if r.added)
        total = len(cart_results)
        status = "success" if filled == total else (
            "partial" if filled > 0 else "failed"
        )
        review_url = self._review_url(job_id)

        self._update_job(job_id, {
            "status": status,
            "filled_items": filled,
            "results": [dataclasses.asdict(r) for r in cart_results],
            "completed_at": firestore.SERVER_TIMESTAMP,
        })
        logger.info("Cart job %s complete: %s (%d/%d)", job_id[:8], status, filled, total)

        # Notify via Alexa + Telegram (both include the review page link)
        self.notification_service.notify_cart_ready(
            user_id=user_id,
            filled_count=filled,
            total_count=total,
            review_url=review_url,
        )

    # ─── Firestore helpers ────────────────────────────────────────────────────

    def _update_job(self, job_id: str, data: dict) -> None:
        self.db.collection("cart_jobs").document(job_id).update(data)

    def _load_session(self, user_id: str):
        doc = self.db.collection("wegmans_sessions").document(user_id).get()
        if doc.exists:
            return doc.to_dict().get("playwright_storage_state")
        return None

    def _save_session(self, user_id: str, state_json: str) -> None:
        from datetime import datetime, timedelta, timezone
        expiry = datetime.now(timezone.utc) + timedelta(hours=12)
        self.db.collection("wegmans_sessions").document(user_id).set({
            "user_id": user_id,
            "playwright_storage_state": state_json,
            "saved_at": firestore.SERVER_TIMESTAMP,
            "expires_at": expiry.isoformat(),
        })

    def _review_url(self, job_id: str) -> str:
        base = self.service_base_url.rstrip("/")
        return f"{base}/cart-review/{job_id}"
