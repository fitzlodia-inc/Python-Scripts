"""Render the daily listings into a plain-text + HTML email."""

from __future__ import annotations

import html
from datetime import date
from typing import Iterable

from used_car_emailer.listing import Listing


def _fmt_price(price: int) -> str:
    return f"${price:,}"


def _fmt_miles(miles: int) -> str:
    return f"{miles:,} mi" if miles else "mileage n/a"


def render_text(listings: list[Listing], source_status: dict[str, str]) -> str:
    lines: list[str] = []
    lines.append(f"Reliable used cars near Raleigh, NC — {date.today().isoformat()}")
    lines.append("=" * 60)
    lines.append("")
    if not listings:
        lines.append("No listings returned today. Source status:")
        for src, status in source_status.items():
            lines.append(f"  - {src}: {status}")
        return "\n".join(lines)

    for i, lst in enumerate(listings, start=1):
        lines.append(
            f"{i:>2}. {lst.title}  —  {_fmt_price(lst.price)}  —  {_fmt_miles(lst.mileage)}"
        )
        loc = f" ({lst.location})" if lst.location else ""
        rating = f" [Deal: {lst.deal_rating}]" if lst.deal_rating else ""
        lines.append(f"    {lst.source}{loc}{rating}")
        lines.append(f"    {lst.url}")
        lines.append("")
    lines.append("Source status:")
    for src, status in source_status.items():
        lines.append(f"  - {src}: {status}")
    return "\n".join(lines)


def render_html(listings: list[Listing], source_status: dict[str, str]) -> str:
    rows: list[str] = []
    for lst in listings:
        loc = html.escape(lst.location) if lst.location else ""
        rating = (
            f'<span style="color:#0a7c2f;font-weight:600">{html.escape(lst.deal_rating)}</span>'
            if lst.deal_rating
            else ""
        )
        rows.append(
            f"""
            <tr>
              <td style="padding:8px 10px;border-bottom:1px solid #eee;">
                <a href="{html.escape(lst.url)}" style="font-weight:600;color:#1155cc;text-decoration:none">
                  {html.escape(lst.title)}
                </a><br>
                <span style="color:#444">{_fmt_price(lst.price)} &middot; {_fmt_miles(lst.mileage)}</span>
                <span style="color:#888"> &middot; {html.escape(lst.source)}{f' &middot; {loc}' if loc else ''}</span>
                {f' &middot; {rating}' if rating else ''}
              </td>
            </tr>
            """
        )

    status_items = "".join(
        f"<li><strong>{html.escape(src)}</strong>: {html.escape(status)}</li>"
        for src, status in source_status.items()
    )

    body = "".join(rows) or (
        '<tr><td style="padding:12px;color:#a00">'
        "No listings returned today — see source status below."
        "</td></tr>"
    )

    return f"""\
<!doctype html>
<html><body style="font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;color:#222;max-width:680px;margin:0 auto">
  <h2 style="margin-bottom:4px">Reliable used cars near Raleigh, NC</h2>
  <div style="color:#666;margin-bottom:14px">{date.today().isoformat()} &middot; {len(listings)} listings</div>
  <table cellpadding="0" cellspacing="0" style="width:100%;border-collapse:collapse">
    {body}
  </table>
  <h4 style="margin-top:22px;margin-bottom:6px">Source status</h4>
  <ul style="margin-top:0;color:#555;font-size:13px">{status_items}</ul>
</body></html>
"""


def deduplicate(items: Iterable[Listing]) -> list[Listing]:
    seen: set[str] = set()
    unique: list[Listing] = []
    for item in items:
        key = item.dedupe_key()
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)
    return unique
