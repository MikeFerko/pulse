# Pulse

Apple Health data visualization app. Upload a JSON export from [Health Auto Export](https://apps.apple.com/app/health-auto-export-json-csv/id1115567069) and explore your heart rate, sleep, weight, and workouts — styled with the Claude design system.

## Setup

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Data

Export your Apple Health data using **Health Auto Export** on iPhone, then upload the JSON file in the app. The app falls back to sample data if no file is uploaded.
