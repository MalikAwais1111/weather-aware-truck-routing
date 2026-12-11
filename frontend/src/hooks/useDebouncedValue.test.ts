import { act, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { useDebouncedValue } from './useDebouncedValue'

describe('useDebouncedValue', () => {
  beforeEach(() => {
    vi.useFakeTimers()
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  it('only publishes the latest value after the delay', () => {
    const { result, rerender } = renderHook(({ value }) => useDebouncedValue(value, 300), {
      initialProps: { value: 'Den' },
    })

    rerender({ value: 'Denv' })
    act(() => vi.advanceTimersByTime(200))
    rerender({ value: 'Denver' })
    act(() => vi.advanceTimersByTime(200))
    expect(result.current).toBe('Den')

    act(() => vi.advanceTimersByTime(100))
    expect(result.current).toBe('Denver')
  })
})
