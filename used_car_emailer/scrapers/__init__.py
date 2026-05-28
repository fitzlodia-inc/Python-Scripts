"""Per-source scrapers. Each module exposes ``fetch(config) -> list[Listing]``.

Only sources listed in ``SCRAPERS`` are run by the daily job. The HTTP
scrapers (cars_com, cargurus, autotrader) are intentionally kept in the tree
but disabled — they're easy to re-enable by adding them back to the tuple
below if you want to A/B them against MarketCheck or use them as a fallback.
"""

from used_car_emailer.scrapers import autotrader, cargurus, cars_com, marketcheck  # noqa: F401

SCRAPERS = (
    ("MarketCheck", marketcheck.fetch),
)

# Disabled sources (kept importable for easy re-enable):
#   ("Cars.com",   cars_com.fetch),
#   ("CarGurus",   cargurus.fetch),
#   ("AutoTrader", autotrader.fetch),
