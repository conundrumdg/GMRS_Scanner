import argparse
import csv
from collections import defaultdict
from pathlib import Path

from gmrs_channels import load_channels


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate GMRS per-hour utilization report from capture observations."
    )
    parser.add_argument("--channels", required=True, help="Path to channel CSV")
    parser.add_argument("--input", required=True, help="Observation CSV from capture")
    parser.add_argument("--output-csv", required=True, help="Report CSV path")
    parser.add_argument("--output-txt", required=True, help="Fixed-width text report path")
    return parser.parse_args()


def utilization_digit(percent: float) -> int:
    # Map 0-100% to 0-9 where each step is a 10% bucket.
    if percent <= 0:
        return 0
    if percent >= 100:
        return 9
    return min(9, int(percent // 10))


def main() -> int:
    args = parse_args()
    channels = load_channels(args.channels)

    observations: dict[tuple[int, int], list[int]] = defaultdict(lambda: [0, 0])
    with open(args.input, "r", newline="", encoding="utf-8") as in_file:
        reader = csv.DictReader(in_file)
        for row in reader:
            channel = int(row["gmrs_channel"])
            hour = int(row["hour"])
            busy = int(row["busy"])

            key = (channel, hour)
            observations[key][0] += 1
            observations[key][1] += 1 if busy else 0

    headers = ["GMRS Channel", "Frequency"] + [str(h) for h in range(24)]
    output_rows: list[list[str]] = []

    for ch in channels:
        row: list[str] = [str(ch.channel), f"{ch.frequency_mhz:.4f}"]
        for hour in range(24):
            total, busy_count = observations[(ch.channel, hour)]
            percent = 0.0 if total == 0 else (busy_count / total) * 100.0
            row.append(str(utilization_digit(percent)))
        output_rows.append(row)

    csv_path = Path(args.output_csv)
    txt_path = Path(args.output_txt)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    txt_path.parent.mkdir(parents=True, exist_ok=True)

    with open(csv_path, "w", newline="", encoding="utf-8") as out_csv:
        writer = csv.writer(out_csv)
        writer.writerow(headers)
        writer.writerows(output_rows)

    col_widths = [max(len(headers[i]), *(len(r[i]) for r in output_rows)) for i in range(len(headers))]

    with open(txt_path, "w", encoding="utf-8") as out_txt:
        header_line = " | ".join(headers[i].ljust(col_widths[i]) for i in range(len(headers)))
        out_txt.write(header_line + "\n")
        out_txt.write("-+-".join("-" * w for w in col_widths) + "\n")
        for row in output_rows:
            out_txt.write(" | ".join(row[i].ljust(col_widths[i]) for i in range(len(row))) + "\n")

    print(f"Report written: {csv_path}")
    print(f"Report written: {txt_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
