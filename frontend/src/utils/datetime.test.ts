import { describe, expect, it } from 'vitest'

import { addHours, fromDateTimeLocalValue, nextQuarterHour, toDateTimeLocalValue } from './datetime'

describe('datetime helpers', () => {
  it('rounds up to the next quarter hour', () => {
    const rounded = nextQuarterHour(new Date('2026-12-10T15:07:30Z'))
    expect(rounded.toISOString()).toBe('2026-12-10T15:15:00.000Z')
  })

  it('round-trips through the datetime-local input format', () => {
    const date = new Date('2026-12-10T15:45:00Z')
    const local = toDateTimeLocalValue(date)

    expect(local).toMatch(/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/)
    expect(fromDateTimeLocalValue(local)).toBe(date.toISOString())
  })

  it('adds hours to an ISO timestamp', () => {
    expect(addHours('2026-12-10T15:00:00Z', 30).toISOString()).toBe('2026-12-11T21:00:00.000Z')
  })
})
