"""Market mood panel -> http://127.0.0.1:8002  (needs orderflow.py beside it). FAKE DATA."""
import csv
import random
import time
from collections import deque

from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from orderflow import OptionFlow

app = FastAPI()
flow, recent, spots, vixes = OptionFlow(), deque(maxlen=5), deque(maxlen=6), deque(maxlen=6)
view = {}


def update(spot, vwap, vix, chain):
    """Call every 3 minutes with live data. chain = {(strike, "CE"|"PE"): (premium, oi)}"""
    recent.append(flow.update(chain))
    spots.append(spot)
    vixes.append(vix)
    f = {k: sum(r[k] for r in recent) for k in recent[0]}
    bull = f["put_write"] + f["call_buy"] + f["call_cover"]
    bear = f["call_write"] + f["put_buy"] + f["put_cover"]
    sign = lambda x: (x > 0) - (x < 0)
    checks = {
        "Option flow": 1 if bull > 1.2 * bear else -1 if bear > 1.2 * bull else 0,
        "Price vs VWAP": sign(spot - vwap),
        "Price, last 15 min": sign(spot - spots[0]),
        "VIX, last 15 min": -sign(vix - vixes[0]),
    }
    score = sum(checks.values())
    oi = {t: {k: v[1] for (k, x), v in chain.items() if x == t} for t in ("CE", "PE")}
    view.update(
        spot=spot, vwap=vwap, vix=vix, score=score, checks=checks, flow=f,
        mood="BULLISH LEAN" if score >= 3 else "BEARISH LEAN" if score <= -3 else "NO CLEAR SIDE",
        pcr=sum(oi["PE"].values()) / max(sum(oi["CE"].values()), 1),
        resistance=max(oi["CE"], key=oi["CE"].get), support=max(oi["PE"], key=oi["PE"].get))
    with open("mood_log.csv", "a", newline="") as fh:  # automatic record of what it said
        csv.writer(fh).writerow([int(time.time()), view["mood"], score, spot])


# ---- fake data: remove once the broker feed calls update() ----
S = {"spot": 25300.0, "vix": 12.5,
     "chain": {(k, t): [120.0, 1_000_000] for k in range(25100, 25501, 50) for t in ("CE", "PE")}}


def fake():
    move = random.uniform(-25, 28)
    S["spot"] += move
    S["vix"] += random.uniform(-0.15, 0.15)
    for (k, t), v in S["chain"].items():
        v[0] = max(5, v[0] + (move if t == "CE" else -move) * 0.5 + random.uniform(-3, 3))
        v[1] = max(0, v[1] + random.randrange(-30000, 45000, 65))
    update(S["spot"], 25300.0, S["vix"], {k: tuple(v) for k, v in S["chain"].items()})


for _ in range(6):
    fake()


@app.get("/", response_class=HTMLResponse)
def home():
    fake()  # remove with real data
    v = view
    color = "#26a69a" if v["score"] >= 3 else "#ef5350" if v["score"] <= -3 else "#ffb300"
    word = {1: "▲ up", -1: "▼ down", 0: "• flat"}
    checks = "".join(f"<tr><td>{k}<td>{word[s]}" for k, s in v["checks"].items())
    money = "".join(f"<tr><td>{k.replace('_', ' ')}<td>₹{x / 1e7:.1f} cr" for k, x in v["flow"].items())
    return f"""<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="5">
<body style="background:#111;color:#ddd;font:15px sans-serif;max-width:420px;margin:auto">
<p>FAKE DATA</p><h1 style="color:{color}">{v['mood']} ({v['score']:+}/4)</h1>
<p>Nifty {v['spot']:.0f} · VWAP {v['vwap']:.0f} · VIX {v['vix']:.2f} · PCR {v['pcr']:.2f}</p>
<p>Support {v['support']} (max put OI) · Resistance {v['resistance']} (max call OI)</p>
<table width="100%">{checks}</table><h3>Estimated flow, last 15 min</h3><table width="100%">{money}</table>"""


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8002)
