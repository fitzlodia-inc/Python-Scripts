"""Per-source scrapers. Each module exposes ``fetch(config) -> list[Listing]``."""

from used_car_emailer.scrapers import autotrader, cargurus, cars_com

SCRAPERS = (
    ("Cars.com", cars_com.fetch),
    ("CarGurus", cargurus.fetch),
    ("AutoTrader", autotrader.fetch),
)
