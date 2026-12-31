"""Validate a historical CSV and print a compact data/profile report."""
import argparse
import json
from pathlib import Path
from core.data.csv_feed import load_bars, quality_for
from core.market_profile.profile import profile_summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate OHLCV CSV and inspect market profile")
    parser.add_argument("csv", type=Path)
    parser.add_argument("--tick-size", type=float, default=0.05)
    parser.add_argument("--source", default="unknown")
    args = parser.parse_args()
    bars = load_bars(args.csv)
    output = {
        "file": str(args.csv), "rows": len(bars),
        "start": bars[0].timestamp.isoformat(), "end": bars[-1].timestamp.isoformat(),
        "volume_available": all(b.volume is not None for b in bars),
        "data_quality": quality_for(bars, source_label=args.source).value,
        "profile": profile_summary(bars, tick_size=args.tick_size),
    }
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
