# GMRS 462 MHz Utilization Scanner (Raspberry Pi 4 + RTL-SDR Blog V3)

This project scans GMRS 462 MHz channels for 24 hours and generates a per-hour utilization report.

Directions provided to AI:

Create a full project using the "RTL-SDR Blog V3 USB Dongle" and a Raspberry Pi 4 to scan the GMRS 462 mhz frequencies over 24 hours and then print a report with columns of: The GMRS Channel number, The Frequency, and hours 0-23 with the hours column containing a utilization number from 0 to 9 representing the % of utilization during that hour. Create a file of the install commands needed for the Raspberry Pi, the data capture program and the report program along with any scripts required to execute those programs.

Create a new application that is auto started each day (using CRON) that collects this same utilization data. At the end of each day have it write an HTML friendly report to a directory using the date as the filename. Then create a web app to display the available dates and once selected, displays the report page for that date. Create a install_raspberry_pi2.sh script to install Apache httpd and any other required pieces and enable a web server on the default port 80 to service this web application.

## Report Output

The final report includes:
- GMRS Channel number
- Frequency (MHz)
- Hour columns `0` to `23`

Each hour column contains a utilization digit `0` to `9`, where:
- `0` = 0-9% busy
- `1` = 10-19% busy
- ...
- `9` = 90-100% busy

## Files

- `install_raspberry_pi.sh`: installs required OS and Python packages
- `config/gmrs_462_channels.csv`: GMRS channels/frequencies to scan
- `src/capture_gmrs.py`: captures channel activity samples
- `src/generate_report.py`: builds hourly utilization report
- `scripts/run_24h_scan.sh`: runs 24-hour capture
- `scripts/run_report.sh`: generates report files
- `scripts/run_full_pipeline.sh`: runs capture then report generation

## 1) Install on Raspberry Pi

IP: 192.168.15.167 (WiFi) dgardner / Newpuzzle

From the project root:

```bash
chmod +x install_raspberry_pi.sh scripts/*.sh
./install_raspberry_pi.sh
```

If this is your first RTL-SDR install, reboot once after installation.

## 2) Run 24-hour capture

```bash
./scripts/run_24h_scan.sh
```

Raw data is written to:
- `data/scan_observations.csv`

## 3) Generate report

```bash
./scripts/run_report.sh
```

Reports are written to:
- `reports/gmrs_utilization_report.csv`
- `reports/gmrs_utilization_report.txt`

## Optional: run entire flow in one command

```bash
./scripts/run_full_pipeline.sh
```

## Notes

- Detection is power-threshold based per channel and auto-calibrated at startup.
- You can tune sensitivity using `--threshold-margin-db` in `scripts/run_24h_scan.sh`.
- Lower margin detects weaker signals but may increase false positives.

---

## Phase 2 — Daily Auto-Scan + Web Interface

### New Files

| File | Purpose |
|---|---|
| `install_raspberry_pi2.sh` | Phase 2 install (Apache, Gunicorn, cron) |
| `src/daily_scanner.py` | Cron-launched daily capture + HTML report |
| `src/generate_html_report.py` | Builds self-contained HTML report from CSV |
| `webapp/app.py` | Flask web application |
| `webapp/templates/index.html` | Date listing page |
| `config/apache_gmrs.conf` | Apache reverse-proxy virtual host |
| `config/gmrs-webapp.service` | systemd unit for Gunicorn |
| `scripts/run_daily_scanner.sh` | Shell wrapper called by cron |
| `scripts/setup_cron.sh` | Installs the midnight cron entry |

### Phase 2 Install

Run **after** `install_raspberry_pi.sh` completes:

```bash
sudo bash install_raspberry_pi2.sh
```

The script:
1. Installs `apache2` and enables the `proxy`/`proxy_http` modules
2. Adds `flask` and `gunicorn` to the existing `.venv`
3. Installs and starts the Gunicorn systemd service on `127.0.0.1:5000`
4. Installs the Apache virtual host (port 80 → Gunicorn)
5. Registers a daily midnight cron job under your user account

### Cron Schedule

```
0 0 * * *  /home/pi/GMRS_Scanner/scripts/run_daily_scanner.sh >> .../logs/daily_scanner.log 2>&1
```

The scanner starts at midnight, captures 24 hours, then writes the HTML
report to `reports/html/YYYY-MM-DD.html`.

### Web Interface

Browse to `http://<Pi-IP>/` to see the date list.  
Click a date to open that day's color-coded utilization grid.

```
http://192.168.15.167/            # → date list
http://192.168.15.167/report/2026-03-31   # → individual report
```

### Service Management

```bash
sudo systemctl status gmrs-webapp      # Gunicorn app server
sudo systemctl status apache2          # web proxy

sudo systemctl restart gmrs-webapp     # restart after code changes
```

### Manual Test Run

To generate a report immediately without waiting for midnight:

```bash
./scripts/run_daily_scanner.sh
```

