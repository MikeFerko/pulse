<div align="center">

# Pulse

**Apple Health, beautifully visualized.**

Real-time health dashboard that syncs directly from your iPhone.

<br>

`React` &nbsp;·&nbsp; `Recharts` &nbsp;·&nbsp; `FastAPI` &nbsp;·&nbsp; `Python` &nbsp;·&nbsp; `Health Auto Export`

</div>

---

## Overview

Pulse connects to your iPhone via webhook and renders your Apple Health data as a clean, fast dashboard — no manual exports, no spreadsheets.

**Four views:**

| Tab | Metrics |
|-----|---------|
| 🏃 Activity | Steps, active calories, distance, stand time |
| ❤️ Heart | Heart rate (with min/max range), HRV, blood oxygen, resting HR |
| 🥗 Nutrition | Macros, dietary calories, water, sugar |
| 🚶 Mobility | Walking speed, step length, double support % |

---

## Setup

**1. Clone and install**

```bash
git clone https://github.com/MikeFerko/pulse.git && cd pulse

python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cd frontend && npm install && cd ..
```

**2. Run**

```bash
./run.sh
```

Open **http://localhost:5173**

| Service | Port | Role |
|---------|------|------|
| React (Vite) | 5173 | Frontend |
| FastAPI | 8000 | Data API |
| Webhook | 8765 | iPhone sync |

---

## iPhone Sync

1. Install **[Health Auto Export](https://apps.apple.com/app/health-auto-export-json-csv/id1119220233)** on iPhone
2. Get your machine's local IP — `ip addr show eth0 | grep "inet "`
3. In the app: **REST API → URL** → `http://<your-ip>:8765/data`, method `POST`

> **WSL2:** Forward the port first — run in PowerShell as Administrator:
> ```powershell
> netsh interface portproxy add v4tov4 listenport=8765 listenaddress=0.0.0.0 connectport=8765 connectaddress=<WSL2-IP>
> netsh advfirewall firewall add rule name="Pulse Webhook" dir=in action=allow protocol=TCP localport=8765
> ```
> Use your **Windows** IP in Health Auto Export, not the WSL2 IP.

**Optional — secure with a secret token:**
```bash
WEBHOOK_SECRET=your-secret ./run.sh
# Add header X-Secret: your-secret in Health Auto Export
```

---

## Project Layout

```
pulse/
├── api.py          # FastAPI — health data as JSON
├── parse.py        # Health Auto Export parser
├── webhook.py      # iPhone POST receiver
├── run.sh          # Start everything
├── requirements.txt
└── frontend/
    └── src/
        ├── App.jsx
        ├── App.css
        └── components/Charts.jsx
```

---

<div align="center">

Data stays local. Nothing leaves your machine.

</div>
