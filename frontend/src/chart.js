// Decide how to draw a query result. Returns null when only the table makes sense.
const DATE = /^\d{4}-\d{2}-\d{2}/
const MAX_BARS = 20

export function pickChart({ columns, rows }) {
  if (rows.length < 2 || columns.length < 2) return null
  const x = 0
  const labels = rows.map((r) => r[x])
  // Two label columns (e.g. month and channel) would need several series.
  if (labels.some((l) => l === null) || new Set(labels).size !== labels.length) return null

  const isDate = labels.every((l) => typeof l === 'string' && DATE.test(l))
  const isPeriod = labels.every(Number.isInteger) && /year|quarter|month|week/i.test(columns[x])
  const isText = labels.every((l) => typeof l === 'string')
  if (!isDate && !isPeriod && !isText) return null

  const y = columns.findIndex(
    (name, i) => i !== x && !/(^|_)id$/i.test(name) && rows.every((r) => typeof r[i] === 'number'),
  )
  if (y === -1) return null
  const data = rows.map((r) => ({ label: r[x], value: r[y] }))
  if (isDate || isPeriod) {
    data.sort((a, b) => (a.label < b.label ? -1 : 1))
    return { type: 'line', x: columns[x], y: columns[y], data }
  }
  return rows.length <= MAX_BARS ? { type: 'bar', x: columns[x], y: columns[y], data } : null
}

export const title = (name) => name.replaceAll('_', ' ').replace(/^./, (c) => c.toUpperCase())

export function format(value, column = '') {
  if (value === null || value === undefined) return '–'
  if (typeof value === 'boolean') return value ? 'Yes' : 'No'
  if (typeof value !== 'number') return DATE.test(value) ? value.slice(0, 10) : String(value)
  // 2024 is a year, not 2,024.
  if (/year|(^|_)id$/i.test(column)) return String(value)
  return value.toLocaleString('en-US', { maximumFractionDigits: 2 })
}
