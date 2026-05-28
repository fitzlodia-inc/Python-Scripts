"""Daily used-car email entrypoint.

Run with ``python -m used_car_emailer``. Reads SMTP credentials and recipient
from environment variables (see used_car_emailer.config.EmailConfig).
"""

from __future__ import annotations

import logging
import sys
from datetime import date

from used_car_emailer.config import EmailConfig, SearchConfig
from used_car_emailer.email_render import deduplicate, render_html, render_text
from used_car_emailer.mailer import EmailConfigError, send_email
from used_car_emailer.scrapers import SCRAPERS

logger = logging.getLogger("used_car_emailer")


def _passes_filters(listing, config: SearchConfig) -> bool:
    if listing.price < config.price_min or listing.price > config.price_max:
        return False
    if listing.year < config.year_min:
        return False
    if listing.mileage and listing.mileage > config.mileage_max:
        return False
    if listing.make.lower() not in {m.lower() for m in config.makes}:
        return False
    return True


def collect_listings(config: SearchConfig) -> tuple[list, dict[str, str]]:
    all_listings = []
    source_status: dict[str, str] = {}
    for source_name, fetcher in SCRAPERS:
        try:
            results = fetcher(config)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Scraper %s crashed", source_name)
            source_status[source_name] = f"error: {exc}"
            continue
        filtered = [r for r in results if _passes_filters(r, config)]
        source_status[source_name] = (
            f"{len(filtered)} listings"
            if filtered
            else "0 listings (blocked or empty result set)"
        )
        all_listings.extend(filtered)
    return deduplicate(all_listings), source_status


def _load_dotenv_if_present() -> None:
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv()


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    _load_dotenv_if_present()
    search_cfg = SearchConfig()
    email_cfg = EmailConfig()

    listings, source_status = collect_listings(search_cfg)
    listings.sort(key=lambda l: (l.price, -l.year))

    subject = f"Reliable used cars near Raleigh — {date.today().isoformat()} ({len(listings)} found)"
    text = render_text(listings, source_status)
    html = render_html(listings, source_status)

    dry_run = "--dry-run" in (argv or sys.argv[1:])
    if dry_run:
        print(text)
        return 0

    try:
        send_email(subject, text, html, email_cfg)
    except EmailConfigError as exc:
        logger.error("Cannot send email: %s", exc)
        return 2
    except Exception:  # noqa: BLE001
        logger.exception("Failed to send email")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
