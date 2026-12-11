import { describe, expect, it } from 'vitest'

import { formatDecimal, formatDuration, formatMiles, formatPounds } from './format'

describe('formatDuration', () => {
  it('shows hours and zero-padded minutes', () => {
    expect(formatDuration(63_960)).toBe('17h 46m')
    expect(formatDuration(3_660)).toBe('1h 01m')
  })

  it('shows only minutes for short trips', () => {
    expect(formatDuration(1_500)).toBe('25m')
  })
})

describe('number formatting', () => {
  it('rounds miles and pounds to whole numbers', () => {
    expect(formatMiles(1002.4)).toBe('1,002 mi')
    expect(formatPounds(42000)).toBe('42,000 lb')
  })

  it('formats decimals to a fixed precision', () => {
    expect(formatDecimal(0.256, 2)).toBe('0.26')
  })
})
