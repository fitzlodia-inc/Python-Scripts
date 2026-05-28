"""Search and delivery configuration for the daily used-car email."""

from __future__ import annotations

import os
from dataclasses import dataclass, field


RELIABLE_MAKES: tuple[str, ...] = (
    "Toyota",
    "Honda",
    "Lexus",
    "Mazda",
    "Acura",
    "Subaru",
)

BODY_STYLES: tuple[str, ...] = ("Sedan", "SUV")


@dataclass(frozen=True)
class SearchConfig:
    zip_code: str = "27601"
    radius_miles: int = 50
    price_min: int = 15_000
    price_max: int = 22_000
    year_min: int = 2018
    mileage_max: int = 80_000
    makes: tuple[str, ...] = RELIABLE_MAKES
    body_styles: tuple[str, ...] = BODY_STYLES
    max_results_per_source: int = 25
    request_timeout: int = 20


@dataclass(frozen=True)
class EmailConfig:
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = field(default_factory=lambda: os.environ.get("GMAIL_USER", ""))
    smtp_password: str = field(default_factory=lambda: os.environ.get("GMAIL_APP_PASSWORD", ""))
    recipient: str = field(
        default_factory=lambda: os.environ.get("RECIPIENT_EMAIL", "fitzpatrick.ry@gmail.com")
    )
    sender_name: str = "Used Car Bot"
