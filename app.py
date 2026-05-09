import streamlit as st
import json
import os
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime

# ── Design tokens from DESIGN.md ──────────────────────────────────────────────
CANVAS        = "#faf9f5"
SURFACE_CARD  = "#efe9de"
SURFACE_DARK  = "#181715"
INK           = "#141413"
BODY          = "#3d3d3a"
MUTED         = "#6c6a64"
ON_DARK       = "#faf9f5"
ON_DARK_SOFT  = "#a09d96"
PRIMARY       = "#cc785c"
ACCENT_TEAL   = "#5db8a6"
ACCENT_AMBER  = "#e8a55a"
SUCCESS       = "#5db872"
HAIRLINE      = "#e6dfd8"

st.set_page_config(page_title="Pulse", layout="wide", page_icon="♡")

st.markdown(f"""
<style>
  @import url('https://fonts.googleapis.com/css2?family=EB+Garamond:wght@400&family=Inter:wght@400;500&family=JetBrains+Mono&display=swap');

  html, body, [class*="css"] {{
    background-color: {CANVAS};
    color: {BODY};
    font-family: 'Inter', sans-serif;
  }}

  h1, h2, h3 {{
    font-family: 'EB Garamond', serif;
    font-weight: 400;
    color: {INK};
    letter-spacing: -0.5px;
  }}

  h1 {{ font-size: 48px; letter-spacing: -1px; line-height: 1.1; }}
  h2 {{ font-size: 36px; }}
  h3 {{ font-size: 28px; }}

  .metric-card {{
    background: {SURFACE_CARD};
    border-radius: 12px;
    padding: 24px;
    margin-bottom: 16px;
  }}

  .metric-label {{
    font-size: 12px;
    font-weight: 500;
    letter-spacing: 1.5px;
    text-transform: uppercase;
    color: {MUTED};
    margin-bottom: 4px;
  }}

  .metric-value {{
    font-family: 'EB Garamond', serif;
    font-size: 36px;
    color: {INK};
    letter-spacing: -0.5px;
  }}

  .metric-unit {{
    font-size: 14px;
    color: {MUTED};
    margin-left: 4px;
  }}

  .section-divider {{
    border: none;
    border-top: 1px solid {HAIRLINE};
    margin: 32px 0;
  }}

  .upload-hint {{
    background: {SURFACE_DARK};
    color: {ON_DARK_SOFT};
    border-radius: 12px;
    padding: 32px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 13px;
    line-height: 1.6;
  }}

  [data-testid="stFileUploader"] {{
    background: {CANVAS};
    border: 1px solid {HAIRLINE};
    border-radius: 8px;
    padding: 12px;
  }}
</style>
""", unsafe_allow_html=True)


def plotly_line(df, x, y, color, title):
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df[x], y=df[y],
        mode="lines",
        line=dict(color=color, width=2),
        fill="tozeroy",
        fillcolor=color.replace(")", ", 0.08)").replace("rgb", "rgba") if color.startswith("rgb") else color + "14",
    ))
    fig.update_layout(
        title=dict(text=title, font=dict(family="EB Garamond, serif", size=22, color=INK)),
        paper_bgcolor=CANVAS,
        plot_bgcolor=CANVAS,
        font=dict(family="Inter, sans-serif", color=BODY),
        xaxis=dict(showgrid=False, color=MUTED, linecolor=HAIRLINE),
        yaxis=dict(showgrid=True, gridcolor=HAIRLINE, color=MUTED, linecolor=HAIRLINE),
        margin=dict(l=0, r=0, t=40, b=0),
        height=260,
    )
    return fig


def parse_health_export(data: dict) -> dict:
    """Parse Health Auto Export JSON into tidy DataFrames."""
    result = {}

    # Heart rate
    hr = data.get("heartRate", data.get("heart_rate", []))
    if hr:
        df = pd.DataFrame(hr)
        df["date"] = pd.to_datetime(df.get("startDate", df.get("date", df.columns[0])))
        df["value"] = pd.to_numeric(df.get("value", df.get("qty", 0)), errors="coerce")
        result["heart_rate"] = df.sort_values("date")

    # Sleep
    sleep = data.get("sleepAnalysis", data.get("sleep", []))
    if sleep:
        df = pd.DataFrame(sleep)
        df["date"] = pd.to_datetime(df.get("startDate", df.get("date", df.columns[0])))
        df["hours"] = pd.to_numeric(df.get("value", df.get("qty", 0)), errors="coerce")
        result["sleep"] = df.sort_values("date")

    # Weight
    weight = data.get("bodyMass", data.get("weight", []))
    if weight:
        df = pd.DataFrame(weight)
        df["date"] = pd.to_datetime(df.get("startDate", df.get("date", df.columns[0])))
        df["value"] = pd.to_numeric(df.get("value", df.get("qty", 0)), errors="coerce")
        result["weight"] = df.sort_values("date")

    # Workouts
    workouts = data.get("workouts", [])
    if workouts:
        df = pd.DataFrame(workouts)
        df["date"] = pd.to_datetime(df.get("startDate", df.get("date", df.columns[0])))
        result["workouts"] = df.sort_values("date")

    return result


def sample_data() -> dict:
    import numpy as np
    np.random.seed(42)
    dates = pd.date_range("2026-01-01", periods=90, freq="D")
    return {
        "heart_rate": pd.DataFrame({"date": dates, "value": np.random.randint(58, 95, 90)}),
        "sleep": pd.DataFrame({"date": dates, "hours": np.clip(np.random.normal(7.2, 0.8, 90), 4, 10)}),
        "weight": pd.DataFrame({"date": dates, "value": 80 + np.cumsum(np.random.normal(0, 0.1, 90))}),
        "workouts": pd.DataFrame({
            "date": dates[::3],
            "activityType": ["Running", "Cycling", "Strength"] * 10,
            "duration": np.random.randint(20, 75, 30),
        }),
    }


# ── Header ─────────────────────────────────────────────────────────────────────
st.markdown("## Pulse")
st.markdown(f"<p style='color:{MUTED}; font-size:16px; margin-top:-12px;'>Your Apple Health data, visualized.</p>", unsafe_allow_html=True)
st.markdown("<hr class='section-divider'>", unsafe_allow_html=True)

# ── Data source ────────────────────────────────────────────────────────────────
uploaded = st.file_uploader("Upload Health Auto Export JSON", type=["json"])

using_sample = False
if uploaded:
    raw = json.load(uploaded)
    metrics = parse_health_export(raw)
else:
    metrics = sample_data()
    using_sample = True
    st.markdown(f"""
    <div class="upload-hint">
      # No file uploaded — showing sample data<br><br>
      Export your data from <strong style="color:{ON_DARK}">Health Auto Export</strong> on iPhone,<br>
      then upload the JSON file above.
    </div>
    """, unsafe_allow_html=True)
    st.markdown("")

# ── Summary metrics ────────────────────────────────────────────────────────────
col1, col2, col3, col4 = st.columns(4)

with col1:
    hr_df = metrics.get("heart_rate")
    avg_hr = int(hr_df["value"].mean()) if hr_df is not None and len(hr_df) else "—"
    st.markdown(f"""
    <div class="metric-card">
      <div class="metric-label">Avg Heart Rate</div>
      <div class="metric-value">{avg_hr}<span class="metric-unit">bpm</span></div>
    </div>""", unsafe_allow_html=True)

with col2:
    sleep_df = metrics.get("sleep")
    avg_sleep = f"{metrics['sleep']['hours'].mean():.1f}" if sleep_df is not None and len(sleep_df) else "—"
    st.markdown(f"""
    <div class="metric-card">
      <div class="metric-label">Avg Sleep</div>
      <div class="metric-value">{avg_sleep}<span class="metric-unit">hrs</span></div>
    </div>""", unsafe_allow_html=True)

with col3:
    w_df = metrics.get("weight")
    latest_weight = f"{w_df['value'].iloc[-1]:.1f}" if w_df is not None and len(w_df) else "—"
    st.markdown(f"""
    <div class="metric-card">
      <div class="metric-label">Weight</div>
      <div class="metric-value">{latest_weight}<span class="metric-unit">kg</span></div>
    </div>""", unsafe_allow_html=True)

with col4:
    wo_df = metrics.get("workouts")
    workout_count = len(wo_df) if wo_df is not None else "—"
    st.markdown(f"""
    <div class="metric-card">
      <div class="metric-label">Workouts</div>
      <div class="metric-value">{workout_count}<span class="metric-unit">sessions</span></div>
    </div>""", unsafe_allow_html=True)

st.markdown("<hr class='section-divider'>", unsafe_allow_html=True)

# ── Charts ─────────────────────────────────────────────────────────────────────
if metrics.get("heart_rate") is not None:
    st.plotly_chart(plotly_line(metrics["heart_rate"], "date", "value", PRIMARY, "Heart Rate"), use_container_width=True)

col_l, col_r = st.columns(2)

with col_l:
    if metrics.get("sleep") is not None:
        st.plotly_chart(plotly_line(metrics["sleep"], "date", "hours", ACCENT_TEAL, "Sleep"), use_container_width=True)

with col_r:
    if metrics.get("weight") is not None:
        st.plotly_chart(plotly_line(metrics["weight"], "date", "value", ACCENT_AMBER, "Weight"), use_container_width=True)

# ── Workouts table ─────────────────────────────────────────────────────────────
if metrics.get("workouts") is not None and len(metrics["workouts"]):
    st.markdown("<hr class='section-divider'>", unsafe_allow_html=True)
    st.markdown("### Workouts")
    wo = metrics["workouts"][["date", "activityType", "duration"]].copy()
    wo["date"] = wo["date"].dt.strftime("%b %d, %Y")
    wo.columns = ["Date", "Activity", "Duration (min)"]
    st.dataframe(wo, use_container_width=True, hide_index=True)
