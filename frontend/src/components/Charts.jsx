import React from 'react'
import {
  ResponsiveContainer, AreaChart, Area, LineChart, Line,
  BarChart, Bar, ComposedChart, XAxis, YAxis, Tooltip,
  PieChart, Pie, Cell,
} from 'recharts'

const CANVAS = '#faf9f5'
const MUTED  = '#6c6a64'
const HAIR   = '#e6dfd8'

function fmtDate(str) {
  if (!str) return ''
  const d = new Date(str)
  const now = new Date()
  if (d.toDateString() === now.toDateString()) {
    return d.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' })
  }
  return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
}

const axisStyle = { fontSize: 11, fill: MUTED }
const axisProps = {
  tick: axisStyle,
  axisLine: false,
  tickLine: false,
}

const CustomTooltip = ({ active, payload, label, unit = '' }) => {
  if (!active || !payload?.length) return null
  return (
    <div style={{
      background: '#fff',
      border: `1px solid ${HAIR}`,
      borderRadius: 8,
      padding: '8px 12px',
      fontSize: 13,
      color: '#141413',
      fontFamily: 'Inter, sans-serif',
      boxShadow: '0 4px 12px rgba(0,0,0,0.08)',
    }}>
      <div style={{ color: MUTED, fontSize: 11, marginBottom: 2 }}>{fmtDate(label)}</div>
      {payload.map((p, i) => p.name !== 'min_val' && p.name !== 'max_val' && (
        <div key={i} style={{ color: p.color || '#141413', fontWeight: 500 }}>
          {typeof p.value === 'number' ? p.value.toLocaleString(undefined, { maximumFractionDigits: 1 }) : p.value}
          {unit && <span style={{ color: MUTED, fontWeight: 400 }}> {unit}</span>}
        </div>
      ))}
    </div>
  )
}

export function PulseAreaChart({ data, color, unit }) {
  if (!data?.length) return <Empty />
  const gradId = `grad-${color.replace('#', '')}`
  return (
    <ResponsiveContainer width="100%" height={220}>
      <AreaChart data={data} margin={{ top: 4, right: 0, left: -20, bottom: 0 }}>
        <defs>
          <linearGradient id={gradId} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%"   stopColor={color} stopOpacity={0.18} />
            <stop offset="100%" stopColor={color} stopOpacity={0} />
          </linearGradient>
        </defs>
        <XAxis dataKey="date" tickFormatter={fmtDate} {...axisProps} interval="preserveStartEnd" />
        <YAxis {...axisProps} width={38} domain={['auto', 'auto']} />
        <Tooltip content={<CustomTooltip unit={unit} />} />
        <Area type="monotone" dataKey="value" stroke={color} strokeWidth={2} fill={`url(#${gradId})`} dot={false} activeDot={{ r: 4, fill: color }} />
      </AreaChart>
    </ResponsiveContainer>
  )
}

export function PulseRangeChart({ data, color, unit }) {
  if (!data?.length) return <Empty />
  const gradId = `range-${color.replace('#', '')}`
  return (
    <ResponsiveContainer width="100%" height={220}>
      <ComposedChart data={data} margin={{ top: 4, right: 0, left: -20, bottom: 0 }}>
        <defs>
          <linearGradient id={gradId} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%"   stopColor={color} stopOpacity={0.2} />
            <stop offset="100%" stopColor={color} stopOpacity={0.05} />
          </linearGradient>
        </defs>
        <XAxis dataKey="date" tickFormatter={fmtDate} {...axisProps} interval="preserveStartEnd" />
        <YAxis {...axisProps} width={38} domain={['auto', 'auto']} />
        <Tooltip content={<CustomTooltip unit={unit} />} />
        <Area type="monotone" dataKey="max_val" stroke="none" fill={`url(#${gradId})`} dot={false} legendType="none" />
        <Area type="monotone" dataKey="min_val" stroke="none" fill={CANVAS} dot={false} legendType="none" />
        <Line type="monotone" dataKey="value" stroke={color} strokeWidth={2} dot={false} activeDot={{ r: 4, fill: color }} />
      </ComposedChart>
    </ResponsiveContainer>
  )
}

export function PulseBarChart({ data, color, unit }) {
  if (!data?.length) return <Empty />
  return (
    <ResponsiveContainer width="100%" height={220}>
      <BarChart data={data} margin={{ top: 4, right: 0, left: -20, bottom: 0 }} barCategoryGap="30%">
        <XAxis dataKey="date" tickFormatter={fmtDate} {...axisProps} interval="preserveStartEnd" />
        <YAxis {...axisProps} width={38} />
        <Tooltip content={<CustomTooltip unit={unit} />} />
        <Bar dataKey="value" fill={color} radius={[4, 4, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  )
}

const DONUT_COLORS = ['#cc785c', '#e8a55a', '#5db8a6']

export function PulseDonut({ data }) {
  if (!data?.length) return <Empty />
  const total = data.reduce((s, d) => s + d.value, 0)
  return (
    <div style={{ position: 'relative', height: 220 }}>
      <ResponsiveContainer width="100%" height={220}>
        <PieChart>
          <Pie data={data} cx="50%" cy="50%" innerRadius={68} outerRadius={92}
            dataKey="value" paddingAngle={3} startAngle={90} endAngle={-270}>
            {data.map((_, i) => <Cell key={i} fill={DONUT_COLORS[i % DONUT_COLORS.length]} stroke="none" />)}
          </Pie>
          <Tooltip formatter={(v, n) => [`${v}g`, n]} contentStyle={{ borderRadius: 8, fontSize: 13, border: `1px solid ${HAIR}`, fontFamily: 'Inter, sans-serif' }} />
        </PieChart>
      </ResponsiveContainer>
      <div style={{
        position: 'absolute', top: '50%', left: '50%',
        transform: 'translate(-50%, -50%)',
        textAlign: 'center', pointerEvents: 'none',
      }}>
        <div style={{ fontFamily: 'EB Garamond, serif', fontSize: 28, color: '#141413', lineHeight: 1 }}>
          {total.toFixed(0)}
        </div>
        <div style={{ fontSize: 11, color: MUTED, marginTop: 2 }}>grams</div>
      </div>
      <div style={{ display: 'flex', justifyContent: 'center', gap: 16, marginTop: -8 }}>
        {data.map((d, i) => (
          <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 5, fontSize: 12, color: MUTED }}>
            <div style={{ width: 8, height: 8, borderRadius: '50%', background: DONUT_COLORS[i] }} />
            {d.name}
          </div>
        ))}
      </div>
    </div>
  )
}

function Empty() {
  return (
    <div style={{ height: 220, display: 'flex', alignItems: 'center', justifyContent: 'center', color: MUTED, fontSize: 13 }}>
      No data yet
    </div>
  )
}
