
import json
import time
from datetime import date, timedelta
from pathlib import Path

import requests

BASE_URL = "https://api.frankfurter.dev/v2/rates"
BASE_CURRENCY = "USD"
QUOTES = ["IDR"]
LOOKBACK_DAYS = 730
RAW_DIR = Path("data/raw/frankfurter")



def fetch_rates(quote):
    start = date.today() - timedelta(days=LOOKBACK_DAYS)
    params = {
        "from": start.isoformat(),
        "base": BASE_CURRENCY,
        "quotes": quote,
    }

    response = requests.get(BASE_URL, params=params, timeout=30)
    if response.status_code != 200:
        raise SystemExit(f"ERROR Frankfurter {BASE_CURRENCY}/{quote}: HTTP {response.status_code} - {response.text[:200]}")
    return response.json()



def save_raw_snapshot(quote, data):
    out_dir = RAW_DIR / f"{BASE_CURRENCY}_{quote}"
    out_dir.mkdir(parents=True, exist_ok=True)

    out_path = out_dir / f"{date.today().isoformat()}.json"
    with open(out_path, "w") as f:
        json.dump(data, f)

    return out_path


def main():
    for i, quote in enumerate(QUOTES):
        if i > 0:
            time.sleep(1)

        data = fetch_rates(quote)
        path = save_raw_snapshot(quote, data)
        print(f"[OK] {BASE_CURRENCY}/{quote}: {len(data)} hari -> {path}")


if __name__ == "__main__":
    main()
