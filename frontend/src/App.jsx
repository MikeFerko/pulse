import React, { useState, useEffect } from 'react'
import { PulseAreaChart, PulseRangeChart, PulseBarChart, PulseDonut } from './components/Charts'
import './App.css'

const TABS = ['Activity', 'Heart', 'Nutrition', 'Mobility']

export default function App() {
  const [data, setData]       = useState(null)
  const [tab, setTab]         = useState('Activity')
  const [loading, setLoading] = useState(true)
  const [error, setError]     = useState(null)

  const load = () => {
    setLoading(true)
    fetch('/api/data')
      .then(r => r.json())
      .then(d => { setData(d); setLoading(false) })
      .catch(e => { setError(e.message); setLoading(false) })
  }

  useEffect(load, [])

  if (loading) return <div className="state-msg">Loading…</div>
  if (error)   return <div className="state-msg error">Could not reach API: {error}</div>

  const { summary, activity, heart, nutrition, mobility, synced_at } = data

  return (
    <div className="app">
      <header className="header">
        <div className="header-left">
          <h1>Pulse</h1>
          <p className="subtitle">Your Apple Health data, visualized.</p>
        </div>
        <div className="header-right">
          {synced_at && <span className="synced">Last synced {synced_at}</span>}
          <button className="refresh-btn" onClick={load}>Refresh</button>
        </div>
      </header>

      <div className="divider" />

      <div className="summary-grid">
        {[
          { key: 'steps',           label: 'Steps'        },
          { key: 'active_calories', label: 'Active Cal'   },
          { key: 'heart_rate',      label: 'Heart Rate'   },
          { key: 'distance',        label: 'Distance'     },
          { key: 'hrv',             label: 'HRV'          },
          { key: 'blood_oxygen',    label: 'Blood O₂'     },
        ].map(({ key, label }) => (
          <SummaryCard key={key} label={label} {...summary[key]} />
        ))}
      </div>

      <div className="divider" />

      <nav className="tabs">
        {TABS.map(t => (
          <button key={t} className={`tab ${tab === t ? 'active' : ''}`} onClick={() => setTab(t)}>
            {t}
          </button>
        ))}
      </nav>

      <div className="tab-content">
        {tab === 'Activity'  && <ActivityTab  data={activity} />}
        {tab === 'Heart'     && <HeartTab     data={heart} />}
        {tab === 'Nutrition' && <NutritionTab data={nutrition} />}
        {tab === 'Mobility'  && <MobilityTab  data={mobility} />}
      </div>
    </div>
  )
}

function SummaryCard({ label, value, unit, sub }) {
  return (
    <div className="summary-card">
      <div className="card-label">{label}</div>
      <div className="card-value">
        {value}
        {unit && <span className="card-unit">{unit}</span>}
      </div>
      {sub && <div className="card-sub">{sub}</div>}
    </div>
  )
}

function ChartCard({ title, children }) {
  return (
    <div className="chart-card">
      <h3 className="chart-title">{title}</h3>
      {children}
    </div>
  )
}

function Grid2({ children }) {
  return <div className="grid-2">{children}</div>
}

function ActivityTab({ data }) {
  return (
    <>
      <Grid2>
        <ChartCard title="Daily Steps">
          <PulseBarChart data={data.steps} color="var(--teal)" unit="steps" />
        </ChartCard>
        <ChartCard title="Active Calories">
          <PulseBarChart data={data.calories} color="var(--primary)" unit="kcal" />
        </ChartCard>
      </Grid2>
      <Grid2>
        <ChartCard title="Distance">
          <PulseBarChart data={data.distance} color="var(--green)" unit="mi" />
        </ChartCard>
        <ChartCard title="Stand Time">
          <PulseBarChart data={data.stand_time} color="var(--amber)" unit="min" />
        </ChartCard>
      </Grid2>
    </>
  )
}

function HeartTab({ data }) {
  return (
    <>
      <ChartCard title="Heart Rate">
        <PulseRangeChart data={data.heart_rate} color="var(--primary)" unit="bpm" />
      </ChartCard>
      <Grid2>
        <ChartCard title="Heart Rate Variability">
          <PulseAreaChart data={data.hrv} color="var(--teal)" unit="ms" />
        </ChartCard>
        <ChartCard title="Blood Oxygen">
          <PulseAreaChart data={data.blood_oxygen} color="var(--green)" unit="%" />
        </ChartCard>
      </Grid2>
      <Grid2>
        <ChartCard title="Resting Heart Rate">
          <PulseAreaChart data={data.resting_hr} color="var(--amber)" unit="bpm" />
        </ChartCard>
      </Grid2>
    </>
  )
}

function NutritionTab({ data }) {
  return (
    <>
      <Grid2>
        <ChartCard title="Macros">
          <PulseDonut data={data.macros} />
        </ChartCard>
        <ChartCard title="Dietary Calories">
          <PulseBarChart data={data.calories} color="var(--amber)" unit="kcal" />
        </ChartCard>
      </Grid2>
      <Grid2>
        <ChartCard title="Water Intake">
          <PulseBarChart data={data.water} color="var(--teal)" unit="fl oz" />
        </ChartCard>
        <ChartCard title="Sugar">
          <PulseBarChart data={data.sugar} color="var(--primary)" unit="g" />
        </ChartCard>
      </Grid2>
    </>
  )
}

function MobilityTab({ data }) {
  return (
    <>
      <Grid2>
        <ChartCard title="Walking Speed">
          <PulseAreaChart data={data.walking_speed} color="var(--teal)" unit="mi/hr" />
        </ChartCard>
        <ChartCard title="Step Length">
          <PulseAreaChart data={data.step_length} color="var(--primary)" unit="in" />
        </ChartCard>
      </Grid2>
      <Grid2>
        <ChartCard title="Double Support % (lower = better)">
          <PulseAreaChart data={data.double_support} color="var(--amber)" unit="%" />
        </ChartCard>
      </Grid2>
    </>
  )
}
