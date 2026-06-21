"""Humsafar — FastAPI server replacing Gradio.

Endpoints
---------
GET  /                  → serves static/index.html
GET  /images/{file}     → serves destination photos from downloaded_images/
POST /api/match         → run_match(), returns JSON candidate list
POST /api/plan          → run_plan(), streams progress via SSE
"""

import json
import os
import sys
import threading

import uvicorn
import urllib.parse
from fastapi import FastAPI, Request, Response
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

# ---------------------------------------------------------------------------
# Path setup — allow  python server.py  from repo root or humsafar/
# ---------------------------------------------------------------------------
_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

from src.pipeline import run_match, run_plan  # noqa: E402

# ---------------------------------------------------------------------------
# Image map — destination name → filename in downloaded_images/
# ---------------------------------------------------------------------------
_IMAGE_MAP = {
    "Hunza Valley": "Hunza Valley.jpg",
    "Skardu Valley": "Skardu Valley.jpg",
    "Swat Valley (Kalam)": "Swat Valley (Kalam).jpg",
    "Naran Kaghan Valley": "Naran Kaghan Valley.jpg",
    "Kumrat Valley": "Kumrat Valley.jpg",
    "Gorakh Hill Station": "Gorakh Hill Station.jpg",
    "Margalla Hills & Islamabad": "Margalla Hills & Islamabad.jpg",
    "Chitral & Kalash Valley": "Chitral & Kalash Valley.jfif",
    "Murree & Galyat": "Murree & Galyat.jfif",
    "Hingol National Park": "Hingol National Park.jfif",
    "Lahore Walled City": "Lahore Walled City.jpg",
    "Mohenjo-daro": "Mohenjo-daro.jpg",
    "Ormara Beach": "Ormara Beach.jpg",
    "Gwadar Port & Hammerhead Beach": "Hammerhead Beach.jpg",
    "Fairy Meadows": "Fairy Meadows.jpg",
}

_IMG_DIR = os.path.join(_HERE, "downloaded_images")
_STATIC_DIR = os.path.join(_HERE, "static")

app = FastAPI(title="Humsafar API")

# Serve static assets (JS, CSS, etc.)
app.mount("/static", StaticFiles(directory=_STATIC_DIR), name="static")
# Serve destination photos with smart fallback mapping to avoid 404s
@app.get("/images/{filename}")
def serve_image(filename: str):
    filename = urllib.parse.unquote(filename)
    
    # 1) Try exact match in downloaded_images
    path = os.path.join(_IMG_DIR, filename)
    if os.path.exists(path) and os.path.isfile(path):
        return FileResponse(path)
        
    # 2) Try removing extension and checking _IMAGE_MAP
    name, ext = os.path.splitext(filename)
    mapped = _IMAGE_MAP.get(name)
    if mapped:
        path = os.path.join(_IMG_DIR, mapped)
        if os.path.exists(path) and os.path.isfile(path):
            return FileResponse(path)
            
    # 3) Try case-insensitive matching in downloaded_images
    filename_lower = filename.lower()
    for f in os.listdir(_IMG_DIR):
        if f.lower() == filename_lower:
            return FileResponse(os.path.join(_IMG_DIR, f))
            
    # 4) Try name case-insensitive matching in _IMAGE_MAP
    for k, mapped in _IMAGE_MAP.items():
        if k.lower() == name.lower():
            path = os.path.join(_IMG_DIR, mapped)
            if os.path.exists(path) and os.path.isfile(path):
                return FileResponse(path)
                
    # 5) Try to find a file that starts with or matches the name
    for f in os.listdir(_IMG_DIR):
        f_name, f_ext = os.path.splitext(f)
        if f_name.lower().startswith(name.lower()) or name.lower().startswith(f_name.lower()):
            return FileResponse(os.path.join(_IMG_DIR, f))
            
    return Response(status_code=404)


@app.get("/")
def index():
    return FileResponse(os.path.join(_STATIC_DIR, "index.html"))


@app.post("/api/match")
async def api_match(request: Request):
    body = await request.json()
    try:
        candidates = run_match(body)
    except Exception as exc:  # noqa: BLE001
        return JSONResponse({"error": str(exc)}, status_code=500)

    # Attach image URL so the browser can load photos directly.
    for c in candidates:
        fname = _IMAGE_MAP.get(c.get("name", ""))
        c["image_url"] = f"/images/{fname}" if fname else None

    return JSONResponse(candidates)


@app.post("/api/plan")
async def api_plan(request: Request):
    """Stream plan-building progress as Server-Sent Events."""
    body = await request.json()
    destination = body.get("destination", "")
    user_input = body.get("user_input", {})

    # Run the blocking plan call in a background thread so we can send status
    # messages before it finishes, then stream the result back.
    result_holder: dict = {}
    error_holder: dict = {}

    def _run():
        try:
            result_holder["plan"] = run_plan(destination, user_input)
        except Exception as exc:  # noqa: BLE001
            error_holder["error"] = str(exc)

    def event_stream():
        yield f"data: {json.dumps({'type': 'status', 'step': 1, 'message': 'Step 1 / 3 — Classifying your trip preferences...'})}\n\n"

        t = threading.Thread(target=_run, daemon=True)
        t.start()

        # While the thread is running, yield a "working" ping every second
        # so the connection stays alive and the browser can show step 2.
        import time
        sent_step2 = False
        while t.is_alive():
            if not sent_step2:
                yield f"data: {json.dumps({'type': 'status', 'step': 2, 'message': f'Step 2 / 3 — Writing your itinerary for {destination}... (this takes ~20-40 s)'})}\n\n"
                sent_step2 = True
            time.sleep(0.5)

        t.join()

        if error_holder:
            yield f"data: {json.dumps({'type': 'error', 'message': error_holder['error']})}\n\n"
            return

        plan = result_holder.get("plan", {})
        if "error" in plan:
            yield f"data: {json.dumps({'type': 'error', 'message': plan['error']})}\n\n"
            return

        yield f"data: {json.dumps({'type': 'status', 'step': 3, 'message': 'Step 3 / 3 — Assembling your plan...'})}\n\n"
        yield f"data: {json.dumps({'type': 'plan', 'plan': plan})}\n\n"
        yield f"data: {json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


if __name__ == "__main__":
    uvicorn.run("server:app", host="127.0.0.1", port=8000, reload=False)
