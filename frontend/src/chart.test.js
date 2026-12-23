import assert from 'node:assert/strict'
import { test } from 'node:test'
import { format, pickChart } from './chart.js'

test('dates become a line in time order', () => {
  const chart = pickChart({ columns: ['month', 'revenue'], rows: [['2024-02-01', 5], ['2024-01-01', 3]] })
  assert.equal(chart.type, 'line')
  assert.deepEqual(chart.data.map((d) => d.value), [3, 5])
})

test('labels become bars in the order returned, skipping id columns', () => {
  const chart = pickChart({ columns: ['name', 'customer_id', 'orders'], rows: [['B', 9, 5], ['A', 8, 3]] })
  assert.deepEqual([chart.type, chart.y, chart.data[0].label], ['bar', 'orders', 'B'])
})

test('no chart for one row, repeated labels, text only, or plain numbers', () => {
  assert.equal(pickChart({ columns: ['a', 'b'], rows: [['x', 1]] }), null)
  assert.equal(pickChart({ columns: ['month', 'channel', 'n'], rows: [['2024-01-01', 'Web', 1], ['2024-01-01', 'Store', 2]] }), null)
  assert.equal(pickChart({ columns: ['a', 'b'], rows: [['x', 'y'], ['z', 'w']] }), null)
  assert.equal(pickChart({ columns: ['order_id', 'total'], rows: [[1, 10], [2, 20]] }), null)
})

test('formatting', () => {
  assert.equal(format(1234.567), '1,234.57')
  assert.equal(format(2024, 'order_year'), '2024')
  assert.equal(format(null), '–')
})
