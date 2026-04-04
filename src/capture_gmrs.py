import argparse
import csv
import math
import signal
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict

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

from gmrs_channels import GmrsChannel, load_channels


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Scan GMRS 462 MHz channels with RTL-SDR and write raw occupancy samples."
    )
    parser.add_argument("--channels", required=True, help="Path to channel CSV")
    parser.add_argument("--output", required=True, help="Output observation CSV")
    parser.add_argument("--duration-hours", type=float, default=24.0)
    parser.add_argument("--sample-rate", type=float, default=1024000)
    parser.add_argument("--samples-per-read", type=int, default=262144)
    parser.add_argument("--gain", type=str, default="auto")
    parser.add_argument("--calibration-reads", type=int, default=4)
    parser.add_argument("--threshold-margin-db", type=float, default=8.0)
    parser.add_argument("--settle-ms", type=int, default=60)
    return parser.parse_args()


def power_db(samples: np.ndarray) -> float:
    avg_power = float(np.mean(np.abs(samples) ** 2) + 1e-12)
    return 10.0 * math.log10(avg_power)


def calibrate_thresholds(
    sdr: RtlSdr,
    channels: list[GmrsChannel],
    calibration_reads: int,
    settle_s: float,
    samples_per_read: int,
    margin_db: float,
) -> Dict[int, float]:
    thresholds: Dict[int, float] = {}
    print("Calibrating noise floor per channel...")

    for ch in channels:
        sdr.center_freq = ch.frequency_mhz * 1e6
        time.sleep(settle_s)
        reads = []
        for _ in range(calibration_reads):
            samples = sdr.read_samples(samples_per_read)
            reads.append(power_db(samples))
        baseline = float(np.median(reads))
        thresholds[ch.channel] = baseline + margin_db
        print(
            f"  CH {ch.channel:>2} {ch.frequency_mhz:.4f} MHz: "
            f"baseline {baseline:.2f} dB, threshold {thresholds[ch.channel]:.2f} dB"
        )

    return thresholds


def main() -> int:
    args = parse_args()
    channels = load_channels(args.channels)
    if not channels:
        print("No channels loaded. Check channel CSV.", file=sys.stderr)
        return 1

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    stop_requested = False

    def on_signal(signum, frame):  # type: ignore[no-untyped-def]
        del signum, frame
        nonlocal stop_requested
        stop_requested = True
        print("Stop signal received, ending capture loop...")

    signal.signal(signal.SIGINT, on_signal)
    signal.signal(signal.SIGTERM, on_signal)

    sdr = RtlSdr()
    try:
        sdr.sample_rate = args.sample_rate
        if args.gain.strip().lower() == "auto":
            sdr.gain = "auto"
        else:
            sdr.gain = float(args.gain)

        settle_s = max(args.settle_ms, 0) / 1000.0
        thresholds = calibrate_thresholds(
            sdr=sdr,
            channels=channels,
            calibration_reads=max(args.calibration_reads, 1),
            settle_s=settle_s,
            samples_per_read=max(args.samples_per_read, 1024),
            margin_db=args.threshold_margin_db,
        )

        start = datetime.now()
        end = start + timedelta(hours=args.duration_hours)

        print(f"Capture start: {start.isoformat(timespec='seconds')}")
        print(f"Capture end:   {end.isoformat(timespec='seconds')}")

        rows_written = 0
        with open(output_path, "w", newline="", encoding="utf-8") as out_file:
            writer = csv.writer(out_file)
            writer.writerow(
                [
                    "timestamp_local",
                    "hour",
                    "gmrs_channel",
                    "frequency_mhz",
                    "power_db",
                    "threshold_db",
                    "busy",
                ]
            )

            while not stop_requested and datetime.now() < end:
                for ch in channels:
                    if stop_requested or datetime.now() >= end:
                        break

                    sdr.center_freq = ch.frequency_mhz * 1e6
                    if settle_s > 0:
                        time.sleep(settle_s)

                    samples = sdr.read_samples(args.samples_per_read)
                    pwr_db = power_db(samples)
                    busy = 1 if pwr_db > thresholds[ch.channel] else 0

                    now = datetime.now()
                    writer.writerow(
                        [
                            now.isoformat(timespec="seconds"),
                            now.hour,
                            ch.channel,
                            f"{ch.frequency_mhz:.4f}",
                            f"{pwr_db:.3f}",
                            f"{thresholds[ch.channel]:.3f}",
                            busy,
                        ]
                    )
                    rows_written += 1

                out_file.flush()

        print(f"Capture complete. Rows written: {rows_written}")
        print(f"Output: {output_path}")
        return 0
    finally:
        sdr.close()


if __name__ == "__main__":
    raise SystemExit(main())
