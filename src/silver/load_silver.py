import json
import os
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

import psycopg

RAW_DIR = Path("data/raw")
DB_DSN = os.getenv("DATABASE_DSN", "dbname=market_risk")


def list_snapshots(folder):
    """Return (snapshot_date, path) pairs, oldest first."""
    files = sorted(Path(folder).glob("*.json"))
    return [(date.fromisoformat(f.stem), f) for f in files]


def read_json(path):
    """Read a raw snapshot, keeping decimal numbers exact (no float rounding)."""
    return json.loads(path.read_text(), parse_float=Decimal)


def upsert(conn, table, columns, key_columns, rows):
    """Insert rows; if the primary key already exists, overwrite with the newer values."""
    if not rows:
        return 0
    update_cols = [c for c in columns if c not in key_columns]
    sql = (
        f"INSERT INTO {table} ({', '.join(columns)}) "
        f"VALUES ({', '.join(['%s'] * len(columns))}) "
        f"ON CONFLICT ({', '.join(key_columns)}) DO UPDATE SET "
        + ", ".join(f"{c} = EXCLUDED.{c}" for c in update_cols)
        + ", loaded_at = now()"
    )
    with conn.cursor() as cur:
        cur.executemany(sql, rows)
    return len(rows)



def load_crypto(conn):
    total = 0
    for asset_dir in sorted((RAW_DIR / "coingecko").iterdir()):
        asset_id = asset_dir.name
        for _, path in list_snapshots(asset_dir):
            data = read_json(path)
            rows = []
            for (ts, price), (ts_mc, mcap), (ts_vol, vol) in zip(
                data["prices"], data["market_caps"], data["total_volumes"]
            ):
                if not (ts == ts_mc == ts_vol):
                    raise ValueError(f"Misaligned timestamps in {path} at {ts}")
                if ts % 86_400_000 != 0:
                    continue  # not a daily 00:00 UTC point (e.g. the live current price)
                day = datetime.fromtimestamp(ts / 1000, timezone.utc).date()
                rows.append((asset_id, day, price, mcap, vol, str(path)))
            total += upsert(
                conn,
                "silver.crypto_daily",
                ["asset_id", "date", "price_usd", "market_cap_usd", "volume_usd", "source_file"],
                ["asset_id", "date"],
                rows,
            )
    return total



def load_macro(conn):
    total = 0
    for series_dir in sorted((RAW_DIR / "fred").iterdir()):
        series_id = series_dir.name
        for _, path in list_snapshots(series_dir):
            data = read_json(path)
            rows = []
            clipped = 0
            for obs in data["observations"]:
                value = None if obs["value"] == "." else Decimal(obs["value"])
                obs_date = date.fromisoformat(obs["date"])
                release_date = date.fromisoformat(obs["realtime_start"])
                if release_date < obs_date:
                    # Known FRED quirk (seen in VIXCLS on US holidays): the vintage date
                    # is earlier than the observation itself. Treat the value as known
                    # no earlier than its own date to avoid look-ahead bias.
                    release_date = obs_date
                    clipped += 1
                rows.append((series_id, obs_date, value, release_date, str(path)))
            if clipped:
                print(f"[WARN] {series_id} {path.name}: {clipped} release_date clipped to obs_date")
            total += upsert(
                conn,
                "silver.macro_observations",
                ["series_id", "obs_date", "value", "release_date", "source_file"],
                ["series_id", "obs_date"],
                rows,
            )
    return total



def load_fx(conn):
    total = 0
    for pair_dir in sorted((RAW_DIR / "frankfurter").iterdir()):
        for snapshot_date, path in list_snapshots(pair_dir):
            data = read_json(path)
            rows = []
            for item in data:
                day = date.fromisoformat(item["date"])
                if day >= snapshot_date:
                    continue  # today's rate may still change; a later snapshot will overwrite it
                rows.append((item["base"], item["quote"], day, Decimal(item["rate"]), str(path)))
            total += upsert(
                conn,
                "silver.fx_daily",
                ["base", "quote", "date", "rate", "source_file"],
                ["base", "quote", "date"],
                rows,
            )
    return total


def main():
    with psycopg.connect(DB_DSN) as conn:
        print(f"[OK] crypto_daily: {load_crypto(conn)} rows upserted")
        print(f"[OK] macro_observations: {load_macro(conn)} rows upserted")
        print(f"[OK] fx_daily: {load_fx(conn)} rows upserted")


if __name__ == "__main__":
    main()