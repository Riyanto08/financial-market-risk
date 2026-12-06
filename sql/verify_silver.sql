-- Quick health checks for the Silver layer.

-- 1. Crypto coverage: missing_days > 0 means gaps in the daily series
SELECT asset_id,
       count(*)                               AS rows,
       min(date)                              AS first_date,
       max(date)                              AS last_date,
       (max(date) - min(date) + 1) - count(*) AS missing_days
FROM silver.crypto_daily
GROUP BY asset_id
ORDER BY asset_id;

-- 2. FX coverage
SELECT base, quote,
       count(*)                               AS rows,
       min(date)                              AS first_date,
       max(date)                              AS last_date,
       (max(date) - min(date) + 1) - count(*) AS missing_days
FROM silver.fx_daily
GROUP BY base, quote;

-- 3. Macro coverage and release lag
SELECT series_id,
       count(*)                      AS rows,
       count(value)                  AS non_null,
       min(obs_date)                 AS first_obs,
       max(obs_date)                 AS last_obs,
       max(release_date - obs_date)  AS max_lag_days
FROM silver.macro_observations
GROUP BY series_id
ORDER BY series_id;

-- 4. Monthly macro values that were never published
SELECT series_id, obs_date, release_date
FROM silver.macro_observations
WHERE value IS NULL
  AND series_id IN ('CPIAUCSL', 'UNRATE')
ORDER BY series_id, obs_date;