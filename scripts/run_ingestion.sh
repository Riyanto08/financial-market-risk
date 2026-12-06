#!/usr/bin/env bash
# Run all ingestion scripts, then load Silver, and append the output to a daily log file.
set -uo pipefail

PROJECT_DIR="$HOME/projects/financial-market-risk"
PYTHON="$PROJECT_DIR/.venv/bin/python"
LOG_DIR="$PROJECT_DIR/logs"
LOG_FILE="$LOG_DIR/ingestion_$(date +%F).log"

cd "$PROJECT_DIR" || exit 1
mkdir -p "$LOG_DIR"

status=0

run_source() {
    echo "--- $1 ---"
    if "$PYTHON" "src/ingestion/$1.py"; then
        echo "[DONE] $1"
    else
        echo "[FAILED] $1"
        status=1
    fi
}

{
    echo "=== Ingestion started: $(date '+%F %T') ==="
    run_source coingecko
    run_source fred
    run_source frankfurter

    echo "--- silver ---"
    if "$PYTHON" src/silver/load_silver.py; then
        echo "[DONE] silver"
    else
        echo "[FAILED] silver"
        status=1
    fi

    echo "=== Ingestion finished: $(date '+%F %T') (status=$status) ==="
} >> "$LOG_FILE" 2>&1

exit "$status"