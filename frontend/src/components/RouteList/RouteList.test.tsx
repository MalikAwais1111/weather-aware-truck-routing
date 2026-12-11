import { render, screen, within } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import { makeRoute } from '../../test/fixtures'
import { RouteList } from './RouteList'

describe('RouteList', () => {
  it('lists routes safest first', () => {
    const routes = [
      makeRoute({ id: 'route-1', label: 'Route A', rank: 2, isRecommended: false }),
      makeRoute({ id: 'route-2', label: 'Route B', rank: 1 }),
      makeRoute({ id: 'route-3', label: 'Route C', rank: 3, isRecommended: false }),
    ]

    render(<RouteList routes={routes} selectedRouteId="route-2" onSelect={vi.fn()} />)

    const items = within(screen.getByRole('list', { name: /route options/i })).getAllByRole('listitem')
    expect(items.map((item) => within(item).getByText(/^Route [ABC]$/).textContent)).toEqual([
      'Route B',
      'Route A',
      'Route C',
    ])
  })
})
