"""AutoTrader listing fetcher.

Parses the Next.js JSON island on the search results page. AutoTrader uses
strong bot protection, so failures are common; we log and return []
gracefully.
"""

from __future__ import annotations

import logging
from typing import Any
from urllib.parse import urlencode

from used_car_emailer.config import SearchConfig
from used_car_emailer.listing import Listing
from used_car_emailer.scrapers._common import extract_next_data, make_session, safe_int

logger = logging.getLogger(__name__)

BASE_URL = "https://www.autotrader.com/cars-for-sale/all-cars"

_MAKE_CODES = {
    "Toyota": "TOYOTA",
    "Honda": "HONDA",
    "Lexus": "LEXUS",
    "Mazda": "MAZDA",
    "Acura": "ACURA",
    "Subaru": "SUBARU",
}

_BODY_CODES = {
    "Sedan": "SEDAN",
    "SUV": "SUVCROSS",
}


def _build_url(config: SearchConfig) -> str:
    params: list[tuple[str, str]] = [
        ("zip", config.zip_code),
        ("searchRadius", str(config.radius_miles)),
        ("minPrice", str(config.price_min)),
        ("maxPrice", str(config.price_max)),
        ("startYear", str(config.year_min)),
        ("maxMileage", str(config.mileage_max)),
        ("numRecords", str(config.max_results_per_source)),
        ("sortBy", "relevance"),
        ("makeCodeList", ",".join(_MAKE_CODES[m] for m in config.makes if m in _MAKE_CODES)),
    ]
    body_codes = [_BODY_CODES[b] for b in config.body_styles if b in _BODY_CODES]
    if body_codes:
        params.append(("vehicleStyleCodes", ",".join(body_codes)))
    return f"{BASE_URL}?{urlencode(params, doseq=True)}"


def _iter_inventory(node: Any) -> list[dict[str, Any]]:
    if isinstance(node, dict):
        if "inventory" in node and isinstance(node["inventory"], list):
            return node["inventory"]
        for value in node.values():
            found = _iter_inventory(value)
            if found:
                return found
    elif isinstance(node, list):
        for item in node:
            found = _iter_inventory(item)
            if found:
                return found
    return []


def _parse_vehicle(raw: dict[str, Any]) -> Listing | None:
    try:
        year = safe_int(raw.get("year"))
        make = (raw.get("make") or "").strip()
        model = (raw.get("model") or "").strip()
        price_node = raw.get("pricingDetail") or {}
        price = safe_int(price_node.get("salePrice") or raw.get("price"))
        mileage = safe_int(raw.get("mileage", {}).get("value") if isinstance(raw.get("mileage"), dict) else raw.get("mileage"))
        owner = raw.get("owner") or {}
        location = ", ".join(
            str(owner.get(k, "")) for k in ("city", "state") if owner.get(k)
        )
        href = raw.get("vdpUrl") or raw.get("href") or ""
        if not (year and make and model and price and href):
            return None
        url = href if href.startswith("http") else f"https://www.autotrader.com{href}"
        return Listing(
            source="AutoTrader",
            title=f"{year} {make} {model}",
            year=year,
            make=make,
            model=model,
            price=price,
            mileage=mileage,
            location=location,
            url=url,
        )
    except Exception as exc:  # noqa: BLE001
        logger.debug("AutoTrader vehicle parse failed: %s", exc)
        return None


def fetch(config: SearchConfig) -> list[Listing]:
    import requests

    url = _build_url(config)
    logger.info("Fetching AutoTrader: %s", url)
    try:
        with make_session() as session:
            resp = session.get(url, timeout=config.request_timeout)
            resp.raise_for_status()
    except requests.RequestException as exc:
        logger.warning("AutoTrader request failed: %s", exc)
        return []

    data = extract_next_data(resp.text)
    if not data:
        logger.warning("AutoTrader: no __NEXT_DATA__ found (likely bot-blocked)")
        return []

    listings: list[Listing] = []
    for raw in _iter_inventory(data):
        parsed = _parse_vehicle(raw)
        if parsed:
            listings.append(parsed)
        if len(listings) >= config.max_results_per_source:
            break
    logger.info("AutoTrader: parsed %d listings", len(listings))
    return listings
