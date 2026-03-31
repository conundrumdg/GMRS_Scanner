#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${PROJECT_ROOT}"

source .venv/bin/activate
python3 src/generate_report.py \
  --channels config/gmrs_462_channels.csv \
  --input data/scan_observations.csv \
  --output-csv reports/gmrs_utilization_report.csv \
  --output-txt reports/gmrs_utilization_report.txt
