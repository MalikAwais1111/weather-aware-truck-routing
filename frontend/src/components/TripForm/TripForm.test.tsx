import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { usePlaceSearch } from '../../hooks/usePlaceSearch'
import { TripForm } from './TripForm'

vi.mock('../../hooks/usePlaceSearch')

const chicago = { label: 'Chicago, Illinois', lat: 41.88, lon: -87.63 }
const denver = { label: 'Denver, Colorado', lat: 39.74, lon: -104.99 }

async function choosePlace(label: string, query: string) {
  await userEvent.type(screen.getByRole('combobox', { name: label }), query)
  await userEvent.click(screen.getByRole('option', { name: new RegExp(query) }))
}

describe('TripForm', () => {
  beforeEach(() => {
    vi.mocked(usePlaceSearch).mockImplementation((query: string) => ({
      places: [chicago, denver].filter((place) => query && place.label.startsWith(query)),
      isSearching: false,
      error: null,
    }))
  })

  it('stays disabled until both places are chosen', async () => {
    render(<TripForm onSubmit={vi.fn()} isSubmitting={false} />)
    const submit = screen.getByRole('button', { name: 'Find safest route' })

    expect(submit).toBeDisabled()
    await choosePlace('Origin', 'Chicago')
    expect(submit).toBeDisabled()
    await choosePlace('Destination', 'Denver')
    expect(submit).toBeEnabled()
  })

  it('submits the trip request', async () => {
    const onSubmit = vi.fn()
    render(<TripForm onSubmit={onSubmit} isSubmitting={false} />)

    await choosePlace('Origin', 'Chicago')
    await choosePlace('Destination', 'Denver')
    const load = screen.getByRole('spinbutton', { name: 'Load weight (lb)' })
    await userEvent.clear(load)
    await userEvent.type(load, '42000')
    await userEvent.click(screen.getByRole('radio', { name: '50 mi' }))
    await userEvent.click(screen.getByRole('button', { name: 'Find safest route' }))

    expect(onSubmit).toHaveBeenCalledWith({
      origin: chicago,
      destination: denver,
      departureTime: expect.stringMatching(/Z$/),
      loadWeightLbs: 42000,
      sampleIntervalMiles: 50,
    })
  })

  it('rejects an empty load weight', async () => {
    render(<TripForm onSubmit={vi.fn()} isSubmitting={false} />)

    await choosePlace('Origin', 'Chicago')
    await choosePlace('Destination', 'Denver')
    await userEvent.clear(screen.getByRole('spinbutton', { name: 'Load weight (lb)' }))

    expect(screen.getByRole('button', { name: 'Find safest route' })).toBeDisabled()
  })

  it('shows progress while planning', () => {
    render(<TripForm onSubmit={vi.fn()} isSubmitting />)

    expect(screen.getByRole('button', { name: 'Planning routes…' })).toBeDisabled()
  })
})
