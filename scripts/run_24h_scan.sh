#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${PROJECT_ROOT}"

source .venv/bin/activate
python3 src/capture_gmrs.py \
  --channels config/gmrs_462_channels.csv \
  --output data/scan_observations.csv \
  --duration-hours 24 \
  --sample-rate 1024000 \
  --samples-per-read 262144 \
  --threshold-margin-db 8.0
