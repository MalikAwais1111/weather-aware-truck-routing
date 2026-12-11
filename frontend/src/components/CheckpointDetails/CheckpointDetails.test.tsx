import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { makeCheckpoint } from '../../test/fixtures'
import { CheckpointDetails } from './CheckpointDetails'

describe('CheckpointDetails', () => {
  it('shows weather, risk and the reasons behind it', () => {
    const checkpoint = makeCheckpoint({
      mile: 74.6,
      weather: { windMph: 47.2, rainInPerHr: 0.126, snowInPerHr: 0 },
      riskLevel: 'no_travel',
      riskReasons: ['Wind 47 mph with a 42,000 lb load'],
    })

    render(<CheckpointDetails checkpoint={checkpoint} />)

    expect(screen.getByText('Mile 75')).toBeInTheDocument()
    expect(screen.getByText('No Travel')).toBeInTheDocument()
    expect(screen.getByText('Wind 47 mph')).toBeInTheDocument()
    expect(screen.getByText('Rain 0.13 in/hr')).toBeInTheDocument()
    expect(screen.getByText('Wind 47 mph with a 42,000 lb load')).toBeInTheDocument()
  })

  it('explains when no forecast is available', () => {
    render(<CheckpointDetails checkpoint={makeCheckpoint({ weather: null, riskLevel: null })} />)

    expect(screen.getByText('Unknown')).toBeInTheDocument()
    expect(screen.getByText(/No forecast available/)).toBeInTheDocument()
  })
})
