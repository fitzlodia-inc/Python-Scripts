# used_car_emailer

Daily 7 AM ET email of reliable used cars for sale near Raleigh, NC, scraped
from Cars.com, CarGurus, and AutoTrader.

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

| Secret               | Value                                                                                       |
| -------------------- | ------------------------------------------------------------------------------------------- |
| `GMAIL_USER`         | The Gmail address that sends the email                                                      |
| `GMAIL_APP_PASSWORD` | A [Gmail App Password](https://support.google.com/accounts/answer/185833) (not your normal password) |
| `RECIPIENT_EMAIL`    | *(optional)* defaults to `fitzpatrick.ry@gmail.com`                                         |

Gmail requires 2-Step Verification to be enabled before you can create an App
Password.

## Running locally

```bash
pip install -r used_car_emailer/requirements.txt

# Just print the email body, no SMTP needed:
python -m used_car_emailer --dry-run

# Send for real:
GMAIL_USER=you@gmail.com \
GMAIL_APP_PASSWORD='xxxx xxxx xxxx xxxx' \
RECIPIENT_EMAIL=you@gmail.com \
  python -m used_car_emailer
```

## Caveats

- Cars.com / CarGurus / AutoTrader all run bot-protection (Cloudflare,
  Akamai, etc.). Simple HTTP scraping works some of the time but **will
  occasionally be blocked**, especially from datacenter IPs like the GitHub
  Actions runner pool. Expect intermittent zero-result mornings.
- If a source consistently returns zero, options are:
  1. Swap in a paid aggregator API (e.g. MarketCheck) — most reliable.
  2. Use a headless browser (Playwright) with stealth plugins — heavier.
  3. Add a residential-proxy provider — extra cost, more reliable IPs.
- The scrapers rely on private JSON shapes (Next.js islands, internal
  endpoints). These can change without warning; if you start getting empty
  results, the parsers in `scrapers/` are the place to look.
- This is for personal, low-volume use. Respect each site's Terms of Service.

## Layout

```
used_car_emailer/
  __main__.py         # entrypoint
  config.py           # search + email config
  listing.py          # Listing dataclass
  email_render.py     # HTML/text rendering + dedupe
  mailer.py           # Gmail SMTP send
  scrapers/
    cars_com.py
    cargurus.py
    autotrader.py
    _common.py
```
