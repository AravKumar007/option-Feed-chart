"""TPO and volume-profile calculations from OHLCV bars.

Volume at price is an OHLC-derived allocation estimate, not exchange trade-by-price data.
TPO counts a bar once at each price step touched by its range.
"""
from __future__ import annotations
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from typing import Iterable
from core.data.csv_feed import Bar


@dataclass(frozen=True, slots=True)
class ProfileLevel:
    price: float
    volume: float
    tpo: int


def _tick_index(price: float, tick_size: float) -> int:
    return int(round(price / tick_size))


def build_profile(bars: Iterable[Bar], *, tick_size: float = 0.05, value_area_pct: float = 0.70) -> dict:
    """Build a session profile. Each bar's volume is spread evenly across its touched ticks."""
    if tick_size <= 0:
        raise ValueError("tick_size must be positive")
    if not 0 < value_area_pct <= 1:
        raise ValueError("value_area_pct must be in (0, 1]")
    rows = list(bars)
    if not rows:
        raise ValueError("At least one bar is required")
    volume_by_tick: dict[int, float] = defaultdict(float)
    tpo_by_tick: dict[int, int] = defaultdict(int)
    volume_available = all(bar.volume is not None for bar in rows)
    for bar in rows:
        lo, hi = _tick_index(bar.low, tick_size), _tick_index(bar.high, tick_size)
        touched = list(range(lo, hi + 1))
        for level in touched:
            tpo_by_tick[level] += 1
            if volume_available:
                volume_by_tick[level] += float(bar.volume or 0) / len(touched)
    levels = sorted(tpo_by_tick)
    metric = volume_by_tick if volume_available else {k: float(tpo_by_tick[k]) for k in levels}
    poc = max(levels, key=lambda k: (metric[k], -k))
    target = sum(metric.values()) * value_area_pct
    included = {poc}
    accumulated = metric[poc]
    low_i = high_i = levels.index(poc)
    # Expand to the adjacent available price level with the larger contribution.
    while accumulated < target and (low_i > 0 or high_i < len(levels) - 1):
        below = levels[low_i - 1] if low_i > 0 else None
        above = levels[high_i + 1] if high_i < len(levels) - 1 else None
        if below is None:
            chosen, low_i = above, high_i + 1
        elif above is None:
            chosen, high_i = below, low_i - 1
        elif metric[above] >= metric[below]:
            chosen, high_i = above, high_i + 1
        else:
            chosen, low_i = below, low_i - 1
        included.add(chosen)
        accumulated += metric[chosen]
    to_price = lambda idx: round(idx * tick_size, 8)
    return {
        "method": "volume_at_price_estimate" if volume_available else "tpo_count_only",
        "tick_size": tick_size,
        "value_area_pct": value_area_pct,
        "poc": to_price(poc),
        "vah": to_price(max(included)),
        "val": to_price(min(included)),
        "total_volume": sum(float(b.volume or 0) for b in rows) if volume_available else None,
        "levels": [ProfileLevel(to_price(p), round(metric[p], 4), tpo_by_tick[p]).__dict__ if hasattr(ProfileLevel, "__dict__") else {"price": to_price(p), "volume": round(metric[p], 4), "tpo": tpo_by_tick[p]} for p in levels],
        "volume_is_estimated": volume_available,
    }


def profile_summary(bars: Iterable[Bar], *, tick_size: float = 0.05, value_area_pct: float = 0.70) -> dict:
    rows = list(bars)
    result = build_profile(rows, tick_size=tick_size, value_area_pct=value_area_pct)
    by_day: dict[date, list[Bar]] = defaultdict(list)
    for bar in rows:
        by_day[bar.timestamp.date()].append(bar)
    sessions = []
    for day, day_bars in sorted(by_day.items()):
        first = day_bars[0]
        # Initial Balance = first 60 minutes from the first observed bar (usually 09:15 IST).
        cutoff = first.timestamp.timestamp() + 60 * 60
        ib = [b for b in day_bars if b.timestamp.timestamp() < cutoff]
        sessions.append({
            "date": day.isoformat(), "open": first.open,
            "high": max(b.high for b in day_bars), "low": min(b.low for b in day_bars),
            "close": day_bars[-1].close,
            "ib_high": max(b.high for b in ib), "ib_low": min(b.low for b in ib),
            "range": max(b.high for b in day_bars) - min(b.low for b in day_bars),
            "bars": len(day_bars),
        })
    result["sessions"] = sessions
    return result
