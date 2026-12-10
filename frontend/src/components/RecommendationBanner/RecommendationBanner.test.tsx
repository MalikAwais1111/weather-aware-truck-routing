import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { makePlan } from '../../test/fixtures'
import { RecommendationBanner } from './RecommendationBanner'

describe('RecommendationBanner', () => {
  it('names the recommended route and explains why', () => {
    render(<RecommendationBanner plan={makePlan()} />)

    expect(screen.getByText('Route A')).toBeInTheDocument()
    expect(screen.getByText(/fewest Severe miles/)).toBeInTheDocument()
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('shows the advisory as an alert', () => {
    render(<RecommendationBanner plan={makePlan({ advisory: 'Consider delaying departure.' })} />)

    expect(screen.getByRole('alert')).toHaveTextContent('Consider delaying departure.')
  })
})
