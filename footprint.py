"""Footprint chart. python footprint.py -> http://127.0.0.1:8001  (pip install fastapi uvicorn)
Self-contained. FAKE DATA until your broker WebSocket calls feed()."""
import random
import time

from fastapi import FastAPI
from fastapi.responses import HTMLResponse

TF, STEP, RATIO, MIN_QTY = 300, 5, 3.0, 200   # candle secs, price bucket, imbalance ratio/min qty
IST = 19800
app = FastAPI()
bars, profile = [], {}
S = {"vol": None, "ltp": None, "side": None, "day": None, "cvd": 0, "pv": 0.0, "q": 0, "ib": None}


def feed(ts, ltp, total_vol, bid, ask):
    """ts = epoch secs, total_vol = day's volume, use NIFTY futures."""
    day = (int(ts) + IST) // 86400
    if day != S["day"]:
        bars.clear(); profile.clear()
        S.update(day=day, vol=None, ltp=None, side=None, cvd=0, pv=0.0, q=0, ib=None)
    start = int(ts) // TF * TF
    if not bars or start > bars[-1]["t"]:
        if bars:
            S["cvd"] += delta(bars[-1])
        bars.append({"t": start, "o": ltp, "h": ltp, "l": ltp, "c": ltp, "lv": {}})
    b = bars[-1]
    b.update(h=max(b["h"], ltp), l=min(b["l"], ltp), c=ltp)
    if ask and ltp >= ask:
        S["side"] = 1
    elif bid and ltp <= bid:
        S["side"] = 0
    elif S["ltp"] is not None and ltp != S["ltp"]:
        S["side"] = int(ltp > S["ltp"])
    qty = 0 if S["vol"] is None else max(total_vol - S["vol"], 0)
    S["vol"], S["ltp"] = total_vol, ltp
    if qty and S["side"] is not None:
        p = int(ltp // STEP * STEP)
        b["lv"].setdefault(p, [0, 0])[S["side"]] += qty   # [bid(sell), ask(buy)]
        profile[p] = profile.get(p, 0) + qty
    S["pv"] += ltp * qty
    S["q"] += qty
    b["vwap"] = S["pv"] / S["q"] if S["q"] else ltp
    if (int(ts) + IST) % 86400 < 37500:  # before 10:15 IST
        hi, lo = S["ib"] or (ltp, ltp)
        S["ib"] = (max(hi, ltp), min(lo, ltp))


def delta(b):
    return sum(a - s for s, a in b["lv"].values())


def analyse(b, cvd, live):
    lv = b["lv"]
    cells = []
    for p in sorted(lv, reverse=True):
        s, a = lv[p]
        below, above = lv.get(p - STEP), lv.get(p + STEP)
        cells.append([p, s, a,
                      bool(above) and s >= MIN_QTY and s >= RATIO * max(above[1], 1),   # sell imbalance
                      bool(below) and a >= MIN_QTY and a >= RATIO * max(below[0], 1)])  # buy imbalance
    note = []
    if len(cells) > 3 and not live:  # thin volume at an extreme = exhaustion
        thin = 0.15 * sum(s + a for s, a in lv.values()) / len(cells) / 2
        if cells[0][2] <= thin:
            note.append("BUY EXH")
        if cells[-1][1] <= thin:
            note.append("SELL EXH")
    return {k: b[k] for k in ("t", "o", "h", "l", "c", "vwap")} | {
        "cells": cells, "delta": delta(b), "cvd": cvd, "vol": sum(map(sum, lv.values())),
        "poc": max(lv, key=lambda p: sum(lv[p])) if lv else None, "note": note}


def rsi(c, n=14):
    out, g, l = [None] * len(c), 0.0, 0.0
    for i in range(1, len(c)):
        d, w = c[i] - c[i - 1], min(i, n)
        g += (max(d, 0) - g) / w
        l += (max(-d, 0) - l) / w
        if i >= n and g + l:
            out[i] = 100 * g / (g + l)
    return out


# ---- fake market: remove this block once the broker feed is connected ----
now = int(time.time())
F = {"ts": (now + IST) // 86400 * 86400 - IST + 33300, "p": 25300.0, "v": 0}  # 09:15 IST


def fake():
    F["ts"] += 2
    F["p"] += random.choice([-1.5, -0.5, 0, 0.5, 1.5])
    F["v"] += random.choice([65, 130, 195, 650])
    p = F["p"]
    feed(F["ts"], p + random.choice([-0.5, 0.5]), F["v"], p - 0.5, p + 0.5)


for _ in range(3600):
    fake()


@app.get("/data")
def data():
    fake()  # remove with real data
    out, cvd = [], 0
    for i, b in enumerate(bars):
        cvd += delta(b)
        out.append(analyse(b, cvd, i == len(bars) - 1))
    for o, r in zip(out, rsi([b["c"] for b in bars])):
        o["rsi"] = r
    return {"bars": out, "ib": S["ib"], "profile": profile, "step": STEP}


PAGE = """<!doctype html><meta charset="utf-8"><title>Footprint</title>
<body style="margin:0;background:#0f1318;overflow:hidden"><canvas id="c"></canvas><script>
const cv=document.getElementById('c'),x=cv.getContext('2d'),W=118,H=17,G='#26a69a',R='#ef5350';
let D,off=0;
const k=v=>Math.abs(v)>=1000?(v/1000).toFixed(1)+'k':''+v;
function text(s,X,Y,col='#ddd',al='center'){x.fillStyle=col;x.textAlign=al;x.fillText(s,X,Y)}
function rect(X,Y,w,h,col){x.fillStyle=col;x.fillRect(X,Y,w,h)}
function draw(){
  if(!D)return;
  const w=cv.width=innerWidth,h=cv.height=innerHeight;x.font='11px monospace';
  const bottom=h-170,right=w-200,n=Math.max(1,Math.floor(right/W));
  off=Math.max(0,Math.min(off,D.bars.length-n));
  const end=D.bars.length-off,v=D.bars.slice(Math.max(0,end-n),end),st=D.step;
  const hi=Math.max(...v.map(b=>b.h)),lo=Math.min(...v.map(b=>b.l));
  const rows=Math.floor(hi/st)-Math.floor(lo/st)+1,rh=Math.min(H,(bottom-40)/rows);
  const top=Math.floor(hi/st)*st,Y=p=>30+((top-p)/st)*rh, mid=p=>Y(p-st/2)+rh/2;
  v.forEach((b,i)=>{
    const X=i*W,cx=X+W/2,max=Math.max(1,...b.cells.map(c=>Math.max(c[1],c[2])));
    rect(cx,mid(b.h),1,mid(b.l)-mid(b.h),'#888');
    rect(cx-3,mid(Math.max(b.o,b.c)),6,Math.max(2,mid(Math.min(b.o,b.c))-mid(Math.max(b.o,b.c))),b.c>=b.o?G:R);
    for(const [p,s,a,si,bi] of b.cells){
      const y=Y(p);
      rect(X+6,y,48,rh-1,si?'#d4a017':`rgba(239,83,80,${.1+.6*s/max})`);
      rect(X+64,y,48,rh-1,bi?'#d4a017':`rgba(38,166,154,${.1+.6*a/max})`);
      if(rh>=9){text(k(s),X+30,y+rh-4);text(k(a),X+88,y+rh-4)}
      if(p===b.poc){x.strokeStyle='#b388ff';x.strokeRect(X+5,y,108,rh-1)}
    }
    b.note.forEach((t,j)=>text(t,cx,t[0]=='B'?mid(b.h)-10:mid(b.l)+16,'#ffd54f'));
    text(new Date(b.t*1000).toLocaleTimeString('en-IN',{timeZone:'Asia/Kolkata',hour:'2-digit',minute:'2-digit'}),cx,h-155,'#999');
    text('Vol '+k(b.vol),cx,h-138);
    rect(X+4,h-130,W-8,18,b.delta>=0?'#1b5e55':'#7f2a2a');text('Δ '+k(b.delta),cx,h-117);
    text('CVD '+k(b.cvd),cx,h-98,b.cvd>=0?G:R);
  });
  const line=(p,col,label)=>{if(p<=hi+st&&p>=lo-st){rect(0,mid(p),right,1,col);text(label+' '+p.toFixed(0),right-4,mid(p)-3,col,'right')}};
  if(D.ib){line(D.ib[0],'#fff','IBH');line(D.ib[1],'#fff','IBL')}
  x.strokeStyle='#ffb300';x.beginPath();v.forEach((b,i)=>x.lineTo(i*W+W/2,mid(b.vwap)));x.stroke();
  const pr=Object.entries(D.profile).map(([p,q])=>[+p,q]),pm=Math.max(...pr.map(e=>e[1]));
  const poc=pr.find(e=>e[1]===pm)[0];line(poc,'#b388ff','Day POC');
  for(const [p,q] of pr) if(p>=lo-st&&p<=hi) rect(w-190,Y(p),130*q/pm,rh-1,p===poc?'#b388ff':'#3d5a80');
  for(let p=top;p>=lo-st;p-=st*Math.ceil(14/rh)) text(p,w-4,Y(p)+rh-3,'#999','right');
  rect(0,h-85,right,1,'#333');text('RSI',4,h-72,'#999','left');
  x.strokeStyle='#eee';x.beginPath();let on=false;
  v.forEach((b,i)=>{if(b.rsi==null)return;const y=h-5-b.rsi*.75;on?x.lineTo(i*W+W/2,y):x.moveTo(i*W+W/2,y);on=true;text(b.rsi.toFixed(0),i*W+W/2,y-4,'#999')});x.stroke();
}
addEventListener('wheel',e=>{off=Math.max(0,off+(e.deltaY<0?1:-1));draw()});addEventListener('resize',draw);
async function tick(){try{D=await(await fetch('/data')).json();draw()}finally{setTimeout(tick,1000)}}
tick();
</script>"""


@app.get("/", response_class=HTMLResponse)
def home():
    return PAGE


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8001)
