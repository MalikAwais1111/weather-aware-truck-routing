import { fireEvent, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'

import { HeatmapControls } from './HeatmapControls'

function renderControls(overrides = {}) {
  const props = {
    startTime: '2026-12-10T15:00:00Z',
    hours: 48,
    hourIndex: 6,
    onHourChange: vi.fn(),
    metric: 'risk' as const,
    onMetricChange: vi.fn(),
    visible: true,
    onVisibleChange: vi.fn(),
    ...overrides,
  }
  render(<HeatmapControls {...props} />)
  return props
}

describe('HeatmapControls', () => {
  it('shows the forecast offset and moves through 0 to 48 hours', () => {
    const props = renderControls()

    const slider = screen.getByRole('slider')
    expect(screen.getByText('+6h')).toBeInTheDocument()
    expect(slider).toHaveAttribute('min', '0')
    expect(slider).toHaveAttribute('max', '48')

    fireEvent.change(slider, { target: { value: '30' } })
    expect(props.onHourChange).toHaveBeenCalledWith(30)
  })

  it('switches the heatmap layer', async () => {
    const props = renderControls()

    expect(screen.getByRole('button', { name: 'Risk' })).toHaveAttribute('aria-pressed', 'true')
    await userEvent.click(screen.getByRole('button', { name: 'Snow' }))

    expect(props.onMetricChange).toHaveBeenCalledWith('snowInPerHr')
  })

  it('disables the controls when the heatmap is hidden', async () => {
    const props = renderControls({ visible: false })

    expect(screen.getByRole('slider')).toBeDisabled()
    await userEvent.click(screen.getByRole('checkbox', { name: 'Weather heatmap' }))
    expect(props.onVisibleChange).toHaveBeenCalledWith(true)
  })
})
