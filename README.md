# IPO GMP Tracker

Collects the grey market premium (GMP) of live Indian IPOs from several websites, matches the
different spellings of each IPO, combines them (median), and shows them in a React app.

> GMP is unofficial grey-market data. This tool shows it for information only; it is not
> investment advice.

## Data source

GMP and IPO details come from the **[IPO Guru API](https://www.ipoguru.in/ipo-gmp-details-developer-api)**
(official, key-based). Their terms require a visible "Data by IPO Guru" link wherever the data is
shown; the React page has it. Other GMP websites were checked (robots.txt + terms) and either forbid
scraping or require written permission, so they are not used.

| Plan | Requests | Scrape schedule |
|---|---|---|
| Free | 10/day, 1/min | every 2 h, 09:00–23:00 IST (current) |
| Basic, ₹99/mo | 250/day, 10/min | every 30 min (change the cron in `scrape.yml`) |

Each scrape is one call to `GET /api/v2/ipos`. Keys are issued by email (info@ipoguru.in).

## Architecture

```
React (Vite) on Cloudflare Pages ──▶ Django + DRF on Render ──▶ Neon Postgres
                                                                    ▲
GitHub Actions (every 2 h) ── python manage.py scrape_all ──────────┘
                                   │ X-API-KEY
                                   ▼
                          IPO Guru API (/api/v2/ipos)
```

- **Read path:** the API only reads Postgres (responses cached 60 s). Users never wait on a scrape.
- **Write path:** `scrape_all` runs every source adapter → normalizes and matches names →
  appends `GmpSnapshot` rows → refreshes IPO statuses → rebuilds `IpoGmpSummary`.

```
backend/
  config/                 settings (all from env vars), urls, pagination, Transformer base
  ipos/                   domain: models, API views, transformers, services (status, summary)
  ingestion/              adapters/ (one per website), services/ (normalize, match, scrape),
                          fixtures/ (demo HTML), management/commands/scrape_all.py
  utils/dynamic_filter.py whitelisted sorting
frontend/                 Vite + React + TypeScript + TanStack Query
.github/workflows/        scrape.yml (schedule), ci.yml (tests)
render.yaml               Render Blueprint for the API
docker-compose.yml        local Postgres
```

### Data model

| Table | What it holds |
|---|---|
| `ipos_ipo` | One row per IPO: board, status, price band, lot, dates |
| `ipos_source` | One row per website (adapter) |
| `ipos_ipoalias` | How each source spells each IPO, so matching is a lookup after the first time |
| `ipos_gmpsnapshot` | Append-only GMP readings (the history) |
| `ipos_ipogmpsummary` | Precomputed median/min/max/estimates per IPO, read by the list API |
| `ingestion_scraperun` | Every scrape attempt with status and errors |
| `ingestion_unmatchedname` | Names we couldn't match: the review queue in the admin |

## Local development

Needs Docker, Python 3.12 and Node 24.

```bash
docker compose up -d                       # Postgres on 127.0.0.1:5441

cd backend
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                       # DEBUG on, demo sources on
python manage.py migrate
python manage.py createsuperuser
python manage.py scrape_all                # loads the demo sources
python manage.py runserver 8020            # API + admin: http://127.0.0.1:8020/admin/
python manage.py test

cd ../frontend
npm install
npm run dev                                # http://localhost:5173 (proxies /api to :8020)
```

### API

| Endpoint | Returns |
|---|---|
| `GET /api/v1/ipos/?status=open,upcoming&board=sme&search=&order_by=est_gain_pct&sort_order=desc&l=50&o=0` | IPOs with their GMP summary |
| `GET /api/v1/ipos/?single=true&slug=<slug>` | One IPO plus the latest GMP from each source |
| `GET /api/v1/ipos/<slug>/gmp-history/?days=14` | GMP points per source |
| `GET /api/v1/sources/` | Sources and their last scrape result |
| `GET /api/v1/health/` | `{"status": "ok"}` |

Sortable: `open_date`, `close_date`, `listing_date`, `name`, `consensus_gmp`, `est_gain_pct`.

## Adding another source

Prefer an official API (like `ingestion/adapters/ipoguru_adapter.py`, which reads JSON). For a website:

1. **Check the site's Terms of Service and robots.txt.** Skip sites that forbid scraping or reuse,
   or get written permission first.
2. Save a copy of its page to `backend/ingestion/fixtures/<code>.html` (for tests).
3. Add `backend/ingestion/adapters/<code>_adapter.py` with a `SourceAdapter` subclass:
   `code`, `name`, `url`, `can_create_ipos`, and `parse(html) -> list[RawGmpRow]`.
4. Register it in `ADAPTERS` in `backend/ingestion/adapters/__init__.py`.
5. Write a parser test against the saved page, like `ingestion/tests/test_parsing.py`.
6. Run `python manage.py scrape_all --source <code>` and check the admin
   (Scrape runs, Unmatched names).

Be polite: one request per source per run, a modest schedule, an honest User-Agent, no
workarounds for blocks.

## Deployment (free)

Order matters: database → API → frontend → scraper.

1. **GitHub:** push this repo (private is fine).
2. **Neon:** create a project in region *Singapore*; copy the **pooled** connection string
   (host contains `-pooler`, ends with `?sslmode=require`). This is `DATABASE_URL`.
3. **Render:** New → Blueprint → this repo (uses `render.yaml`). When asked, set
   `DATABASE_URL` (Neon) and `CORS_ALLOWED_ORIGINS` (fill in after step 4; any placeholder first).
   Check `https://<your-api>.onrender.com/api/v1/health/`. Create an admin from Render's Shell
   (`python manage.py createsuperuser`), or locally with `DATABASE_URL` set to Neon.
4. **Cloudflare Pages:** connect the repo. Root directory `frontend`, build command
   `npm run build`, output `dist`, environment variable `VITE_API_URL=https://<your-api>.onrender.com`.
   Then set Render's `CORS_ALLOWED_ORIGINS` to the Pages URL (`https://<project>.pages.dev`).
5. **GitHub Actions:** repo Settings → Secrets and variables → Actions:
   secrets `DATABASE_URL` (Neon), `DJANGO_SECRET_KEY` (any long random string) and
   `IPOGURU_API_KEY`. To try the
   demo data in production, add the repository *variable* `ENABLE_DEMO_SOURCES=1`; remove it
   before real sources go live. Run the "Scrape GMP" workflow once by hand.

Every push to `main` redeploys the API (Render) and the frontend (Pages). The scraper picks up
new code on its next run.

### Environment variables

| Variable | Where | Notes |
|---|---|---|
| `DATABASE_URL` | Render, GitHub secret, local `.env` | Neon pooled URL in production |
| `DJANGO_SECRET_KEY` | Render (generated), GitHub secret | Required when `DJANGO_DEBUG` isn't `1` |
| `DJANGO_DEBUG` | Render `0`, local `1` | Off by default |
| `DJANGO_ALLOWED_HOSTS` | optional | Render's hostname is added automatically |
| `CORS_ALLOWED_ORIGINS` | Render | Your Pages URL |
| `IPOGURU_API_KEY` | local `.env`, GitHub secret | IPO Guru API key. Never in the frontend. Without it the source is skipped |
| `ENABLE_DEMO_SOURCES` | local `.env`, optional GitHub variable | Runs the two made-up demo sources |
| `API_CACHE_SECONDS` | optional | Default 60 |
| `VITE_API_URL` | Cloudflare Pages | Baked into the build; empty locally |

### Free-plan behaviour

- Render free services sleep after ~15 minutes idle; the first request then takes a while
  (the UI shows "Waking up the server…").
- Neon pauses an idle database; the first query after a pause is slower.
- IPO Guru's free plan allows 10 requests a day (reset at midnight IST); the schedule uses 8.
- GitHub may start scheduled runs a few minutes late. In a public repo, scheduled workflows are
  paused after 60 days without commits (re-enable from the Actions tab).
