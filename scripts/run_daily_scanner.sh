#!/usr/bin/env bash
# Daily GMRS scanner launcher — called by cron at midnight.
# All output is appended to logs/daily_scanner.log by the cron entry.
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${PROJECT_ROOT}"

mkdir -p logs

source .venv/bin/activate

echo "=== $(date '+%Y-%m-%d %H:%M:%S') daily_scanner started ==="

python3 src/daily_scanner.py \
    --channels  config/gmrs_462_channels.csv \
    --reports-dir reports/html \
    --data-dir    reports/daily_data \
    --duration-hours      24 \
    --sample-rate    1024000 \
    --samples-per-read 262144 \
    --threshold-margin-db  8.0

echo "=== $(date '+%Y-%m-%d %H:%M:%S') daily_scanner complete ==="
