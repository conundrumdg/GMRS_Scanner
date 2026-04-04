#!/usr/bin/env python3
"""
Daily GMRS scanner — cron entry point.

Runs at midnight via cron, captures 24 hours of GMRS 462 MHz channel
occupancy data, then generates a self-contained HTML utilization report
named YYYY-MM-DD.html in the configured reports directory.

Cron entry (installed by setup_cron.sh):
  0 0 * * * /home/pi/GMRS_Scanner/scripts/run_daily_scanner.sh >> ...
"""

import argparse
import csv
import math
import signal
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List

import numpy as np
try:
    from rtlsdr import RtlSdr
except AttributeError as exc:
    if "rtlsdr_set_dithering" in str(exc):
        print(
            "ERROR: pyrtlsdr expects a newer librtlsdr symbol (rtlsdr_set_dithering) "
            "than the system library provides.\n"
            "Fix by reinstalling compatible Python deps in your venv:\n"
            "  source .venv/bin/activate\n"
            "  pip install --upgrade 'pyrtlsdr>=0.3.0,<0.4.0'",
            file=sys.stderr,
        )
        raise SystemExit(1) from exc
    raise

sys.path.insert(0, str(Path(__file__).parent))
from gmrs_channels import GmrsChannel, load_channels
from generate_html_report import generate_html, load_observations


# ─── RTL-SDR helpers ──────────────────────────────────────────────────────────

def _power_db(samples: np.ndarray) -> float:
    return 10.0 * math.log10(float(np.mean(np.abs(samples) ** 2) + 1e-12))


def _calibrate(
    sdr: RtlSdr,
    channels: List[GmrsChannel],
    reads: int,
    settle_s: float,
    n_samples: int,
    margin_db: float,
) -> Dict[int, float]:
    """Measure per-channel noise floor and return detection thresholds."""
    thresholds: Dict[int, float] = {}
    print("Calibrating noise floor per channel…")
    for ch in channels:
        sdr.center_freq = ch.frequency_mhz * 1e6
        time.sleep(settle_s)
        baselines = [_power_db(sdr.read_samples(n_samples)) for _ in range(reads)]
        floor_db = float(np.median(baselines))
        thresholds[ch.channel] = floor_db + margin_db
        print(
            f"  CH {ch.channel:>2}  {ch.frequency_mhz:.4f} MHz: "
            f"floor {floor_db:.2f} dB  threshold {thresholds[ch.channel]:.2f} dB"
        )
    return thresholds


# ─── Argument parsing ─────────────────────────────────────────────────────────

def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Daily GMRS capture + HTML report pipeline (run via cron)"
    )
    p.add_argument("--channels", required=True, help="Channel definition CSV")
    p.add_argument("--reports-dir", required=True, help="Directory for HTML reports")
    p.add_argument("--data-dir", required=True, help="Directory for raw observation CSVs")
    p.add_argument("--duration-hours", type=float, default=24.0)
    p.add_argument("--sample-rate", type=float, default=1024000)
    p.add_argument("--samples-per-read", type=int, default=262144)
    p.add_argument("--gain", type=str, default="auto")
    p.add_argument("--calibration-reads", type=int, default=4)
    p.add_argument("--threshold-margin-db", type=float, default=8.0)
    p.add_argument("--settle-ms", type=int, default=60)
    return p.parse_args()


# ─── Main ─────────────────────────────────────────────────────────────────────

def main() -> int:
    args = _parse_args()
    channels = load_channels(args.channels)
    if not channels:
        print("ERROR: no channels loaded from CSV.", file=sys.stderr)
        return 1

    scan_date = datetime.now().strftime("%Y-%m-%d")
    data_dir = Path(args.data_dir)
    reports_dir = Path(args.reports_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    obs_csv = data_dir / f"{scan_date}-observations.csv"
    html_out = reports_dir / f"{scan_date}.html"

    # ── Signal handling so SIGTERM writes whatever was collected ──────────────
    stop_requested = False

    def _handle_signal(signum: int, frame: object) -> None:  # type: ignore[type-arg]
        nonlocal stop_requested
        stop_requested = True
        print(f"[{datetime.now().isoformat(timespec='seconds')}] "
              "Signal received — finishing current pass then generating report…")

    signal.signal(signal.SIGINT, _handle_signal)
    signal.signal(signal.SIGTERM, _handle_signal)

    settle_s = max(args.settle_ms, 0) / 1000.0
    n_samples = max(args.samples_per_read, 1024)

    sdr = RtlSdr()
    rows_written = 0
    try:
        sdr.sample_rate = args.sample_rate
        sdr.gain = "auto" if args.gain.strip().lower() == "auto" else float(args.gain)

        thresholds = _calibrate(
            sdr=sdr,
            channels=channels,
            reads=max(args.calibration_reads, 1),
            settle_s=settle_s,
            n_samples=n_samples,
            margin_db=args.threshold_margin_db,
        )

        start = datetime.now()
        end = start + timedelta(hours=args.duration_hours)

        print(
            f"[{scan_date}] Capture start={start.isoformat(timespec='seconds')} "
            f"end={end.isoformat(timespec='seconds')}"
        )

        with open(obs_csv, "w", newline="", encoding="utf-8") as out_fh:
            writer = csv.writer(out_fh)
            writer.writerow([
                "timestamp_local", "hour", "gmrs_channel",
                "frequency_mhz", "power_db", "threshold_db", "busy",
            ])

            while not stop_requested and datetime.now() < end:
                for ch in channels:
                    if stop_requested or datetime.now() >= end:
                        break
                    sdr.center_freq = ch.frequency_mhz * 1e6
                    if settle_s > 0:
                        time.sleep(settle_s)
                    samples = sdr.read_samples(n_samples)
                    pwr_db = _power_db(samples)
                    busy = 1 if pwr_db > thresholds[ch.channel] else 0
                    now = datetime.now()
                    writer.writerow([
                        now.isoformat(timespec="seconds"),
                        now.hour,
                        ch.channel,
                        f"{ch.frequency_mhz:.4f}",
                        f"{pwr_db:.3f}",
                        f"{thresholds[ch.channel]:.3f}",
                        busy,
                    ])
                    rows_written += 1
                out_fh.flush()

    finally:
        sdr.close()

    print(f"Capture complete: {rows_written} rows → {obs_csv}")

    # ── Generate HTML report from the collected observations ──────────────────
    print("Generating HTML report…")
    obs = load_observations(str(obs_csv))
    html_content = generate_html(channels, obs, scan_date)
    html_out.write_text(html_content, encoding="utf-8")
    print(f"HTML report written: {html_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
