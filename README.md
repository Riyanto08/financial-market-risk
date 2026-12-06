# Financial Market Risk Intelligence

An end-to-end data project for monitoring and forecasting **crypto market risk** (BTC, ETH, SOL), enriched with US macroeconomic indicators and USD/IDR exchange rates.

> **Status:** 🚧 Work in progress — currently in **W2: Data Foundation** (ingestion done, validation & normalized model next).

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
| [CoinGecko](https://www.coingecko.com/en/api) (Demo plan) | Daily price, market cap, volume (USD) for BTC, ETH, SOL | API key (header) | ~365 days |
| [FRED](https://fred.stlouisfed.org/docs/api/fred/) | `DGS10`, `DFF`, `VIXCLS`, `CPIAUCSL`, `UNRATE` (initial-release values) | API key | 730 days |
| [Frankfurter](https://frankfurter.dev) | Daily USD/IDR reference rate | None | 730 days |

---

## Architecture

```
Public APIs ──► BRONZE ──► SILVER ──► GOLD ──► Dashboard
               raw JSON    clean &    risk metrics
               snapshots   aligned    & forecasts
```

- **Bronze** — immutable raw API snapshots, one file per source/asset per pull date.
- **Silver** — normalized daily tables (PostgreSQL): UTC dates, numeric types, deduplicated, release-time aware. *(planned)*
- **Gold** — returns, volatility, VaR/ES, correlations, model forecasts. *(planned)*

---

## Project Structure

```
financial-market-risk/
├── data/raw/              # Bronze snapshots (git-ignored)
│   ├── coingecko/<coin>/<YYYY-MM-DD>.json
│   ├── fred/<series_id>/<YYYY-MM-DD>.json
│   └── frankfurter/<BASE_QUOTE>/<YYYY-MM-DD>.json
├── src/ingestion/
│   ├── coingecko.py       # Crypto prices, market cap, volume
│   ├── fred.py            # US macro indicators (initial releases)
│   ├── frankfurter.py     # USD/IDR exchange rate
│   └── utils.py           # Shared helper: save raw snapshot
├── sql/                   # Database schema (planned)
├── notebooks/             # EDA (planned)
├── tests/                 # Data & metric tests (planned)
├── .env.example           # Required environment variables
└── requirements.txt
```

---

## Setup

Developed on **Ubuntu (WSL 2)** with **Python 3.14**.

```bash
# 1. Clone the repository
git clone git@github.com:Riyanto08/financial-market-risk.git
cd financial-market-risk

# 2. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set up API keys
cp .env.example .env
# then edit .env and fill in your own keys
```

## Usage

Run from the project root:

```bash
python src/ingestion/coingecko.py
python src/ingestion/fred.py
python src/ingestion/frankfurter.py
```

Each script saves a raw JSON snapshot to `data/raw/<source>/<name>/<today>.json`.

---

## Data Notes

Findings from feasibility checks that shape the data model:

- **Incomplete current day** — CoinGecko returns an extra point for the current (unfinished) day, and Frankfurter may publish today's rate before the day ends. These must be dropped/deduplicated before computing daily returns.
- **Release lag** — Macro data is published with delay (e.g. CPI for a given month is released ~40 days later). FRED is queried with `output_type=4` (initial release), so each observation carries `realtime_start` = its first publication date. Features only use a value **from that date onward** to avoid look-ahead bias.
- **Different calendars** — Crypto and FX: 7 days/week · `DGS10`, `VIXCLS`: US business days · `DFF`: daily · `CPIAUCSL`, `UNRATE`: monthly. All are aligned to the daily crypto calendar in Silver.
- **Data types** — FRED values arrive as strings, with `"."` for missing values.
- **Weekend FX rates** — Frankfurter blends rates across many central banks and official sources; weekend values come from fewer providers.
- **Limited history** — CoinGecko Demo only serves ~365 days, so daily snapshots are kept to build a longer history over time.

---

## Roadmap

- [x] **W1 — Access & Feasibility:** environment, API keys, endpoint checks
- [ ] **W2 — Data Foundation:** ✅ ingestion · ⏳ scheduling · ⏳ validation · ⏳ normalized model (PostgreSQL)
- [ ] **W3 — Risk Analytics:** EDA, portfolio returns, risk metrics & features
- [ ] **W4 — Model Evaluation:** baselines, walk-forward backtesting, champion selection
- [ ] **W5 — Delivery & Ops:** Streamlit dashboard, pipeline health, Docker

---

## Attribution & Disclaimer

- Crypto data provided by [CoinGecko](https://www.coingecko.com).
- Macroeconomic data: Federal Reserve Bank of St. Louis, [FRED](https://fred.stlouisfed.org). This product uses the FRED® API but is not endorsed or certified by the Federal