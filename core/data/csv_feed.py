"""Strict CSV ingestion for OHLCV bars. Uses only the Python standard library."""
from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Iterable


class DataQuality(str, Enum):
    VERIFIED = "verified"
    ESTIMATED = "estimated"
    SIMULATED = "simulated"
    UNKNOWN = "unknown"


class DataValidationError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class Bar:
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float | None = None

    def __post_init__(self) -> None:
        if self.low > min(self.open, self.close) or self.high < max(self.open, self.close):
            raise DataValidationError(f"Invalid OHLC range at {self.timestamp.isoformat()}")
        if self.low > self.high:
            raise DataValidationError(f"Low exceeds high at {self.timestamp.isoformat()}")
        if self.volume is not None and self.volume < 0:
            raise DataValidationError(f"Negative volume at {self.timestamp.isoformat()}")


ALIASES = {
    "timestamp": ("timestamp", "datetime", "date", "ts", "time", "epoch"),
    "open": ("open", "o"), "high": ("high", "h"),
    "low": ("low", "l"), "close": ("close", "c", "ltp"),
    "volume": ("volume", "vol", "v", "tottrdqty"),
}


def _timestamp(raw: str, epoch: bool = False) -> datetime:
    value = raw.strip()
    if epoch:
        number = float(value)
        # NSE epochs in this project are seconds. Millisecond epochs are accepted too.
        if number > 10_000_000_000:
            number /= 1000
        return datetime.fromtimestamp(number, tz=timezone.utc)
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    # Naive exchange timestamps are explicitly interpreted as Asia/Kolkata.
    if parsed.tzinfo is None:
        from zoneinfo import ZoneInfo
        parsed = parsed.replace(tzinfo=ZoneInfo("Asia/Kolkata"))
    return parsed


def load_bars(path: str | Path, *, sort: bool = True, deduplicate: bool = True) -> list[Bar]:
    """Load common OHLCV CSV layouts; missing volume remains None, never fabricated."""
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(source)
    with source.open("r", newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise DataValidationError("CSV must contain a header row")
        normalized = {name.strip().lower(): name for name in reader.fieldnames}
        columns: dict[str, str | None] = {}
        for field, choices in ALIASES.items():
            columns[field] = next((normalized[c] for c in choices if c in normalized), None)
        missing = [name for name in ("timestamp", "open", "high", "low", "close") if not columns[name]]
        if missing:
            raise DataValidationError("Missing required CSV columns: " + ", ".join(missing))
        bars: list[Bar] = []
        for line_no, row in enumerate(reader, start=2):
            try:
                raw_ts = row[columns["timestamp"]]  # type: ignore[index]
                ts = _timestamp(raw_ts, epoch=columns["timestamp"].lower() == "epoch")
                values = {k: float(row[columns[k]]) for k in ("open", "high", "low", "close")}  # type: ignore[index]
                raw_volume = row.get(columns["volume"]) if columns["volume"] else None
                volume = float(raw_volume) if raw_volume not in (None, "") else None
                bars.append(Bar(timestamp=ts, volume=volume, **values))
            except (TypeError, ValueError, OverflowError, OSError) as exc:
                raise DataValidationError(f"Invalid row {line_no}: {exc}") from exc
    if sort:
        bars.sort(key=lambda item: item.timestamp)
    if deduplicate:
        unique: dict[datetime, Bar] = {}
        for bar in bars:
            unique[bar.timestamp] = bar
        bars = sorted(unique.values(), key=lambda item: item.timestamp)
    if not bars:
        raise DataValidationError("CSV contains no usable bars")
    return bars


def quality_for(bars: Iterable[Bar], *, source_label: str = "") -> DataQuality:
    """Do not infer verification from file format; source provenance must be explicit."""
    label = source_label.strip().lower()
    if label.startswith("simulated") or label.startswith("synthetic"):
        return DataQuality.SIMULATED
    if label.startswith("verified:"):
        return DataQuality.VERIFIED
    if label.startswith("estimated:"):
        return DataQuality.ESTIMATED
    return DataQuality.UNKNOWN
