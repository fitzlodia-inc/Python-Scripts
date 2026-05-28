"""Cars.com listing fetcher.

Parses the embedded Next.js JSON island on the search results page. The site
gates aggressive automation behind Cloudflare; if a fetch fails we return an
empty list and log a warning so the daily email still goes out.
"""

from __future__ import annotations

import logging
from typing import Any
from urllib.parse import urlencode

from used_car_emailer.config import SearchConfig
from used_car_emailer.listing import Listing
from used_car_emailer.scrapers._common import extract_next_data, make_session, safe_int

logger = logging.getLogger(__name__)

BASE_URL = "https://www.cars.com/shopping/results/"

_BODY_STYLE_TO_PARAM = {
    "Sedan": "sedan",
    "SUV": "suv",
}


def _build_url(config: SearchConfig) -> str:
    params: list[tuple[str, str]] = [
        ("stock_type", "used"),
        ("list_price_min", str(config.price_min)),
        ("list_price_max", str(config.price_max)),
        ("maximum_distance", str(config.radius_miles)),
        ("zip", config.zip_code),
        ("year_min", str(config.year_min)),
        ("mileage_max", str(config.mileage_max)),
        ("page_size", str(config.max_results_per_source)),
        ("sort", "best_match_desc"),
    ]
    for make in config.makes:
        params.append(("makes[]", make.lower()))
    for body in config.body_styles:
        param = _BODY_STYLE_TO_PARAM.get(body)
        if param:
            params.append(("body_style_slugs[]", param))
    return f"{BASE_URL}?{urlencode(params, doseq=True)}"


def _vehicles_from_next_data(data: dict[str, Any]) -> list[dict[str, Any]]:
    try:
        page_props = data["props"]["pageProps"]
    except KeyError:
        return []
    for key in ("listings", "vehicles", "searchResults", "results"):
        node = page_props.get(key)
        if isinstance(node, list) and node and isinstance(node[0], dict):
            return node
        if isinstance(node, dict):
            inner = node.get("listings") or node.get("vehicles") or node.get("results")
            if isinstance(inner, list):
                return inner
    return []


def _parse_vehicle(raw: dict[str, Any]) -> Listing | None:
    try:
        year = safe_int(raw.get("year") or raw.get("modelYear"))
        make = (raw.get("make") or raw.get("makeName") or "").strip()
        model = (raw.get("model") or raw.get("modelName") or "").strip()
        price = safe_int(raw.get("listPrice") or raw.get("price"))
        mileage = safe_int(raw.get("mileage") or raw.get("odometer"))
        location_parts = [
            raw.get("dealer", {}).get("city") if isinstance(raw.get("dealer"), dict) else None,
            raw.get("dealer", {}).get("state") if isinstance(raw.get("dealer"), dict) else None,
        ]
        location = ", ".join(p for p in location_parts if p) or raw.get("location", "")
        canonical = raw.get("canonicalUrl") or raw.get("vdpUrl") or raw.get("url") or ""
        if not canonical:
            return None
        url = canonical if canonical.startswith("http") else f"https://www.cars.com{canonical}"
        if not (year and make and model and price):
            return None
        title = f"{year} {make} {model}".strip()
        return Listing(
            source="Cars.com",
            title=title,
            year=year,
            make=make,
            model=model,
            price=price,
            mileage=mileage,
            location=location,
            url=url,
        )
    except Exception as exc:  # noqa: BLE001
        logger.debug("Cars.com vehicle parse failed: %s", exc)
        return None


def fetch(config: SearchConfig) -> list[Listing]:
    import requests

    url = _build_url(config)
    logger.info("Fetching Cars.com: %s", url)
    try:
        with make_session() as session:
            resp = session.get(url, timeout=config.request_timeout)
            resp.raise_for_status()
    except requests.RequestException as exc:
        logger.warning("Cars.com request failed: %s", exc)
        return []

    data = extract_next_data(resp.text)
    if not data:
        logger.warning("Cars.com: no __NEXT_DATA__ found (likely bot-blocked)")
        return []

    listings: list[Listing] = []
    for raw in _vehicles_from_next_data(data):
        parsed = _parse_vehicle(raw)
        if parsed:
            listings.append(parsed)
    logger.info("Cars.com: parsed %d listings", len(listings))
    return listings
