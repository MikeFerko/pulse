#!/bin/bash
# Start webhook receiver, FastAPI, and React dev server
trap "kill 0" EXIT

.venv/bin/python webhook.py &
.venv/bin/uvicorn api:app --reload --port 8000 &
cd frontend && npm run dev

wait
