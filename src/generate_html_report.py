#!/usr/bin/env python3
"""
Generate a self-contained HTML utilization report from GMRS scan observations.
Can be imported by daily_scanner.py or executed standalone.
"""

import argparse
import csv
import html as html_mod
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Tuple
import sys

sys.path.insert(0, str(Path(__file__).parent))
from gmrs_channels import GmrsChannel, load_channels

# Color scale from low-utilization (green) to high-utilization (red).
# Index maps directly to the digit 0-9.
_CELL_COLORS = [
    "#e8f5e9",  # 0  –  0-9 %
    "#c8e6c9",  # 1  – 10-19 %
    "#a5d6a7",  # 2  – 20-29 %
    "#fff9c4",  # 3  – 30-39 %
    "#fff176",  # 4  – 40-49 %
    "#ffe082",  # 5  – 50-59 %
    "#ffb74d",  # 6  – 60-69 %
    "#ef9a9a",  # 7  – 70-79 %
    "#e57373",  # 8  – 80-89 %
    "#f44336",  # 9  – 90-100 %
]


def utilization_digit(total: int, busy: int) -> int:
    """Return a 0-9 digit representing utilization percentage."""
    if total == 0:
        return 0
    pct = (busy / total) * 100.0
    if pct <= 0.0:
        return 0
    if pct >= 100.0:
        return 9
    return min(9, int(pct // 10))


def load_observations(input_csv: str) -> Dict[Tuple[int, int], List[int]]:
    """Return {(channel, hour): [total_reads, busy_reads]} from observations CSV."""
    obs: Dict[Tuple[int, int], List[int]] = defaultdict(lambda: [0, 0])
    with open(input_csv, "r", newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            key = (int(row["gmrs_channel"]), int(row["hour"]))
            obs[key][0] += 1
            obs[key][1] += int(row["busy"])
    return obs


def generate_html(
    channels: List[GmrsChannel],
    observations: Dict[Tuple[int, int], List[int]],
    scan_date: str,
) -> str:
    """Produce a complete, self-contained HTML page for the utilization report."""
    hour_headers = "".join(f"<th>{h}</th>" for h in range(24))

    table_rows = ""
    for ch in channels:
        cells = ""
        for hour in range(24):
            total, busy = observations[(ch.channel, hour)]
            digit = utilization_digit(total, busy)
            color = _CELL_COLORS[digit]
            cells += (
                f'<td style="background:{color};text-align:center;font-weight:bold;">'
                f"{digit}</td>"
            )
        table_rows += (
            f"<tr>"
            f"<td style='text-align:center;font-weight:bold;'>"
            f"{html_mod.escape(str(ch.channel))}</td>"
            f"<td style='font-family:monospace;'>"
            f"{html_mod.escape(str(ch.frequency_mhz))} MHz</td>"
            f"{cells}"
            f"</tr>\n"
        )

    legend_items = ""
    for i, color in enumerate(_CELL_COLORS):
        lo = i * 10
        hi = 99 if i == 9 else (i + 1) * 10 - 1
        upper = "100" if i == 9 else str(hi)
        legend_items += (
            f'<span style="background:{color};padding:3px 8px;border:1px solid #ccc;'
            f'border-radius:3px;font-size:11px;display:inline-block;margin:2px;">'
            f"{i} = {lo}\u2013{upper}%</span> "
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>GMRS Utilization Report &ndash; {html_mod.escape(scan_date)}</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: Arial, Helvetica, sans-serif;
      background: #f0f2f5;
      color: #333;
      padding: 24px;
    }}
    .card {{
      background: #fff;
      border-radius: 6px;
      box-shadow: 0 2px 6px rgba(0,0,0,.12);
      padding: 24px;
      margin-bottom: 20px;
    }}
    h1 {{ font-size: 1.6rem; color: #2c3e50; margin-bottom: 4px; }}
    .subtitle {{ color: #666; font-size: 0.95rem; margin-bottom: 0; }}
    .back-link {{
      display: inline-block;
      margin-bottom: 18px;
      color: #2980b9;
      text-decoration: none;
      font-size: 0.9rem;
    }}
    .back-link:hover {{ text-decoration: underline; }}
    .table-wrap {{ overflow-x: auto; }}
    table {{
      border-collapse: collapse;
      width: 100%;
      font-size: 12px;
      white-space: nowrap;
    }}
    thead th {{
      background: #2c3e50;
      color: #fff;
      padding: 6px 8px;
      text-align: center;
    }}
    thead th:first-child,
    thead th:nth-child(2) {{ text-align: left; min-width: 90px; }}
    th:nth-child(2) {{ min-width: 120px; }}
    td {{ border: 1px solid #ddd; padding: 4px 6px; }}
    .legend {{ margin-top: 12px; line-height: 2; }}
    .footer {{
      font-size: 11px;
      color: #aaa;
      margin-top: 8px;
    }}
  </style>
</head>
<body>
  <a class="back-link" href="/">&larr; Back to report list</a>
  <div class="card">
    <h1>GMRS 462 MHz Utilization Report</h1>
    <p class="subtitle">Date: <strong>{html_mod.escape(scan_date)}</strong>
      &nbsp;&bull;&nbsp; Raspberry Pi 4 + RTL-SDR Blog V3</p>
  </div>
  <div class="card">
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>CH</th>
            <th>Frequency</th>
            {hour_headers}
          </tr>
        </thead>
        <tbody>
{table_rows}        </tbody>
      </table>
    </div>
    <div class="legend">
      <strong>Utilization key:</strong><br>
      {legend_items}
    </div>
    <p class="footer">
      Digit = floor(percent busy &divide; 10), capped at 9 &nbsp;&bull;&nbsp;
      Generated {html_mod.escape(scan_date)}
    </p>
  </div>
</body>
</html>"""


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Generate a GMRS HTML utilization report")
    p.add_argument("--channels", required=True, help="Path to channel CSV")
    p.add_argument("--input", required=True, help="Observations CSV from capture")
    p.add_argument("--output", required=True, help="Output HTML file path")
    p.add_argument("--date", required=True, help="Scan date label (YYYY-MM-DD)")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    channels = load_channels(args.channels)
    obs = load_observations(args.input)
    html_content = generate_html(channels, obs, args.date)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html_content, encoding="utf-8")
    print(f"HTML report written: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
