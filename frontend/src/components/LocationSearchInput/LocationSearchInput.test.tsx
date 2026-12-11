import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { usePlaceSearch } from '../../hooks/usePlaceSearch'
import { LocationSearchInput } from './LocationSearchInput'

vi.mock('../../hooks/usePlaceSearch')

const places = [
  { label: 'Denver, Colorado, United States', lat: 39.74, lon: -104.98 },
  { label: 'Denver, Iowa, United States', lat: 42.67, lon: -92.34 },
]

describe('LocationSearchInput', () => {
  beforeEach(() => {
    vi.mocked(usePlaceSearch).mockReturnValue({ places, isSearching: false, error: null })
  })

  it('selects a suggestion with the mouse', async () => {
    const onChange = vi.fn()
    render(<LocationSearchInput label="Destination" value={null} onChange={onChange} />)

    await userEvent.type(screen.getByRole('combobox', { name: 'Destination' }), 'Denver')
    await userEvent.click(screen.getByRole('option', { name: /Iowa/ }))

    expect(onChange).toHaveBeenCalledWith(places[1])
    expect(screen.getByRole('combobox')).toHaveValue('Denver, Iowa, United States')
  })

  it('selects a suggestion with the keyboard', async () => {
    const onChange = vi.fn()
    render(<LocationSearchInput label="Destination" value={null} onChange={onChange} />)

    await userEvent.type(screen.getByRole('combobox'), 'Denver{ArrowDown}{Enter}')

    expect(onChange).toHaveBeenCalledWith(places[0])
  })

  it('does not open suggestions for short queries', async () => {
    render(<LocationSearchInput label="Origin" value={null} onChange={vi.fn()} />)

    await userEvent.type(screen.getByRole('combobox'), 'De')

    expect(screen.queryByRole('listbox')).not.toBeInTheDocument()
  })

  it('clears the selected place when the user edits the text', async () => {
    const onChange = vi.fn()
    render(<LocationSearchInput label="Origin" value={places[0]} onChange={onChange} />)

    await userEvent.type(screen.getByRole('combobox'), 'x')

    expect(onChange).toHaveBeenCalledWith(null)
  })
})
