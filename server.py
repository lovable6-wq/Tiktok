import os
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel
import main

app = FastAPI(title="TikTok Web")
JOBS = {}
CURRENT = {"job": None}


class StartReq(BaseModel):
    url: str
    target: int = 100
    concurrency: int = 100
    mode: str = "view"


class GenReq(BaseModel):
    amount: int = 100


class ProbeReq(BaseModel):
    url: str
    mode: str = "view"


@app.get("/", response_class=HTMLResponse)
def index():
    return Path("index.html").read_text(encoding="utf-8")


@app.get("/api/banner")
def api_banner():
    return {"banner": main.get_banner()}


@app.get("/api/info")
def api_info():
    return {
        "host": main.HOST,
        "endpoint": main.ENDPOINT,
        "builds": main.BUILDS,
        "mode": "unsigned-legacy",
    }


@app.post("/api/gen")
def api_gen(req: GenReq):
    try:
        devices = main.generate_devices(req.amount)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=400)
    return {"count": len(devices), "devices": devices}


@app.post("/api/probe")
def api_probe(req: ProbeReq):
    try:
        vid = main.resolve_video_id(req.url)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=400)
    delta = "play_delta" if req.mode == "view" else "share_delta"
    try:
        result = main.probe_request(vid, delta)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)
    return result


@app.post("/api/start")
def api_start(req: StartReq):
    if CURRENT["job"] and not CURRENT["job"].finished:
        return JSONResponse({"error": "job en curso"}, status_code=409)
    try:
        vid = main.resolve_video_id(req.url)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=400)

    workers = max(1, min(1000, req.concurrency))
    if req.mode == "view":
        target = max(1, req.target)
        delta = "play_delta"
    else:
        target = 10**9
        delta = "share_delta"

    job = main.start_job(vid, target, workers, delta)
    CURRENT["job"] = job
    JOBS[vid] = job
    return {"ok": True, "vid": vid}


@app.get("/api/status")
def api_status():
    job = CURRENT["job"]
    if not job:
        return {"active": False}
    snap = job.snapshot()
    snap["active"] = not job.finished
    return snap


@app.post("/api/stop")
def api_stop():
    job = CURRENT["job"]
    if job and not job.finished:
        job.stop.set()
        return {"ok": True}
    return {"ok": False}


@app.get("/api/health")
def health():
    return {"ok": True, "mode": "unsigned-legacy"}
