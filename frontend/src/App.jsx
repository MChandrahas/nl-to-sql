import { useState } from 'react'
import {
  Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts'
import { format, pickChart, title } from './chart.js'

const EXAMPLES = [
  'What was monthly revenue in 2025?',
  'Which 5 products made the most profit?',
  'What is the return rate by category?',
]

export default function App() {
  const [question, setQuestion] = useState('')
  const [state, setState] = useState({ status: 'idle' })

  async function ask(text) {
    if (state.status === 'loading') return
    setQuestion(text)
    setState({ status: 'loading' })
    try {
      const response = await fetch('/api/ask', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: text }),
      })
      const body = await response.json().catch(() => ({}))
      if (!response.ok) throw new Error(typeof body.detail === 'string' ? body.detail : 'Something went wrong. Is the API running?')
      setState({ status: 'done', result: body })
    } catch (error) {
      setState({ status: 'error', message: error.message })
    }
  }

  return (
    <main>
      <h1>Ask the sales database</h1>
      <p className="muted">Orders, customers, products and returns for 2024 and 2025. The data is made up.</p>
      <form onSubmit={(e) => { e.preventDefault(); ask(question.trim()) }}>
        <input aria-label="Question" placeholder="e.g. What was revenue by region in 2025?" value={question}
          onChange={(e) => setQuestion(e.target.value)} minLength={3} maxLength={500} required />
        <button disabled={state.status === 'loading'}>Ask</button>
      </form>
      <div className="examples">
        {EXAMPLES.map((e) => <button key={e} disabled={state.status === 'loading'} onClick={() => ask(e)}>{e}</button>)}
      </div>
      <div aria-live="polite">
        {state.status === 'loading' && <p className="muted">Writing and running the query…</p>}
        {state.status === 'error' && <p className="error">{state.message}</p>}
        {state.status === 'done' && <p className="answer">{state.result.answer}</p>}
      </div>
      {state.status === 'done' && <Result result={state.result} />}
    </main>
  )
}

function Result({ result }) {
  const { columns, rows, truncated, sql, failures } = result
  const chart = pickChart(result)
  return (
    <>
      {chart && <Chart {...chart} />}
      {rows.length > 0 && (
        <div className="table">
          <table>
            <thead><tr>{columns.map((c, i) => <th key={i} className={typeof rows[0][i] === 'number' ? 'number' : ''}>{title(c)}</th>)}</tr></thead>
            <tbody>
              {rows.map((row, r) => (
                <tr key={r}>{row.map((v, i) => <td key={i} className={typeof v === 'number' ? 'number' : ''}>{format(v, columns[i])}</td>)}</tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {truncated && <p className="muted">Showing the first {rows.length} rows.</p>}
      <details>
        <summary>SQL{failures.length > 0 && ` (fixed after ${failures.length} failed ${failures.length === 1 ? 'try' : 'tries'})`}</summary>
        <pre>{sql}</pre>
        {failures.map((f, i) => <pre key={i} className="muted">{`Failed try ${i + 1}: ${f.error}\n\n${f.sql}`}</pre>)}
      </details>
    </>
  )
}

function Chart({ type, x, y, data }) {
  const compact = (v) => v.toLocaleString('en-US', { notation: Math.abs(v) >= 10000 ? 'compact' : 'standard' })
  const label = (v) => format(v, x)
  const tick = { fill: 'var(--text-secondary)', fontSize: 12 }
  const tooltip = (
    <Tooltip labelFormatter={label} formatter={(v) => [format(v, y), title(y)]} cursor={{ fill: 'var(--grid)', stroke: 'var(--grid)' }}
      contentStyle={{ background: 'var(--surface)', border: '1px solid var(--grid)', borderRadius: 6 }}
      itemStyle={{ color: 'var(--text)' }} labelStyle={{ color: 'var(--text-secondary)' }} />
  )
  return (
    <figure>
      <figcaption>{title(y)} by {title(x).toLowerCase()}</figcaption>
      {type === 'line' ? (
        <ResponsiveContainer width="100%" height={280}>
          <LineChart data={data} margin={{ top: 8, right: 24 }}>
            <CartesianGrid vertical={false} stroke="var(--grid)" />
            <XAxis dataKey="label" tickFormatter={label} tick={tick} stroke="var(--grid)" minTickGap={24} />
            <YAxis tickFormatter={compact} tick={tick} axisLine={false} tickLine={false} />
            {tooltip}
            <Line dataKey="value" stroke="var(--series)" strokeWidth={2} dot={data.length <= 31 ? { r: 4, fill: 'var(--series)' } : false} isAnimationActive={false} />
          </LineChart>
        </ResponsiveContainer>
      ) : (
        <ResponsiveContainer width="100%" height={data.length * 34 + 40}>
          <BarChart data={data} layout="vertical" margin={{ right: 24 }}>
            <CartesianGrid horizontal={false} stroke="var(--grid)" />
            <XAxis type="number" tickFormatter={compact} tick={tick} axisLine={false} tickLine={false} />
            <YAxis type="category" dataKey="label" width={150} interval={0} tick={tick} stroke="var(--grid)" tickLine={false} />
            {tooltip}
            <Bar dataKey="value" fill="var(--series)" maxBarSize={20} radius={[0, 4, 4, 0]} isAnimationActive={false} />
          </BarChart>
        </ResponsiveContainer>
      )}
    </figure>
  )
}
