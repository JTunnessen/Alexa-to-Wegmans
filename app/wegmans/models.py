from dataclasses import dataclass, field
from typing import Optional


@dataclass
class SearchResult:
    product_id: str
    name: str
    brand: str
    price: float
    unit: str
    thumbnail_url: str


@dataclass
class CartResult:
    item_query: str
    product_name: Optional[str]
    added: bool
    error: Optional[str] = None


@dataclass
class GroceryItem:
    item_id: str
    name: str
    quantity: int = 1


@dataclass
class CartJob:
    job_id: str
    user_id: str
    items: list = field(default_factory=list)
    status: str = "pending"
    filled_items: int = 0
    results: list = field(default_factory=list)
