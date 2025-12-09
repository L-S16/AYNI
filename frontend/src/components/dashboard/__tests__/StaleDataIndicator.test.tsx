/**
 * StaleDataIndicator Component Tests
 * Story 5.7: Dashboard Empty States & Error Handling (Task 12)
 *
 * Tests for the StaleDataIndicator component.
 * AC#8: Stale Data Indicator
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { StaleDataIndicator, StaleDataBadge } from '../StaleDataIndicator'

describe('StaleDataIndicator', () => {
  beforeEach(() => {
    vi.useFakeTimers()
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  // AC#8: Stale Data Indicator
  describe('AC#8: Stale Data Indicator', () => {
    it('does not render when data is fresh (under threshold)', () => {
      const recentDate = new Date()
      const { container } = render(
        <StaleDataIndicator lastUpdated={recentDate.toISOString()} />
      )

      expect(container.firstChild).toBeNull()
    })

    it('renders when data is stale (over threshold)', () => {
      // 2 hours ago
      const staleDate = new Date(Date.now() - 2 * 60 * 60 * 1000)
      render(<StaleDataIndicator lastUpdated={staleDate.toISOString()} />)

      expect(screen.getByRole('status')).toBeInTheDocument()
    })

    it('displays time since last update in Spanish', () => {
      // 3 hours ago
      const threeHoursAgo = new Date(Date.now() - 3 * 60 * 60 * 1000)
      render(<StaleDataIndicator lastUpdated={threeHoursAgo.toISOString()} />)

      expect(screen.getByText(/hace 3 horas/i)).toBeInTheDocument()
    })

    it('shows refresh button when onRefresh provided', () => {
      const twoHoursAgo = new Date(Date.now() - 2 * 60 * 60 * 1000)
      render(
        <StaleDataIndicator
          lastUpdated={twoHoursAgo.toISOString()}
          onRefresh={() => {}}
        />
      )

      expect(
        screen.getByRole('button', { name: /actualizar/i })
      ).toBeInTheDocument()
    })

    it('calls onRefresh when refresh button clicked', () => {
      const onRefresh = vi.fn()
      const twoHoursAgo = new Date(Date.now() - 2 * 60 * 60 * 1000)

      render(
        <StaleDataIndicator
          lastUpdated={twoHoursAgo.toISOString()}
          onRefresh={onRefresh}
        />
      )

      fireEvent.click(screen.getByRole('button', { name: /actualizar/i }))
      expect(onRefresh).toHaveBeenCalledTimes(1)
    })

    it('disables refresh button when isRefreshing is true', () => {
      const twoHoursAgo = new Date(Date.now() - 2 * 60 * 60 * 1000)

      render(
        <StaleDataIndicator
          lastUpdated={twoHoursAgo.toISOString()}
          onRefresh={() => {}}
          isRefreshing={true}
        />
      )

      const button = screen.getByRole('button', { name: /actualizar/i })
      expect(button).toBeDisabled()
      expect(screen.getByText('Actualizando...')).toBeInTheDocument()
    })

    it('respects custom staleThresholdMinutes', () => {
      // 30 minutes ago (stale with 20-min threshold, fresh with 60-min default)
      const thirtyMinsAgo = new Date(Date.now() - 30 * 60 * 1000)

      // Should not render with default 60-min threshold
      const { container: defaultThreshold } = render(
        <StaleDataIndicator lastUpdated={thirtyMinsAgo.toISOString()} />
      )
      expect(defaultThreshold.firstChild).toBeNull()

      // Should render with 20-min threshold
      render(
        <StaleDataIndicator
          lastUpdated={thirtyMinsAgo.toISOString()}
          staleThresholdMinutes={20}
        />
      )
      expect(screen.getByRole('status')).toBeInTheDocument()
    })

    it('shows extra warning when very stale (2x threshold)', () => {
      // 3 hours ago (very stale)
      const veryStaleDate = new Date(Date.now() - 3 * 60 * 60 * 1000)

      render(<StaleDataIndicator lastUpdated={veryStaleDate.toISOString()} />)

      expect(
        screen.getByText(/datos pueden estar desactualizados/i)
      ).toBeInTheDocument()
    })

    it('accepts Date object for lastUpdated', () => {
      const staleDate = new Date(Date.now() - 2 * 60 * 60 * 1000)
      render(<StaleDataIndicator lastUpdated={staleDate} />)

      expect(screen.getByRole('status')).toBeInTheDocument()
    })

    it('does not render when lastUpdated is null', () => {
      const { container } = render(<StaleDataIndicator lastUpdated={null} />)

      expect(container.firstChild).toBeNull()
    })
  })

  // Time formatting
  describe('Time formatting', () => {
    it('formats minutes correctly in Spanish', () => {
      const thirtyMinsAgo = new Date(Date.now() - 30 * 60 * 1000)
      render(
        <StaleDataIndicator
          lastUpdated={thirtyMinsAgo.toISOString()}
          staleThresholdMinutes={20}
        />
      )

      expect(screen.getByText(/hace 30 minutos/i)).toBeInTheDocument()
    })

    it('formats singular minute correctly', () => {
      const oneMinsAgo = new Date(Date.now() - 65 * 60 * 1000) // 65 mins to be over threshold
      render(
        <StaleDataIndicator
          lastUpdated={oneMinsAgo.toISOString()}
          staleThresholdMinutes={60}
        />
      )

      // Should show "hace 1 hora" (65 mins = 1 hour)
      expect(screen.getByText(/hace 1 hora/i)).toBeInTheDocument()
    })

    it('formats days correctly', () => {
      const twoDaysAgo = new Date(Date.now() - 2 * 24 * 60 * 60 * 1000)
      render(<StaleDataIndicator lastUpdated={twoDaysAgo.toISOString()} />)

      expect(screen.getByText(/hace 2 días/i)).toBeInTheDocument()
    })
  })

  // AC#10: Accessibility
  describe('AC#10: Accessibility', () => {
    it('has status role', () => {
      const staleDate = new Date(Date.now() - 2 * 60 * 60 * 1000)
      render(<StaleDataIndicator lastUpdated={staleDate.toISOString()} />)

      expect(screen.getByRole('status')).toBeInTheDocument()
    })

    it('has aria-live polite for state changes', () => {
      const staleDate = new Date(Date.now() - 2 * 60 * 60 * 1000)
      render(<StaleDataIndicator lastUpdated={staleDate.toISOString()} />)

      expect(screen.getByRole('status')).toHaveAttribute('aria-live', 'polite')
    })

    it('refresh button has accessible label', () => {
      const staleDate = new Date(Date.now() - 2 * 60 * 60 * 1000)
      render(
        <StaleDataIndicator
          lastUpdated={staleDate.toISOString()}
          onRefresh={() => {}}
        />
      )

      expect(screen.getByLabelText(/actualizar datos/i)).toBeInTheDocument()
    })
  })

  // StaleDataBadge
  describe('StaleDataBadge', () => {
    it('does not render when data is fresh', () => {
      const recentDate = new Date()
      const { container } = render(
        <StaleDataBadge lastUpdated={recentDate.toISOString()} />
      )

      expect(container.firstChild).toBeNull()
    })

    it('renders badge when data is stale', () => {
      const staleDate = new Date(Date.now() - 2 * 60 * 60 * 1000)
      render(<StaleDataBadge lastUpdated={staleDate.toISOString()} />)

      expect(screen.getByText(/hace 2 horas/i)).toBeInTheDocument()
    })

    it('has compact styling', () => {
      const staleDate = new Date(Date.now() - 2 * 60 * 60 * 1000)
      const { container } = render(
        <StaleDataBadge lastUpdated={staleDate.toISOString()} />
      )

      expect(container.firstChild).toHaveClass('text-xs', 'rounded-full')
    })

    it('has tooltip with full timestamp', () => {
      const staleDate = new Date(Date.now() - 2 * 60 * 60 * 1000)
      const { container } = render(
        <StaleDataBadge lastUpdated={staleDate.toISOString()} />
      )

      expect(container.firstChild).toHaveAttribute('title')
    })
  })

  // Styling
  describe('Styling', () => {
    it('applies custom className', () => {
      const staleDate = new Date(Date.now() - 2 * 60 * 60 * 1000)
      const { container } = render(
        <StaleDataIndicator
          lastUpdated={staleDate.toISOString()}
          className="custom-class"
        />
      )

      expect(container.firstChild).toHaveClass('custom-class')
    })

    it('has yellow warning styling', () => {
      const staleDate = new Date(Date.now() - 2 * 60 * 60 * 1000)
      const { container } = render(
        <StaleDataIndicator lastUpdated={staleDate.toISOString()} />
      )

      expect(container.firstChild).toHaveClass('bg-yellow-50', 'border-yellow-200')
    })
  })
})
