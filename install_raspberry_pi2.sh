#!/usr/bin/env bash
# install_raspberry_pi2.sh
#
# Phase 2 install: Apache 2 reverse proxy + Gunicorn WSGI + Flask web app
# + daily cron job for automatic GMRS scanning.
#
# Run AFTER install_raspberry_pi.sh (the Phase 1 install).
# Must be executed from the project root.
#
# Usage:
#   cd /home/pi/GMRS_Scanner
#   chmod +x install_raspberry_pi2.sh
#   sudo bash install_raspberry_pi2.sh
#
# NOTE: This script must be run with sudo so it can install system packages
# and write Apache / systemd config files.
set -euo pipefail

# ─── Resolve deploying user even when run via sudo ───────────────────────────
SERVICE_USER="${SUDO_USER:-$(logname 2>/dev/null || echo pi)}"
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV="${PROJECT_ROOT}/.venv"

echo "============================================================"
echo "  GMRS Scanner — Phase 2 install"
echo "  Project root : ${PROJECT_ROOT}"
echo "  Service user : ${SERVICE_USER}"
echo "============================================================"

# ─── 1. System packages ───────────────────────────────────────────────────────
echo ""
echo "[1/8] Installing Apache2 and build dependencies..."
apt-get update -qq
apt-get install -y apache2

# ─── 2. Enable required Apache modules ───────────────────────────────────────
echo ""
echo "[2/8] Enabling Apache proxy modules..."
a2enmod proxy proxy_http
# Disable the default site so our config is the only one active.
a2dissite 000-default.conf 2>/dev/null || true

# ─── 3. Python packages (Flask + Gunicorn) into existing venv ────────────────
echo ""
echo "[3/8] Installing Flask and Gunicorn into project virtualenv..."
sudo -u "${SERVICE_USER}" "${VENV}/bin/pip" install --upgrade pip
sudo -u "${SERVICE_USER}" "${VENV}/bin/pip" install flask gunicorn

# ─── 4. Create required directories ──────────────────────────────────────────
echo ""
echo "[4/8] Creating log and report directories..."
sudo -u "${SERVICE_USER}" mkdir -p \
    "${PROJECT_ROOT}/logs" \
    "${PROJECT_ROOT}/reports/html" \
    "${PROJECT_ROOT}/reports/daily_data"

# ─── 5. Apache virtual-host config ───────────────────────────────────────────
echo ""
echo "[5/8] Installing Apache virtual-host configuration..."
cp "${PROJECT_ROOT}/config/apache_gmrs.conf" /etc/apache2/sites-available/gmrs.conf
a2ensite gmrs.conf
systemctl enable apache2
systemctl restart apache2
echo "  Apache restarted. Listening on port 80."

# ─── 6. Gunicorn systemd service ─────────────────────────────────────────────
echo ""
echo "[6/8] Installing Gunicorn systemd service..."
# Substitute placeholder /home/pi and user=pi with the real deploying user.
HOME_DIR="$(eval echo "~${SERVICE_USER}")"
sed \
    -e "s|/home/pi|${HOME_DIR}|g" \
    -e "s|User=pi|User=${SERVICE_USER}|g" \
    -e "s|Group=pi|Group=${SERVICE_USER}|g" \
    "${PROJECT_ROOT}/config/gmrs-webapp.service" \
    > /etc/systemd/system/gmrs-webapp.service

systemctl daemon-reload
systemctl enable gmrs-webapp
systemctl restart gmrs-webapp
echo "  Gunicorn service started on 127.0.0.1:5000."

# ─── 7. Make scripts executable ──────────────────────────────────────────────
echo ""
echo "[7/8] Setting script permissions..."
chmod +x \
    "${PROJECT_ROOT}/scripts/run_daily_scanner.sh" \
    "${PROJECT_ROOT}/scripts/setup_cron.sh"

# ─── 8. Install midnight cron job ────────────────────────────────────────────
echo ""
echo "[8/8] Installing daily midnight cron job for user ${SERVICE_USER}..."
CRON_CMD="${PROJECT_ROOT}/scripts/run_daily_scanner.sh"
LOG_FILE="${PROJECT_ROOT}/logs/daily_scanner.log"
CRON_ENTRY="0 0 * * * ${CRON_CMD} >> ${LOG_FILE} 2>&1"
( crontab -u "${SERVICE_USER}" -l 2>/dev/null \
    | grep -vF "run_daily_scanner.sh" ; echo "${CRON_ENTRY}" ) \
    | crontab -u "${SERVICE_USER}" -
echo "  Cron entry installed (runs at 00:00 daily)."

# ─── Summary ─────────────────────────────────────────────────────────────────
echo ""
LAN_IP="$(hostname -I | awk '{print $1}')"
echo "============================================================"
echo "  Phase 2 install complete!"
echo ""
echo "  Web interface  : http://${LAN_IP}"
echo "  Reports go to  : ${PROJECT_ROOT}/reports/html/YYYY-MM-DD.html"
echo "  Scanner log    : ${PROJECT_ROOT}/logs/daily_scanner.log"
echo "  Web app log    : ${PROJECT_ROOT}/logs/webapp-access.log"
echo ""
echo "  Service status :"
echo "    sudo systemctl status gmrs-webapp"
echo "    sudo systemctl status apache2"
echo ""
echo "  First report will be generated at the next midnight run."
echo "  To trigger a test scan manually:"
echo "    ${PROJECT_ROOT}/scripts/run_daily_scanner.sh"
echo "============================================================"
