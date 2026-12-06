# Financial Market Risk Intelligence

An end-to-end data project for monitoring and forecasting **crypto market risk** (BTC, ETH, SOL), enriched with US macroeconomic indicators and USD/IDR exchange rates.

> **Status:** 🚧 Work in progress — **W2: Data Foundation completed** (ingestion, scheduling, Silver layer in PostgreSQL). Next: **W3 Risk Analytics**.

---

## Business Questions

| # | Question | Analytical Method |
|---|----------|-------------------|
| 1 | How risky is each asset? | Rolling volatility, drawdown |
| 2 | How much could a portfolio lose? | Historical VaR, Expected Shortfall |
| 3 | When does volatility increase? | Regime signals, volatility trends |
| 4 | Does diversification reduce risk? | Rolling correlation, portfolio volatility |
| 5 | Can we estimate tomorrow's risk? | EWMA, GARCH, quantile models |

**Out of scope:** automated trading, buy/sell recommendations, intraday high-frequency data.

---

## Data Sources

| Source | Data | Auth | Window |
|--------|------|------|--------|
| [CoinGecko](https://www.coingecko.com/en/api) (Demo plan) | Daily price, market cap, volume (USD) for BTC, ETH, SOL | API key (header) | ~365 days per pull |
| [FRED](https://fred.stlouisfed.org/docs/api/fred/) | `DGS10`, `DFF`, `VIXCLS`, `CPIAUCSL`, `UNRATE` (initial-release values) | API key | 730 days |
| [Frankfurter](https://frankfurter.dev) | Daily USD/IDR reference rate | None | 730 days |

---

## Architecture

```
Public APIs ──► BRONZE ──────► SILVER ──────► GOLD ──► Dashboard
               raw JSON        PostgreSQL     risk metrics
               snapshots       clean tables   & forecasts
```

- **Bronze** — immutable raw API snapshots, one file per source/asset per pull date (`data/raw/`).
- **Silver** — PostgreSQL schema `silver`: typed, deduplicated daily tables built from all snapshots (newest snapshot wins on overlap).
  - `silver.crypto_daily` — PK `(asset_id, date)`
  - `silver.macro_observations` — long format, PK `(series_id, obs_date)`, includes `release_date`
  - `silver.fx_daily` — PK `(base, quote, date)`
- **Gold** — returns, volatility, VaR/ES, correlations, model forecasts. *(planned)*

A daily cron job runs ingestion → Silver load and writes a log to `logs/`.

---

## Project Structure

```
financial-market-risk/
├── data/raw/                  # Bronze snapshots (git-ignored)
├── logs/                      # Daily pipeline logs (git-ignored)
├── scripts/
│   └── run_ingestion.sh       # Pipeline: 3 ingestion scripts + Silver load
├── sql/
│   ├── 001_create_silver_tables.sql
│   └── verify_silver.sql      # Coverage / gap / NULL checks
├── src/
│   ├── ingestion/
│   │   ├── coingecko.py
│   │   ├── fred.py
│   │   ├── frankfurter.py
│   │   └── utils.py
│   └── silver/
│       └── load_silver.py     # Bronze JSON → validated upsert into Silver
├── notebooks/                 # EDA (planned)
├── tests/                     # Data & metric tests (planned)
├── .env.example
└── requirements.txt
```

---

## Setup

Developed on **Ubuntu (WSL 2)** with **Python 3.14** and **PostgreSQL 18**.

```bash
# 1. Clone the repository
git clone git@github.com:Riyanto08/financial-market-risk.git
cd financial-market-risk

# 2. Python environment
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 3. API keys
cp .env.example .env        # then fill in your own keys

# 4. PostgreSQL (local, peer authentication — no password needed)
sudo apt install -y postgresql
sudo -u postgres createuser --createdb "$USER"
createdb market_risk
psql market_risk -f sql/001_create_silver_tables.sql
```

The loader connects with `dbname=market_risk` by default; override with the `DATABASE_DSN` environment variable.

## Usage

```bash
# Run the full pipeline (ingestion + Silver load); output goes to logs/
./scripts/run_ingestion.sh

# Check data health
psql market_risk -f sql/verify_silver.sql
```

Daily schedule (crontab):

```
0 21 * * * /home/<user>/projects/financial-market-risk/scripts/run_ingestion.sh
```

> On WSL, cron only runs while the WSL VM is active.

---

## Data Notes

Findings from feasibility checks and validation that shape the data model:

- **Incomplete current day** — CoinGecko returns an extra "live" point; only exact 00:00 UTC points are loaded. Frankfurter may publish today's rate before the day ends; rates dated on/after the pull date are skipped and filled by later snapshots.
- **Release lag** — Macro data is published with delay (CPI ~40 days). FRED is queried with `output_type=4` (initial release), so each observation carries `release_date` = first publication date. Features must only use a value **from that date onward** to avoid look-ahead bias.
- **VIXCLS holiday quirk** — On some US holidays, FRED reports a VIX value whose vintage date is *earlier* than the observation date (13 cases in the current window). Values are real (not forward-filled), so they are kept and `release_date` is clipped to `obs_date`. The loader logs a `[WARN]` when this happens.
- **Oct 2025 gap** — `CPIAUCSL` and `UNRATE` have no value for October 2025 (never published, consistent with the US government shutdown); stored as `NULL`.
- **Different calendars** — Crypto and FX: 7 days/week · `DGS10`, `VIXCLS`: US business days · `DFF`: daily · `CPIAUCSL`, `UNRATE`: monthly.
- **Weekend FX rates** — Frankfurter blends rates across many central banks and official sources; weekend values come from fewer providers.
- **History** — Each CoinGecko Demo pull covers ~365 days; overlapping daily snapshots are merged in Silver to build a longer continuous history.

---

## Roadmap

- [x] **W1 — Access & Feasibility:** environment, API keys, endpoint checks
- [x] **W2 — Data Foundation:** ingestion, daily scheduling, validation, Silver tables in PostgreSQL
- [ ] **W3 — Risk Analytics:** EDA, portfolio returns, risk metrics & features
- [ ] **W4 — Model Evaluation:** baselines, walk-forward backtesting, champion selection
- [ ] **W5 — Delivery & Ops:** Streamlit dashboard, pipeline health, Docker

---

## Attribution & Disclaimer

- Crypto data provided by [CoinGecko](https://www.coingecko.com).
- Macroeconomic data: Federal Reserve Bank of St. Louis, [FRED](https://fred.stlouisfed.org). This product uses the FRED® API but is not endorsed or certified by the Federal Reserve Bank of St. Louis.
- Exchange rates: [Frankfurter](https://frankfurter.dev).

This project is for learning and portfolio purposes only and **does not constitute investment advice**.