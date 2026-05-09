import json
import os
import pandas as pd

DATA_PATH = os.path.join(os.path.dirname(__file__), "data", "export.json")

SUM_METRICS = {
    "step_count", "active_energy", "basal_energy_burned", "flights_climbed",
    "walking_running_distance", "apple_stand_time", "apple_exercise_time",
    "dietary_energy", "protein", "carbohydrates", "total_fat", "fiber",
    "dietary_sugar", "dietary_water", "caffeine", "sodium", "potassium",
}


def _parse_dates(series):
    return pd.to_datetime(series.astype(str).str[:19])


def _to_daily(df, agg="mean"):
    tmp = df.copy()
    tmp["_day"] = tmp["date"].dt.date
    grouped = tmp.groupby("_day")["value"]
    daily = (grouped.sum() if agg == "sum" else grouped.mean()).reset_index()
    daily.columns = ["date", "value"]
    daily["date"] = pd.to_datetime(daily["date"])
    return daily


def parse_raw(data: dict) -> dict:
    result = {}

    if "data" in data and isinstance(data["data"], dict) and "metrics" in data["data"]:
        for m in data["data"]["metrics"]:
            name = m["name"]
            units = m.get("units", "")
            records = m.get("data", [])
            if not records:
                continue
            df = pd.DataFrame(records)
            if "date" not in df.columns:
                continue
            df["date"] = _parse_dates(df["date"])
            if "Avg" in df.columns:
                df["value"]   = pd.to_numeric(df["Avg"], errors="coerce")
                df["min_val"] = pd.to_numeric(df.get("Min", df["Avg"]), errors="coerce")
                df["max_val"] = pd.to_numeric(df.get("Max", df["Avg"]), errors="coerce")
            elif "qty" in df.columns:
                df["value"] = pd.to_numeric(df["qty"], errors="coerce")
            else:
                continue
            df = df.dropna(subset=["value"]).sort_values("date")
            agg = "sum" if name in SUM_METRICS else "mean"
            result[name] = {"df": df, "daily": _to_daily(df, agg), "units": units}

    return result


def load_metrics():
    if os.path.exists(DATA_PATH):
        with open(DATA_PATH) as f:
            return parse_raw(json.load(f)), os.path.getmtime(DATA_PATH)
    return {}, None
