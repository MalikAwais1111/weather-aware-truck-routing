import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { makeRoute } from '../../test/fixtures'
import { RiskMilesBar } from './RiskMilesBar'

describe('RiskMilesBar', () => {
  it('describes only the levels that have miles', () => {
    render(<RiskMilesBar summary={makeRoute().riskSummary} />)

    expect(screen.getByRole('img')).toHaveAccessibleName('Miles by risk level: Low 900 mi, High 102 mi')
  })
})
