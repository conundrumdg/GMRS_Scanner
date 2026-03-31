import csv
from dataclasses import dataclass
from typing import List


@dataclass(frozen=True)
class GmrsChannel:
    channel: int
    frequency_mhz: float


def load_channels(csv_path: str) -> List[GmrsChannel]:
    channels: List[GmrsChannel] = []
    with open(csv_path, "r", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            channels.append(
                GmrsChannel(
                    channel=int(row["gmrs_channel"]),
                    frequency_mhz=float(row["frequency_mhz"]),
                )
            )

    channels.sort(key=lambda c: c.channel)
    return channels
