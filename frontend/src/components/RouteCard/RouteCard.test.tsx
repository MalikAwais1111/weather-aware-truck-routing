import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'

import { makeRoute } from '../../test/fixtures'
import { RouteCard } from './RouteCard'

describe('RouteCard', () => {
  it('shows the route summary', () => {
    render(<RouteCard route={makeRoute()} isSelected={false} onSelect={vi.fn()} />)

    expect(screen.getByText('Route A')).toBeInTheDocument()
    expect(screen.getByText('Recommended')).toBeInTheDocument()
    expect(screen.getByText('1,002 mi')).toBeInTheDocument()
    expect(screen.getByText('17h 46m')).toBeInTheDocument()
    expect(screen.getByText('102 mi')).toBeInTheDocument()
    expect(screen.getByText('0.42 / 4')).toBeInTheDocument()
    expect(screen.getAllByText('High')).toHaveLength(2)
  })

  it('hides the recommended badge on other routes', () => {
    render(<RouteCard route={makeRoute({ isRecommended: false })} isSelected={false} onSelect={vi.fn()} />)

    expect(screen.queryByText('Recommended')).not.toBeInTheDocument()
  })

  it('reports selection and reflects the selected state', async () => {
    const onSelect = vi.fn()
    render(<RouteCard route={makeRoute()} isSelected onSelect={onSelect} />)

    const card = screen.getByRole('button', { pressed: true })
    await userEvent.click(card)

    expect(onSelect).toHaveBeenCalledWith('route-1')
  })
})
