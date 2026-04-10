import logging
from typing import List, Optional

import requests

from app.wegmans.models import SearchResult

logger = logging.getLogger(__name__)

WEGMANS_API_BASE = "https://api.wegmans.io/v2"


class WegmansApiClient:
    """
    Client for the Wegmans public REST API (dev.wegmans.io).
    Handles product search and product detail lookup.
    """

    def __init__(self, api_key: str, store_id: str):
        self.store_id = store_id
        self.session = requests.Session()
        self.session.headers.update({
            "Ocp-Apim-Subscription-Key": api_key,
            "Accept": "application/json",
        })

    def search_products(self, query: str, limit: int = 5) -> List[SearchResult]:
        """
        Search for products matching the query string.
        Returns up to `limit` results ordered by relevance.
        """
        try:
            resp = self.session.get(
                f"{WEGMANS_API_BASE}/products",
                params={
                    "store_id": self.store_id,
                    "search": query,
                    "take": limit,
                },
                timeout=10,
            )
            resp.raise_for_status()
            return [self._parse_result(p) for p in resp.json().get("data", [])]
        except requests.RequestException as exc:
            logger.error("Wegmans API search failed for %r: %s", query, exc)
            return []

    def get_product(self, product_id: str) -> Optional[SearchResult]:
        """Fetch a single product by ID."""
        try:
            resp = self.session.get(
                f"{WEGMANS_API_BASE}/products/{product_id}",
                params={"store_id": self.store_id},
                timeout=10,
            )
            resp.raise_for_status()
            return self._parse_result(resp.json())
        except requests.RequestException as exc:
            logger.error("Wegmans API get_product failed for %s: %s", product_id, exc)
            return None

    def _parse_result(self, data: dict) -> SearchResult:
        return SearchResult(
            product_id=str(data.get("id", "")),
            name=data.get("name", ""),
            brand=data.get("brand", ""),
            price=float(data.get("price", 0)),
            unit=data.get("unitOfMeasure", "each"),
            thumbnail_url=data.get("imageUrl", ""),
        )
