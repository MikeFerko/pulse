"""
Webhook receiver for Health Auto Export.

Configure Health Auto Export on iPhone:
  URL:    http://<your-ip>:8765/data
  Method: POST
  Format: JSON

Run alongside Streamlit:
  python webhook.py
"""

import json
import os
import sys
from datetime import datetime
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route
import uvicorn

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
EXPORT_PATH = os.path.join(DATA_DIR, "export.json")
SECRET = os.environ.get("WEBHOOK_SECRET", "")


async def receive(request: Request):
    if SECRET and request.headers.get("X-Secret") != SECRET:
        return JSONResponse({"error": "unauthorized"}, status_code=401)

    try:
        payload = await request.json()
    except Exception:
        return JSONResponse({"error": "invalid JSON"}, status_code=400)

    os.makedirs(DATA_DIR, exist_ok=True)

    # Merge with existing data so incremental syncs accumulate
    existing = {}
    if os.path.exists(EXPORT_PATH):
        with open(EXPORT_PATH) as f:
            try:
                existing = json.load(f)
            except Exception:
                existing = {}

    for key, value in payload.items():
        if isinstance(value, list) and isinstance(existing.get(key), list):
            seen = {json.dumps(r, sort_keys=True) for r in existing[key]}
            existing[key] = existing[key] + [r for r in value if json.dumps(r, sort_keys=True) not in seen]
        else:
            existing[key] = value

    with open(EXPORT_PATH, "w") as f:
        json.dump(existing, f)

    print(f"[{datetime.now():%H:%M:%S}] received {sum(len(v) if isinstance(v, list) else 1 for v in payload.values())} records")
    return JSONResponse({"status": "ok"})


async def health(request: Request):
    return JSONResponse({"status": "ok"})


app = Starlette(routes=[
    Route("/data", receive, methods=["POST"]),
    Route("/health", health, methods=["GET"]),
])

if __name__ == "__main__":
    port = int(os.environ.get("WEBHOOK_PORT", 8765))
    print(f"Webhook listening on http://0.0.0.0:{port}/data")
    if SECRET:
        print(f"Secret header: X-Secret: {SECRET}")
    uvicorn.run(app, host="0.0.0.0", port=port)
