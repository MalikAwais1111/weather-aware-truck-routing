import { describe, expect, it } from 'vitest'

import { cellStyle, interpolateColor } from './heatmap'
import { RISK_COLORS } from './risk'

describe('cellStyle', () => {
  it('uses the risk palette for the risk layer, more opaque as risk rises', () => {
    const low = cellStyle('risk', 0)
    const severe = cellStyle('risk', 3)

    expect(low?.color).toBe(RISK_COLORS.low)
    expect(severe?.color).toBe(RISK_COLORS.severe)
    expect(severe!.opacity).toBeGreaterThan(low!.opacity)
  })

  it('hides cells with no data or no precipitation', () => {
    expect(cellStyle('risk', null)).toBeNull()
    expect(cellStyle('rainInPerHr', 0)).toBeNull()
  })

  it('caps continuous scales at their maximum', () => {
    expect(cellStyle('windMph', 90)).toEqual(cellStyle('windMph', 55))
  })
})

describe('interpolateColor', () => {
  it('returns the end stops at 0 and 1 and blends in between', () => {
    expect(interpolateColor(['#000000', '#ffffff'], 0)).toBe('#000000')
    expect(interpolateColor(['#000000', '#ffffff'], 1)).toBe('#ffffff')
    expect(interpolateColor(['#000000', '#ffffff'], 0.5)).toBe('#808080')
  })
})
