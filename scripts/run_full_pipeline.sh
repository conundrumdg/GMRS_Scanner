#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${PROJECT_ROOT}"

./scripts/run_24h_scan.sh
./scripts/run_report.sh

echo "Pipeline complete. Reports are in ./reports"
