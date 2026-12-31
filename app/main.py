"""Minimal local API for historical CSV preview and market profile."""
from __future__ import annotations
import os
from pathlib import Path
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
from core.data.csv_feed import DataValidationError, load_bars, quality_for
from core.market_profile.profile import profile_summary

app = FastAPI(title="Local Trading Workstation", version="0.1.0")
DEFAULT_CSV = Path(os.getenv("MARKET_DATA_CSV", "sample_data/nifty_sample.csv"))

@app.get("/", response_class=HTMLResponse)
def home():
    return """<!doctype html><html><head><meta charset='utf-8'><title>Trading Workstation</title>
<style>body{background:#101722;color:#e8eef7;font:15px system-ui;margin:40px}a{color:#72b7ff}.panel{background:#182434;padding:20px;border-radius:12px;max-width:760px}code{color:#a8d7ff}</style></head>
<body><div class='panel'><h1>Trading Workstation · Data Foundation</h1><p>Local-first development build.</p>
<p>API: <a href='/docs'>interactive API docs</a> · Health: <a href='/api/health'>/api/health</a></p>
<p>Current CSV: <code>""" + str(DEFAULT_CSV) + """</code></p>
<p>Profile preview: <a href='/api/profile'>/api/profile</a></p>
<p>Import your own file with <code>MARKET_DATA_CSV=path</code>, or use the sample dataset.</p></div></body></html>"""

@app.get("/api/health")
def health():
    return {"status": "ok", "app": "local-trading-workstation", "version": app.version}

@app.get("/api/profile")
def profile(csv_path: str | None = Query(default=None, description="Optional local CSV path")):
    path = Path(csv_path).expanduser() if csv_path else DEFAULT_CSV
    try:
        bars = load_bars(path)
        result = profile_summary(bars)
        result.update({"file": str(path), "bars": len(bars), "data_quality": quality_for(bars).value})
        return result
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"CSV not found: {path}")
    except (DataValidationError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc))
