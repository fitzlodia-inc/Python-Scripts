# used_car_emailer

Daily 7 AM ET email of reliable used cars for sale near Raleigh, NC, sourced
from the [MarketCheck Cars API](https://www.marketcheck.com/apis) (free tier,
~1,000 calls/month — well within budget for one daily query).

The Cars.com / CarGurus / AutoTrader HTTP scrapers are still in the tree
(`scrapers/cars_com.py`, etc.) but disabled — re-enable them by adding them
back to the `SCRAPERS` tuple in `scrapers/__init__.py`.

## What it does

- Searches each source with these filters (see `config.py`):
  - **ZIP**: 27601, **radius**: 50 mi
  - **Price**: $15,000–$22,000
  - **Year**: 2018+
  - **Mileage**: ≤ 80,000
  - **Makes**: Toyota, Honda, Lexus, Mazda, Acura, Subaru
  - **Body styles**: Sedan, SUV/Crossover (no trucks)
- Deduplicates by URL, sorts cheapest-first, and emails an HTML + plain-text
  summary to the configured recipient.
- If any source is blocked or returns nothing, the email still ships — the
  status of each source is printed at the bottom.

## Scheduling

The `.github/workflows/used-car-emailer.yml` workflow runs daily at **11:00
UTC** (= 7:00 AM EDT / 6:00 AM EST). It can also be triggered manually from
the Actions tab with an optional `dry_run` flag.

## Required GitHub secrets

Set these under **Settings → Secrets and variables → Actions**:

| Secret                | Value                                                                                       |
| --------------------- | ------------------------------------------------------------------------------------------- |
| `MARKETCHECK_API_KEY` | Your MarketCheck API key (sign up at https://www.marketcheck.com/apis)                      |
| `GMAIL_USER`          | The Gmail address that sends the email                                                      |
| `GMAIL_APP_PASSWORD`  | A [Gmail App Password](https://support.google.com/accounts/answer/185833) (not your normal password) |
| `RECIPIENT_EMAIL`     | *(optional)* defaults to `fitzpatrick.ry@gmail.com`                                         |

Gmail requires 2-Step Verification to be enabled before you can create an App
Password.

## Running locally

```bash
pip install -r used_car_emailer/requirements.txt

# Just print the email body, no SMTP needed:
python -m used_car_emailer --dry-run

# Send for real:
MARKETCHECK_API_KEY=your_marketcheck_key \
GMAIL_USER=you@gmail.com \
GMAIL_APP_PASSWORD='xxxx xxxx xxxx xxxx' \
RECIPIENT_EMAIL=you@gmail.com \
  python -m used_car_emailer
```

## Caveats

- The MarketCheck free tier ("Start") allows ~1,000 calls/month. One daily
  run uses ~30/month, so there's plenty of headroom for re-runs and manual
  triggers.
- The disabled HTTP scrapers (Cars.com / CarGurus / AutoTrader) hit
  bot-protection (Cloudflare, Akamai) from datacenter IPs and frequently
  return 0 results. They're kept in the tree as a fallback but not run by
  default.
- This is for personal, low-volume use. Respect each provider's terms.

## Layout

```
used_car_emailer/
  __main__.py         # entrypoint
  config.py           # search + email config
  listing.py          # Listing dataclass
  email_render.py     # HTML/text rendering + dedupe
  mailer.py           # Gmail SMTP send
  scrapers/
    marketcheck.py    # active source
    cars_com.py       # disabled (kept as fallback)
    cargurus.py       # disabled (kept as fallback)
    autotrader.py     # disabled (kept as fallback)
    _common.py
```
