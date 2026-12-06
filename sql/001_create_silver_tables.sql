-- Silver layer: cleaned, deduplicated daily data built from Bronze snapshots.
CREATE SCHEMA IF NOT EXISTS silver;

CREATE TABLE IF NOT EXISTS silver.crypto_daily (
    asset_id        TEXT        NOT NULL,
    date            DATE        NOT NULL,
    price_usd       NUMERIC     NOT NULL CHECK (price_usd > 0),
    market_cap_usd  NUMERIC     CHECK (market_cap_usd >= 0),
    volume_usd      NUMERIC     CHECK (volume_usd >= 0),
    source_file     TEXT        NOT NULL,
    loaded_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (asset_id, date)
);

CREATE TABLE IF NOT EXISTS silver.macro_observations (
    series_id     TEXT        NOT NULL,
    obs_date      DATE        NOT NULL,
    value         NUMERIC,
    release_date  DATE        NOT NULL,
    source_file   TEXT        NOT NULL,
    loaded_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (series_id, obs_date),
    CHECK (release_date >= obs_date)
);

CREATE TABLE IF NOT EXISTS silver.fx_daily (
    base         TEXT        NOT NULL,
    quote        TEXT        NOT NULL,
    date         DATE        NOT NULL,
    rate         NUMERIC     NOT NULL CHECK (rate > 0),
    source_file  TEXT        NOT NULL,
    loaded_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (base, quote, date)
);