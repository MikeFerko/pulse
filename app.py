import streamlit as st
import json
import os
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime

# ── Design tokens ──────────────────────────────────────────────────────────────
CANVAS       = "#faf9f5"
SURFACE_CARD = "#efe9de"
SURFACE_DARK = "#181715"
INK          = "#141413"
BODY         = "#3d3d3a"
MUTED        = "#6c6a64"
ON_DARK      = "#faf9f5"
ON_DARK_SOFT = "#a09d96"
PRIMARY      = "#cc785c"
TEAL         = "#5db8a6"
AMBER        = "#e8a55a"
GREEN        = "#5db872"
HAIRLINE     = "#e6dfd8"

st.set_page_config(page_title="Pulse", layout="wide", page_icon="♡")

st.markdown(f"""
<style>
  @import url('https://fonts.googleapis.com/css2?family=EB+Garamond:wght@400&family=Inter:wght@400;500&family=JetBrains+Mono&display=swap');
  html, body, [class*="css"] {{ background-color:{CANVAS}; color:{BODY}; font-family:'Inter',sans-serif; }}
  h1,h2,h3 {{ font-family:'EB Garamond',serif; font-weight:400; color:{INK}; letter-spacing:-0.5px; }}
  h1 {{ font-size:48px; letter-spacing:-1px; line-height:1.1; }}
  .metric-card {{ background:{SURFACE_CARD}; border-radius:12px; padding:20px 24px; margin-bottom:16px; }}
  .metric-label {{ font-size:11px; font-weight:500; letter-spacing:1.5px; text-transform:uppercase; color:{MUTED}; margin-bottom:4px; }}
  .metric-value {{ font-family:'EB Garamond',serif; font-size:34px; color:{INK}; letter-spacing:-0.5px; line-height:1.1; }}
  .metric-unit {{ font-size:13px; color:{MUTED}; margin-left:3px; }}
  .metric-sub {{ font-size:12px; color:{MUTED}; margin-top:4px; }}
  .section-divider {{ border:none; border-top:1px solid {HAIRLINE}; margin:28px 0; }}
  .upload-hint {{ background:{SURFACE_DARK}; color:{ON_DARK_SOFT}; border-radius:12px; padding:32px;
                  font-family:'JetBrains Mono',monospace; font-size:13px; line-height:1.6; }}
  [data-testid="stFileUploader"] {{ background:{CANVAS}; border:1px solid {HAIRLINE}; border-radius:8px; padding:12px; }}
  [data-testid="stTabs"] button {{ font-family:'Inter',sans-serif; font-size:14px; }}
</style>
""", unsafe_allow_html=True)


# ── Chart helpers ──────────────────────────────────────────────────────────────
def hex_to_rgba(color, alpha=0.08):
    c = color.lstrip("#")
    r, g, b = int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)
    return f"rgba({r},{g},{b},{alpha})"


def _base_layout(title):
    return dict(
        title=dict(text=title, font=dict(family="EB Garamond, serif", size=20, color=INK)),
        paper_bgcolor=CANVAS, plot_bgcolor=CANVAS,
        font=dict(family="Inter, sans-serif", color=BODY),
        xaxis=dict(showgrid=False, color=MUTED, linecolor=HAIRLINE),
        yaxis=dict(showgrid=True, gridcolor=HAIRLINE, color=MUTED, linecolor=HAIRLINE, zeroline=False),
        margin=dict(l=0, r=0, t=44, b=0),
        height=260,
        showlegend=False,
    )


def line_chart(df, x, y, color, title, y_min=None, y_max=None):
    fig = go.Figure()
    if y_min and y_max and y_min in df.columns and y_max in df.columns:
        fig.add_trace(go.Scatter(
            x=list(df[x]) + list(df[x])[::-1],
            y=list(df[y_max]) + list(df[y_min])[::-1],
            fill="toself", fillcolor=hex_to_rgba(color, 0.15),
            line=dict(color="rgba(0,0,0,0)"), hoverinfo="skip",
        ))
    fig.add_trace(go.Scatter(
        x=df[x], y=df[y], mode="lines",
        line=dict(color=color, width=2),
        fill="tozeroy" if not y_min else None,
        fillcolor=hex_to_rgba(color) if not y_min else None,
    ))
    fig.update_layout(**_base_layout(title))
    return fig


def bar_chart(df, x, y, color, title):
    fig = go.Figure(go.Bar(
        x=df[x], y=df[y],
        marker_color=color, marker_line_width=0,
    ))
    fig.update_layout(**_base_layout(title), bargap=0.25)
    return fig


def donut_chart(labels, values, colors, title):
    fig = go.Figure(go.Pie(
        labels=labels, values=values, hole=0.58,
        marker=dict(colors=colors, line=dict(color=CANVAS, width=3)),
        textinfo="label+percent",
        textfont=dict(family="Inter, sans-serif", size=12),
    ))
    fig.update_layout(
        title=dict(text=title, font=dict(family="EB Garamond, serif", size=20, color=INK)),
        paper_bgcolor=CANVAS, margin=dict(l=0, r=0, t=44, b=0), height=260, showlegend=False,
    )
    return fig


def card(label, value, unit="", sub=""):
    sub_html = f'<div class="metric-sub">{sub}</div>' if sub else ""
    return f"""<div class="metric-card">
      <div class="metric-label">{label}</div>
      <div class="metric-value">{value}<span class="metric-unit">{unit}</span></div>
      {sub_html}
    </div>"""


# ── Parsing ────────────────────────────────────────────────────────────────────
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


def parse_health_export(data: dict) -> dict:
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
    else:
        # Legacy manual-upload format
        mapping = [
            ("heartRate",     "heart_rate",   "value", "bpm"),
            ("heart_rate",    "heart_rate",   "value", "bpm"),
            ("sleepAnalysis", "sleep_analysis","qty",  "hr"),
            ("bodyMass",      "body_mass",    "qty",   "kg"),
        ]
        for key, name, val_field, units in mapping:
            if key in data and name not in result:
                records = data[key]
                if not records:
                    continue
                df = pd.DataFrame(records)
                df["date"] = _parse_dates(df.get("startDate", df.get("date", df.columns[0])))
                df["value"] = pd.to_numeric(df.get(val_field, df.get("qty", 0)), errors="coerce")
                df = df.dropna(subset=["value"]).sort_values("date")
                agg = "sum" if name in SUM_METRICS else "mean"
                result[name] = {"df": df, "daily": _to_daily(df, agg), "units": units}

    return result


def sample_data() -> dict:
    import numpy as np
    np.random.seed(42)
    dates = pd.date_range("2026-01-01", periods=90, freq="D")

    def make(values, units, agg="mean"):
        df = pd.DataFrame({"date": dates, "value": values.astype(float)})
        return {"df": df, "daily": _to_daily(df, agg), "units": units}

    rng = np.random
    hr_df = pd.DataFrame({
        "date": dates,
        "value": rng.randint(65, 88, 90).astype(float),
        "min_val": rng.randint(52, 65, 90).astype(float),
        "max_val": rng.randint(88, 115, 90).astype(float),
    })
    return {
        "heart_rate":              {"df": hr_df, "daily": _to_daily(hr_df), "units": "bpm"},
        "resting_heart_rate":      make(rng.randint(52, 65, 90), "bpm"),
        "heart_rate_variability":  make(rng.uniform(28, 68, 90), "ms"),
        "blood_oxygen_saturation": make(rng.uniform(96, 100, 90), "%"),
        "step_count":              make(rng.randint(3000, 13000, 90), "steps", "sum"),
        "active_energy":           make(rng.randint(180, 620, 90), "kcal", "sum"),
        "walking_running_distance":make(rng.uniform(1.2, 6.5, 90), "mi", "sum"),
        "apple_stand_time":        make(rng.randint(20, 120, 90), "min", "sum"),
        "dietary_energy":          make(rng.randint(1400, 2800, 90), "kcal", "sum"),
        "protein":                 make(rng.uniform(60, 160, 90), "g", "sum"),
        "carbohydrates":           make(rng.uniform(100, 320, 90), "g", "sum"),
        "total_fat":               make(rng.uniform(40, 110, 90), "g", "sum"),
        "dietary_water":           make(rng.uniform(40, 100, 90), "fl oz", "sum"),
        "body_mass":               make(80 + np.cumsum(rng.normal(0, 0.12, 90)), "kg"),
        "walking_speed":           make(rng.uniform(2.4, 3.9, 90), "mi/hr"),
        "walking_step_length":     make(rng.uniform(24, 32, 90), "in"),
        "walking_double_support_percentage": make(rng.uniform(24, 30, 90), "%"),
    }


# ── Data loading ───────────────────────────────────────────────────────────────
AUTO_LOAD_PATHS = [
    os.path.join(os.path.dirname(__file__), "data", "export.json"),
    os.path.join(os.path.dirname(__file__), "export.json"),
]
auto_file = next((p for p in AUTO_LOAD_PATHS if os.path.exists(p)), None)

st.markdown("## Pulse")
st.markdown(f"<p style='color:{MUTED};font-size:16px;margin-top:-12px;'>Your Apple Health data, visualized.</p>",
            unsafe_allow_html=True)
st.markdown("<hr class='section-divider'>", unsafe_allow_html=True)

using_sample = False
if auto_file:
    with open(auto_file) as f:
        metrics = parse_health_export(json.load(f))
    mtime = datetime.fromtimestamp(os.path.getmtime(auto_file)).strftime("%b %d %Y, %H:%M")
    c_info, c_btn = st.columns([8, 1])
    with c_info:
        st.markdown(f"<p style='color:{MUTED};font-size:13px;'>Last synced {mtime}</p>", unsafe_allow_html=True)
    with c_btn:
        if st.button("Refresh"):
            st.rerun()
else:
    uploaded = st.file_uploader("Upload Health Auto Export JSON", type=["json"])
    if uploaded:
        metrics = parse_health_export(json.load(uploaded))
    else:
        metrics = sample_data()
        using_sample = True
        st.markdown(f"""<div class="upload-hint">
          No file found — showing sample data<br><br>
          Drop <strong style="color:{ON_DARK}">export.json</strong> into the project folder to auto-load,
          or upload a Health Auto Export JSON file above.
        </div>""", unsafe_allow_html=True)
        st.markdown("")


# ── Accessors ──────────────────────────────────────────────────────────────────
def get_raw(name):
    m = metrics.get(name)
    return m["df"] if m else None

def get_daily(name):
    m = metrics.get(name)
    return m["daily"] if m else None

def latest_val(name, fmt=".0f"):
    m = metrics.get(name)
    if not m or m["df"].empty:
        return "—"
    return f"{m['df']['value'].iloc[-1]:{fmt}}"

def today_sum(name, fmt=".0f"):
    m = metrics.get(name)
    if not m or m["daily"].empty:
        return "—"
    return f"{m['daily']['value'].iloc[-1]:{fmt}}"

def range_str(name, fmt=".0f"):
    df = get_raw(name)
    if df is None or df.empty:
        return ""
    lo = df["min_val"].min() if "min_val" in df.columns else df["value"].min()
    hi = df["max_val"].max() if "max_val" in df.columns else df["value"].max()
    return f"{lo:{fmt}}–{hi:{fmt}}"


# ── Summary cards ──────────────────────────────────────────────────────────────
c1, c2, c3, c4, c5, c6 = st.columns(6)
with c1:
    st.markdown(card("Steps", today_sum("step_count"), "", "today"), unsafe_allow_html=True)
with c2:
    st.markdown(card("Active Cal", today_sum("active_energy"), "kcal", "today"), unsafe_allow_html=True)
with c3:
    st.markdown(card("Heart Rate", latest_val("heart_rate"), "bpm", range_str("heart_rate")), unsafe_allow_html=True)
with c4:
    st.markdown(card("Distance", today_sum("walking_running_distance", ".1f"), "mi", "today"), unsafe_allow_html=True)
with c5:
    st.markdown(card("HRV", latest_val("heart_rate_variability"), "ms", "latest"), unsafe_allow_html=True)
with c6:
    st.markdown(card("Blood O₂", latest_val("blood_oxygen_saturation"), "%", "latest"), unsafe_allow_html=True)

st.markdown("<hr class='section-divider'>", unsafe_allow_html=True)

# ── Tabs ───────────────────────────────────────────────────────────────────────
tab_act, tab_heart, tab_nutrition, tab_mobility = st.tabs(["Activity", "Heart", "Nutrition", "Mobility"])

# Activity ─────────────────────────────────────────────────────────────────────
with tab_act:
    cl, cr = st.columns(2)
    with cl:
        df = get_daily("step_count")
        if df is not None:
            st.plotly_chart(bar_chart(df, "date", "value", TEAL, "Daily Steps"), width="stretch")
    with cr:
        df = get_daily("active_energy")
        if df is not None:
            st.plotly_chart(bar_chart(df, "date", "value", PRIMARY, "Active Calories (kcal)"), width="stretch")

    cl, cr = st.columns(2)
    with cl:
        df = get_daily("walking_running_distance")
        if df is not None:
            st.plotly_chart(bar_chart(df, "date", "value", GREEN, "Distance (mi)"), width="stretch")
    with cr:
        df = get_daily("apple_stand_time")
        if df is not None:
            st.plotly_chart(bar_chart(df, "date", "value", AMBER, "Stand Time (min)"), width="stretch")

# Heart ────────────────────────────────────────────────────────────────────────
with tab_heart:
    df = get_raw("heart_rate")
    if df is not None:
        st.plotly_chart(
            line_chart(df, "date", "value", PRIMARY, "Heart Rate (bpm)",
                       y_min="min_val", y_max="max_val"),
            width="stretch"
        )

    cl, cr = st.columns(2)
    with cl:
        df = get_raw("heart_rate_variability")
        if df is not None:
            st.plotly_chart(line_chart(df, "date", "value", TEAL, "Heart Rate Variability (ms)"), width="stretch")
    with cr:
        df = get_raw("blood_oxygen_saturation")
        if df is not None:
            st.plotly_chart(line_chart(df, "date", "value", GREEN, "Blood Oxygen (%)"), width="stretch")

    cl, cr = st.columns(2)
    with cl:
        df = get_daily("resting_heart_rate")
        if df is not None:
            st.plotly_chart(line_chart(df, "date", "value", AMBER, "Resting Heart Rate (bpm)"), width="stretch")
    with cr:
        df = get_raw("physical_effort")
        if df is not None:
            st.plotly_chart(line_chart(df, "date", "value", PRIMARY, "Physical Effort"), width="stretch")

# Nutrition ────────────────────────────────────────────────────────────────────
with tab_nutrition:
    macro_labels, macro_vals, macro_colors = [], [], []
    for name, label, color in [
        ("protein", "Protein", PRIMARY),
        ("carbohydrates", "Carbs", AMBER),
        ("total_fat", "Fat", TEAL),
    ]:
        m = metrics.get(name)
        if m and not m["daily"].empty:
            macro_labels.append(label)
            macro_vals.append(float(m["daily"]["value"].iloc[-1]))
            macro_colors.append(color)

    cl, cr = st.columns(2)
    with cl:
        if macro_vals:
            st.plotly_chart(donut_chart(macro_labels, macro_vals, macro_colors, "Macros (g)"), width="stretch")
    with cr:
        df = get_daily("dietary_energy")
        if df is not None:
            st.plotly_chart(bar_chart(df, "date", "value", AMBER, "Dietary Calories (kcal)"), width="stretch")

    cl, cr = st.columns(2)
    with cl:
        df = get_daily("dietary_water")
        if df is not None:
            st.plotly_chart(bar_chart(df, "date", "value", TEAL, "Water (fl oz)"), width="stretch")
    with cr:
        df = get_daily("dietary_sugar")
        if df is not None:
            st.plotly_chart(bar_chart(df, "date", "value", PRIMARY, "Sugar (g)"), width="stretch")

# Mobility ─────────────────────────────────────────────────────────────────────
with tab_mobility:
    cl, cr = st.columns(2)
    with cl:
        df = get_raw("walking_speed")
        if df is not None:
            st.plotly_chart(line_chart(df, "date", "value", TEAL, "Walking Speed (mi/hr)"), width="stretch")
    with cr:
        df = get_raw("walking_step_length")
        if df is not None:
            st.plotly_chart(line_chart(df, "date", "value", PRIMARY, "Step Length (in)"), width="stretch")

    cl, cr = st.columns(2)
    with cl:
        df = get_raw("walking_double_support_percentage")
        if df is not None:
            st.plotly_chart(line_chart(df, "date", "value", AMBER, "Double Support % (lower = better)"), width="stretch")
    with cr:
        df = get_raw("stair_speed_down")
        if df is not None:
            st.plotly_chart(line_chart(df, "date", "value", GREEN, "Stair Speed Down (ft/s)"), width="stretch")
