"""pip install fastapi uvicorn
python dashboard.py  ->  http://127.0.0.1:8000   (keep orderflow.py in the same folder)
"""
import random
import time

from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from orderflow import Footprint

app = FastAPI()
fp = Footprint(60)
candles = {}
state = {"ts": int(time.time()) // 60 * 60 - 7200, "price": 25000.0,
         "vol": 0, "cvd": 0, "pv": 0.0, "q": 0}


def feed(ts, ltp, total_vol, bid, ask):
    """Point your broker WebSocket here instead of fake_tick()."""
    qty = max(total_vol - state["vol"], 0)
    state["vol"] = total_vol
    done = fp.on_tick(ts, ltp, total_vol, bid, ask)
    if done:
        state["cvd"] += done.delta
    state["pv"] += ltp * qty
    state["q"] += qty
    t = fp.candle.start
    c = candles.setdefault(t, {"time": t, "open": ltp, "high": ltp, "low": ltp})
    c.update(high=max(c["high"], ltp), low=min(c["low"], ltp), close=ltp,
             volume=fp.candle.volume, delta=fp.candle.delta,
             cvd=state["cvd"] + fp.candle.delta,
             vwap=state["pv"] / state["q"] if state["q"] else ltp)


def fake_tick():
    state["ts"] += 3
    state["price"] += random.choice([-1, -0.5, 0, 0.5, 1])
    p = state["price"]
    feed(state["ts"], p + random.choice([-0.5, 0.5]),
         state["vol"] + random.randrange(0, 650, 65), p - 0.5, p + 0.5)


for _ in range(2400):
    fake_tick()


@app.get("/data")
def data():
    fake_tick()  # remove when using real data
    return list(candles.values())


PAGE = """<!doctype html><meta charset="utf-8"><title>Order flow</title>
<body style="margin:0;background:#111;color:#ddd;font:13px sans-serif">
<div style="padding:6px">FAKE DATA · candles + VWAP · volume · delta · CVD</div>
<div id="c" style="height:92vh"></div>
<script src="https://cdn.jsdelivr.net/npm/lightweight-charts@4.2.3/dist/lightweight-charts.standalone.production.js"></script>
<script>
const G='#26a69a', R='#ef5350';
const chart=LightweightCharts.createChart(document.getElementById('c'),{autoSize:true,
  layout:{background:{color:'#111'},textColor:'#ddd'},
  grid:{vertLines:{color:'#222'},horzLines:{color:'#222'}},timeScale:{timeVisible:true}});
const band=(s,top,bottom)=>{s.priceScale().applyOptions({scaleMargins:{top,bottom}});return s};
const price=band(chart.addCandlestickSeries({upColor:G,downColor:R,wickUpColor:G,wickDownColor:R,borderVisible:false}),0.02,0.45);
const vwap=chart.addLineSeries({color:'#ffb300',lineWidth:1});
const vol=band(chart.addHistogramSeries({priceScaleId:'vol',title:'Vol'}),0.57,0.29);
const delta=band(chart.addHistogramSeries({priceScaleId:'delta',title:'Delta'}),0.73,0.13);
const cvd=band(chart.addLineSeries({priceScaleId:'cvd',title:'CVD',color:'#42a5f5'}),0.88,0);
async function tick(){
  const d=await (await fetch('/data')).json();
  price.setData(d);
  vwap.setData(d.map(x=>({time:x.time,value:x.vwap})));
  vol.setData(d.map(x=>({time:x.time,value:x.volume,color:x.close>=x.open?G:R})));
  delta.setData(d.map(x=>({time:x.time,value:x.delta,color:x.delta>=0?G:R})));
  cvd.setData(d.map(x=>({time:x.time,value:x.cvd})));
  setTimeout(tick,1000);
}
tick();
</script>"""


@app.get("/", response_class=HTMLResponse)
def home():
    return PAGE


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
