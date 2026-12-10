import { describe, expect, it } from 'vitest'

import { UNKNOWN_RISK_COLOR, riskColor, riskLabel, riskLevelFromScore } from './risk'

describe('risk helpers', () => {
  it('maps scores to levels and clamps out-of-range values', () => {
    expect(riskLevelFromScore(0)).toBe('low')
    expect(riskLevelFromScore(4)).toBe('no_travel')
    expect(riskLevelFromScore(9)).toBe('no_travel')
  })

  it('handles unknown risk', () => {
    expect(riskLabel(null)).toBe('Unknown')
    expect(riskColor(null)).toBe(UNKNOWN_RISK_COLOR)
    expect(riskLabel('no_travel')).toBe('No Travel')
  })
})
