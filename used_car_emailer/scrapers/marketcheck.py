"""MarketCheck API listing fetcher.

Uses the public Marketcheck Cars API (https://www.marketcheck.com/apis). The
free "Start" tier allows ~1,000 calls/month which is plenty for a once-a-day
search. Requires the ``MARKETCHECK_API_KEY`` environment variable.
"""

from __future__ import annotations

import logging
import os
from typing import Any

from used_car_emailer.config import SearchConfig
from used_car_emailer.listing import Listing
from used_car_emailer.scrapers._common import make_session, safe_int

logger = logging.getLogger(__name__)

API_URL = "https://mc-api.marketcheck.com/v2/search/car/active"

_BODY_TYPE_MAP = {
    "Sedan": "Sedan",
    "SUV": "SUV",
}


def _build_params(config: SearchConfig, api_key: str) -> dict[str, Any]:
    return {
        "api_key": api_key,
        "car_type": "used",
        "zip": config.zip_code,
        "radius": config.radius_miles,
        "year_range": f"{config.year_min}-",
        "price_range": f"{config.price_min}-{config.price_max}",
        "miles_range": f"0-{config.mileage_max}",
        "make": ",".join(config.makes),
        "body_type": ",".join(
            _BODY_TYPE_MAP[b] for b in config.body_styles if b in _BODY_TYPE_MAP
        ),
        "rows": config.max_results_per_source,
        "sort_by": "price",
        "sort_order": "asc",
    }


def _parse_listing(raw: dict[str, Any]) -> Listing | None:
    try:
        build = raw.get("build") or {}
        dealer = raw.get("dealer") or {}
        year = safe_int(build.get("year"))
        make = (build.get("make") or "").strip()
        model = (build.get("model") or "").strip()
        price = safe_int(raw.get("price"))
        mileage = safe_int(raw.get("miles"))
        url = raw.get("vdp_url") or raw.get("inventory_url") or ""
        if not (year and make and model and price and url):
            return None
        location = ", ".join(
            str(dealer.get(k, "")) for k in ("city", "state") if dealer.get(k)
        )
        return Listing(
            source="MarketCheck",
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
        logger.debug("MarketCheck listing parse failed: %s", exc)
        return None


def fetch(config: SearchConfig) -> list[Listing]:
    import requests

    api_key = os.environ.get("MARKETCHECK_API_KEY", "").strip()
    if not api_key:
        logger.warning("MarketCheck: MARKETCHECK_API_KEY not set")
        return []

    params = _build_params(config, api_key)
    logger.info("Fetching MarketCheck API")
    try:
        with make_session() as session:
            session.headers["Accept"] = "application/json"
            resp = session.get(API_URL, params=params, timeout=config.request_timeout)
            resp.raise_for_status()
            payload = resp.json()
    except (requests.RequestException, ValueError) as exc:
        logger.warning("MarketCheck request failed: %s", exc)
        return []

    raw_listings = payload.get("listings", []) if isinstance(payload, dict) else []
    listings = [parsed for parsed in (_parse_listing(r) for r in raw_listings) if parsed]
    logger.info("MarketCheck: parsed %d listings", len(listings))
    return listings
