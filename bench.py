"""python bench.py  (run from the repo folder). Speed test on a full day of fake ticks."""
import json
import time

import dashboard
import footprint


def run(name, fake, data, ticks):
    t = time.perf_counter()
    for _ in range(ticks):
        fake()
    per_tick = (time.perf_counter() - t) / ticks
    t = time.perf_counter()
    for _ in range(20):
        out = data()
    ms = (time.perf_counter() - t) / 20 * 1000
    print(f"{name:<10} {1 / per_tick:>9,.0f} ticks/s   /data {ms:6.1f} ms   {len(json.dumps(out)) / 1024:6.0f} KB")


run("footprint", footprint.fake, footprint.data, 7600)
run("dashboard", dashboard.fake_tick, dashboard.data, 5100)
