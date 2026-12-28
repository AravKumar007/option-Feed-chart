"""Personal order-flow engine: delta candles + option flow. Both are ESTIMATES.
Run:  python orderflow.py   (uses fake data; no broker needed)
"""
import random
from collections import defaultdict
from dataclasses import dataclass, field


@dataclass
class Candle:
    start: int
    levels: dict = field(default_factory=lambda: defaultdict(lambda: [0, 0]))  # price -> [sell, buy]

    @property
    def delta(self):
        return sum(b - s for s, b in self.levels.values())

    @property
    def volume(self):
        return sum(b + s for s, b in self.levels.values())


class Footprint:
    """Feed it every futures update: epoch seconds, last price, day's total volume, best bid/ask."""

    def __init__(self, seconds=60):
        self.seconds = seconds
        self.candle = None
        self.prev_vol = self.prev_ltp = None
        self.side = None  # 1 buy, 0 sell

    def on_tick(self, ts, ltp, total_vol, bid, ask):
        """Returns the finished candle when a new one starts, else None."""
        done, start = None, int(ts) // self.seconds * self.seconds
        if self.candle is None or start > self.candle.start:
            done, self.candle = self.candle, Candle(start)

        if ask and ltp >= ask:
            self.side = 1
        elif bid and ltp <= bid:
            self.side = 0
        elif self.prev_ltp is not None and ltp != self.prev_ltp:
            self.side = int(ltp > self.prev_ltp)

        qty = 0 if self.prev_vol is None else max(total_vol - self.prev_vol, 0)
        self.prev_vol, self.prev_ltp = total_vol, ltp
        if qty and self.side is not None:
            self.candle.levels[ltp][self.side] += qty
        return done


class OptionFlow:
    """Call update() every few minutes (OI changes slowly).
    chain = {(strike, "CE"|"PE"): (premium, oi_in_units)}
    """

    def __init__(self):
        self.prev = {}

    def update(self, chain):
        out = dict.fromkeys(["call_buy", "call_write", "put_buy", "put_write",
                             "call_cover", "call_unwind", "put_cover", "put_unwind"], 0.0)
        for key, (price, oi) in chain.items():
            if key in self.prev:
                old_price, old_oi = self.prev[key]
                dp, doi = price - old_price, oi - old_oi
                if dp and doi:
                    if doi > 0:
                        action = "buy" if dp > 0 else "write"
                    else:
                        action = "cover" if dp > 0 else "unwind"
                    side = "call" if key[1] == "CE" else "put"
                    out[f"{side}_{action}"] += abs(doi) * price
            self.prev[key] = (price, oi)
        return out


def show(c):
    print(f"\ncandle {c.start}  volume={c.volume}  delta={c.delta:+}")
    for price in sorted(c.levels, reverse=True):
        sell, buy = c.levels[price]
        print(f"  {price:>9.1f}  sell {sell:>6}  buy {buy:>6}  {buy - sell:+}")


def demo():
    random.seed(1)
    fp, flow = Footprint(), OptionFlow()
    price, vol = 25000.0, 0
    chain = {(k, t): [100.0, 100_000] for k in (24950, 25000, 25050) for t in ("CE", "PE")}
    flow.update({k: tuple(v) for k, v in chain.items()})
    for ts in range(181):
        price += random.choice([-0.5, 0, 0.5])
        vol += random.randrange(0, 500, 65)
        bid, ask = price - 0.5, price + 0.5
        ltp = random.choice([bid, ask])
        done = fp.on_tick(ts, ltp, vol, bid, ask)
        if done:
            show(done)
    for v in chain.values():
        v[0] += random.uniform(-10, 10)
        v[1] += random.randrange(-5000, 8000, 65)
    print("\noption flow (Rs lakh)")
    for name, rupees in flow.update({k: tuple(v) for k, v in chain.items()}).items():
        print(f"  {name:<12}{rupees / 1e5:8.1f}")


if __name__ == "__main__":
    demo()
