import os
from datetime import datetime
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from parse import load_metrics

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


def _series(df, cols=None):
    if df is None or df.empty:
        return []
    wanted = cols or ["date", "value"]
    available = [c for c in wanted if c in df.columns]
    out = df[available].copy()
    out["date"] = out["date"].dt.strftime("%Y-%m-%dT%H:%M:%S")
    return out.to_dict("records")


def _raw(m):
    if not m:
        return []
    return _series(m["df"], cols=["date", "value", "min_val", "max_val"])


def _daily(m):
    if not m:
        return []
    return _series(m["daily"])


def _latest(metrics, name):
    m = metrics.get(name)
    if not m or m["df"].empty:
        return None
    return float(m["df"]["value"].iloc[-1])


def _today(metrics, name):
    m = metrics.get(name)
    if not m or m["daily"].empty:
        return None
    return float(m["daily"]["value"].iloc[-1])


def _range(metrics, name):
    m = metrics.get(name)
    if not m or m["df"].empty:
        return ""
    df = m["df"]
    lo = float(df["min_val"].min()) if "min_val" in df.columns else float(df["value"].min())
    hi = float(df["max_val"].max()) if "max_val" in df.columns else float(df["value"].max())
    return f"{lo:.0f}–{hi:.0f}"


def fmt(val, dec=0):
    if val is None:
        return "—"
    return f"{val:,.{dec}f}"


@app.get("/api/data")
def get_data():
    metrics, mtime = load_metrics()
    synced_at = datetime.fromtimestamp(mtime).strftime("%b %d %Y, %H:%M") if mtime else None

    macros = []
    for name, label in [("protein", "Protein"), ("carbohydrates", "Carbs"), ("total_fat", "Fat")]:
        m = metrics.get(name)
        if m and not m["daily"].empty:
            macros.append({"name": label, "value": round(float(m["daily"]["value"].iloc[-1]), 1)})

    return {
        "synced_at": synced_at,
        "summary": {
            "steps":           {"value": fmt(_today(metrics, "step_count")),              "unit": "",    "sub": "today"},
            "active_calories": {"value": fmt(_today(metrics, "active_energy")),            "unit": "kcal","sub": "today"},
            "heart_rate":      {"value": fmt(_latest(metrics, "heart_rate")),              "unit": "bpm", "sub": _range(metrics, "heart_rate")},
            "distance":        {"value": fmt(_today(metrics, "walking_running_distance"), dec=1), "unit": "mi", "sub": "today"},
            "hrv":             {"value": fmt(_latest(metrics, "heart_rate_variability")),  "unit": "ms",  "sub": "latest"},
            "blood_oxygen":    {"value": fmt(_latest(metrics, "blood_oxygen_saturation")), "unit": "%",   "sub": "latest"},
        },
        "activity": {
            "steps":      _daily(metrics.get("step_count")),
            "calories":   _daily(metrics.get("active_energy")),
            "distance":   _daily(metrics.get("walking_running_distance")),
            "stand_time": _daily(metrics.get("apple_stand_time")),
        },
        "heart": {
            "heart_rate":  _raw(metrics.get("heart_rate")),
            "hrv":         _raw(metrics.get("heart_rate_variability")),
            "blood_oxygen":_raw(metrics.get("blood_oxygen_saturation")),
            "resting_hr":  _daily(metrics.get("resting_heart_rate")),
        },
        "nutrition": {
            "macros":   macros,
            "calories": _daily(metrics.get("dietary_energy")),
            "water":    _daily(metrics.get("dietary_water")),
            "sugar":    _daily(metrics.get("dietary_sugar")),
        },
        "mobility": {
            "walking_speed":  _raw(metrics.get("walking_speed")),
            "step_length":    _raw(metrics.get("walking_step_length")),
            "double_support": _raw(metrics.get("walking_double_support_percentage")),
        },
    }


# Serve React build in production
FRONTEND_BUILD = os.path.join(os.path.dirname(__file__), "frontend", "dist")
if os.path.exists(FRONTEND_BUILD):
    app.mount("/assets", StaticFiles(directory=os.path.join(FRONTEND_BUILD, "assets")), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        return FileResponse(os.path.join(FRONTEND_BUILD, "index.html"))
