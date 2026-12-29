"""python terminal.py  ->  http://127.0.0.1:8080  (all screens in one place)"""
import threading

import uvicorn
from fastapi import FastAPI
from fastapi.responses import HTMLResponse

import dashboard
import footprint
import market_sentiment

SCREENS = [("Chart", dashboard.app, 8000), ("Footprint", footprint.app, 8001),
           ("Mood", market_sentiment.app, 8002)]
home = FastAPI()


@home.get("/", response_class=HTMLResponse)
def page():
    tabs = "".join(f'<button onclick="show({port})">{name}</button>' for name, _, port in SCREENS)
    return f"""<!doctype html><meta charset="utf-8"><title>My terminal</title>
<body style="margin:0;background:#111;height:100vh;display:flex;flex-direction:column">
<div>{tabs}</div><iframe id="f" style="flex:1;border:0"></iframe>
<script>const show=p=>document.getElementById('f').src='http://127.0.0.1:'+p;show(8000)</script>"""


if __name__ == "__main__":
    for _, app, port in SCREENS:
        threading.Thread(target=uvicorn.run, args=(app,),
                         kwargs={"host": "127.0.0.1", "port": port}, daemon=True).start()
    print("Open http://127.0.0.1:8080")
    uvicorn.run(home, host="127.0.0.1", port=8080)
