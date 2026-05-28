"""Shared Listing dataclass used by all scrapers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class Listing:
    source: str
    title: str
    year: int
    make: str
    model: str
    price: int
    mileage: int
    location: str
    url: str
    deal_rating: Optional[str] = None

    def dedupe_key(self) -> str:
        return self.url.split("?", 1)[0].rstrip("/").lower()
