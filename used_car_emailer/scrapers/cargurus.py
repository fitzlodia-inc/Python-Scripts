"""CarGurus listing fetcher.

Calls the public inventory listing endpoint that powers the search results
page. The shape can change without notice; failures are logged and we return
[] so the daily email still ships.
"""

from __future__ import annotations

import logging
from typing import Any

from used_car_emailer.config import SearchConfig
from used_car_emailer.listing import Listing
from used_car_emailer.scrapers._common import make_session, safe_int

logger = logging.getLogger(__name__)

INVENTORY_URL = (
    "https://www.cargurus.com/Cars/inventorylisting/"
    "viewDetailsFilterViewInventoryListing.action"
)

_MAKE_CODES = {
    "Toyota": "m6",
    "Honda": "m4",
    "Lexus": "m43",
    "Mazda": "m44",
    "Acura": "m44",  # placeholder; CarGurus uses numeric internal codes
    "Subaru": "m76",
}

_BODY_STYLE_PARAMS = {
    "Sedan": "SEDAN",
    "SUV": "SUV_CROSSOVER",
}


def _build_params(config: SearchConfig) -> dict[str, Any]:
    params: dict[str, Any] = {
        "sourceContext": "carGurusHomePageModel",
        "newSearchFromOverviewPage": "true",
        "inventorySearchWidgetType": "AUTO",
        "entitySelectingHelper.selectedEntity": "",
        "zip": config.zip_code,
        "distance": config.radius_miles,
        "searchChanged": "true",
        "modelChanged": "false",
        "filtersModified": "true",
        "minPrice": config.price_min,
        "maxPrice": config.price_max,
        "minYear": config.year_min,
        "maxMileage": config.mileage_max,
        "transmission": "ANY",
        "showNegotiable": "true",
        "sortDir": "ASC",
        "sortType": "DEAL_SCORE",
        "page": 1,
    }
    body_codes = [_BODY_STYLE_PARAMS[b] for b in config.body_styles if b in _BODY_STYLE_PARAMS]
    if body_codes:
        params["bodyTypeGroup"] = ",".join(body_codes)
    return params


def _parse_listing(raw: dict[str, Any]) -> Listing | None:
    try:
        make = (raw.get("makeName") or "").strip()
        model = (raw.get("modelName") or "").strip()
        year = safe_int(raw.get("carYear"))
        price = safe_int(raw.get("price"))
        mileage = safe_int(raw.get("mileage"))
        listing_id = raw.get("id") or raw.get("listingId")
        if not (make and model and year and price and listing_id):
            return None
        location = " ".join(
            str(raw.get(k, "")) for k in ("sellerCity", "sellerRegion") if raw.get(k)
        ).strip()
        url = f"https://www.cargurus.com/Cars/inventorylisting/viewDetailsFilterViewInventoryListing.action#listing={listing_id}"
        deal_rating = raw.get("dealRating") or raw.get("priceDealRating")
        return Listing(
            source="CarGurus",
            title=f"{year} {make} {model}",
            year=year,
            make=make,
            model=model,
            price=price,
            mileage=mileage,
            location=location,
            url=url,
            deal_rating=str(deal_rating) if deal_rating else None,
        )
    except Exception as exc:  # noqa: BLE001
        logger.debug("CarGurus listing parse failed: %s", exc)
        return None


def fetch(config: SearchConfig) -> list[Listing]:
    import requests

    params = _build_params(config)
    logger.info("Fetching CarGurus inventory endpoint")
    listings: list[Listing] = []
    try:
        with make_session() as session:
            session.headers["Accept"] = "application/json, text/plain, */*"
            resp = session.get(INVENTORY_URL, params=params, timeout=config.request_timeout)
            resp.raise_for_status()
            payload = resp.json()
    except (requests.RequestException, ValueError) as exc:
        logger.warning("CarGurus request failed: %s", exc)
        return []

    raw_listings = payload if isinstance(payload, list) else payload.get("listings", [])
    allowed_makes = {m.lower() for m in config.makes}
    for raw in raw_listings[: config.max_results_per_source * 2]:
        parsed = _parse_listing(raw)
        if parsed and parsed.make.lower() in allowed_makes:
            listings.append(parsed)
        if len(listings) >= config.max_results_per_source:
            break

    logger.info("CarGurus: parsed %d listings", len(listings))
    return listings
