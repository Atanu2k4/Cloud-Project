import os
import time
from collections import deque

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import FileResponse

API_KEY = os.environ.get("API_KEY")
if not API_KEY:
    raise RuntimeError("API_KEY environment variable must be set")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = FastAPI(title="Network Visualizer")

state = {"nodes": [], "links": [], "received_at": None}
history = deque(maxlen=150)  # ~5 minutes at 2s intervals


@app.post("/api/update")
def update(payload: dict, x_api_key: str = Header(default="")):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="bad api key")
    now = time.time()
    state["nodes"] = payload.get("nodes", [])
    state["links"] = payload.get("links", [])
    state["received_at"] = now
    history.append({
        "t": now,
        "bps": {l["id"]: l.get("bps", 0) for l in state["links"]},
    })
    return {"ok": True}


@app.get("/api/state")
def get_state():
    age = None if state["received_at"] is None else time.time() - state["received_at"]
    return {"nodes": state["nodes"], "links": state["links"], "age": age}


@app.get("/api/history")
def get_history():
    return list(history)


@app.get("/")
def index():
    return FileResponse(os.path.join(BASE_DIR, "static", "index.html"))
