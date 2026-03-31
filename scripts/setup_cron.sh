#!/usr/bin/env bash
# Installs the midnight cron job for the daily GMRS scanner.
# Run once after install_raspberry_pi2.sh.
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

CRON_CMD="${PROJECT_ROOT}/scripts/run_daily_scanner.sh"
LOG_FILE="${PROJECT_ROOT}/logs/daily_scanner.log"
CRON_ENTRY="0 0 * * * ${CRON_CMD} >> ${LOG_FILE} 2>&1"

# Replace any existing GMRS scanner cron entry, then append the new one.
( crontab -l 2>/dev/null | grep -vF "run_daily_scanner.sh" ; echo "${CRON_ENTRY}" ) \
    | crontab -

echo "Cron job installed (runs at midnight):"
crontab -l | grep "run_daily_scanner"
echo ""
echo "To remove, run:  crontab -e  and delete the line."
