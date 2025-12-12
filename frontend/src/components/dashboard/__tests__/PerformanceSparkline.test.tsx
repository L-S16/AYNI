/**
 * PerformanceSparkline Component Tests
 * Story 6-4: Performance Index Historical Trends (AC#2)
 *
 * Tests for sparkline visualization:
 * - AC#2: 12-month sparkline display
 * - Color coding based on tier
 * - Empty/insufficient data states
 * - Accessibility (aria-label)
 * - Reduced motion support
 *
 * Updated to use backend tier names: top_10, top_25, top_50, rest
 */

import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import { PerformanceSparkline } from '../PerformanceSparkline'
import type { PerformanceHistoryPoint, PerformanceTier } from '../../../types/performance'

// Mock Recharts components - avoid rendering actual SVG charts in tests
vi.mock('recharts', () => ({
  ResponsiveContainer: ({ children }: { children: React.ReactNode }) => (
    <div data-testid="responsive-container">{children}</div>
  ),
  AreaChart: ({ children }: { children: React.ReactNode }) => (
    <div data-testid="area-chart">{children}</div>
  ),
  Area: (props: Record<string, unknown>) => <div data-testid="area" data-stroke={props.stroke} />,
}))

// Mock reduced motion hook
vi.mock('../../../hooks/usePrefersReducedMotion', () => ({
  usePrefersReducedMotion: vi.fn(() => false),
}))

/**
 * Generate mock history data for testing
 */
function generateMockHistory(months: number, tier: PerformanceTier = 'top_25'): PerformanceHistoryPoint[] {
  return Array.from({ length: months }, (_, i) => {
    const date = new Date()
    date.setMonth(date.getMonth() - (months - 1 - i))
    const score = 60 + Math.random() * 30 // Random score between 60-90
    return {
      period_month: date.toISOString().slice(0, 10),
      score: Math.round(score * 10) / 10,
      tier,
    }
  })
}

describe('PerformanceSparkline', () => {
  describe('AC#2: 12-month Sparkline Display', () => {
    it('should render sparkline with 12 months of data', () => {
      const history = generateMockHistory(12)

      render(
        <PerformanceSparkline
          history={history}
          tier="top_25"
          data-testid="sparkline"
        />
      )

      const sparkline = screen.getByTestId('sparkline')
      expect(sparkline).toBeInTheDocument()
      expect(screen.getByTestId('area-chart')).toBeInTheDocument()
    })

    it('should render sparkline with 6 months of data', () => {
      const history = generateMockHistory(6)

      render(
        <PerformanceSparkline
          history={history}
          tier="top_50"
          data-testid="sparkline"
        />
      )

      const sparkline = screen.getByTestId('sparkline')
      expect(sparkline).toBeInTheDocument()
    })

    it('should render sparkline with minimal data (2 points)', () => {
      const history = generateMockHistory(2)

      render(
        <PerformanceSparkline
          history={history}
          tier="top_10"
          data-testid="sparkline"
        />
      )

      const sparkline = screen.getByTestId('sparkline')
      expect(sparkline).toBeInTheDocument()
      expect(screen.getByTestId('area-chart')).toBeInTheDocument()
    })
  })

  describe('Empty/Insufficient Data States', () => {
    it('should show empty state when no history', () => {
      render(
        <PerformanceSparkline
          history={[]}
          tier="top_25"
          data-testid="sparkline"
        />
      )

      expect(screen.getByText('Sin historial')).toBeInTheDocument()
    })

    it('should show insufficient data state with only 1 point', () => {
      const history = generateMockHistory(1)

      render(
        <PerformanceSparkline
          history={history}
          tier="top_25"
          data-testid="sparkline"
        />
      )

      expect(screen.getByText('Datos insuficientes')).toBeInTheDocument()
    })

    it('should have proper aria-label for empty state', () => {
      render(
        <PerformanceSparkline
          history={[]}
          tier="top_25"
          data-testid="sparkline"
        />
      )

      const container = screen.getByTestId('sparkline')
      expect(container).toHaveAttribute('aria-label', 'Sin datos históricos disponibles')
    })

    it('should have proper aria-label for insufficient data', () => {
      const history = generateMockHistory(1)

      render(
        <PerformanceSparkline
          history={history}
          tier="top_25"
          data-testid="sparkline"
        />
      )

      const container = screen.getByTestId('sparkline')
      expect(container).toHaveAttribute('aria-label', 'Datos insuficientes para mostrar tendencia')
    })
  })

  describe('Tier Color Coding', () => {
    it('should use green color for top_10 tier', () => {
      const history = generateMockHistory(3)

      render(
        <PerformanceSparkline
          history={history}
          tier="top_10"
          data-testid="sparkline"
        />
      )

      const area = screen.getByTestId('area')
      expect(area).toHaveAttribute('data-stroke', '#22c55e')
    })

    it('should use blue color for top_25 tier', () => {
      const history = generateMockHistory(3)

      render(
        <PerformanceSparkline
          history={history}
          tier="top_25"
          data-testid="sparkline"
        />
      )

      const area = screen.getByTestId('area')
      expect(area).toHaveAttribute('data-stroke', '#3b82f6')
    })

    it('should use amber color for top_50 tier', () => {
      const history = generateMockHistory(3)

      render(
        <PerformanceSparkline
          history={history}
          tier="top_50"
          data-testid="sparkline"
        />
      )

      const area = screen.getByTestId('area')
      expect(area).toHaveAttribute('data-stroke', '#f59e0b')
    })

    it('should use gray color for rest tier', () => {
      const history = generateMockHistory(3)

      render(
        <PerformanceSparkline
          history={history}
          tier="rest"
          data-testid="sparkline"
        />
      )

      const area = screen.getByTestId('area')
      expect(area).toHaveAttribute('data-stroke', '#6b7280')
    })
  })

  describe('Accessibility', () => {
    it('should have role="img" for screen readers', () => {
      const history = generateMockHistory(6)

      render(
        <PerformanceSparkline
          history={history}
          tier="top_25"
          data-testid="sparkline"
        />
      )

      const container = screen.getByTestId('sparkline')
      expect(container).toHaveAttribute('role', 'img')
    })

    it('should have descriptive aria-label with score range', () => {
      const history: PerformanceHistoryPoint[] = [
        { period_month: '2025-01-01', score: 70, tier: 'top_50' },
        { period_month: '2025-02-01', score: 85, tier: 'top_25' },
        { period_month: '2025-03-01', score: 92, tier: 'top_10' },
      ]

      render(
        <PerformanceSparkline
          history={history}
          tier="top_10"
          data-testid="sparkline"
        />
      )

      const container = screen.getByTestId('sparkline')
      const ariaLabel = container.getAttribute('aria-label')

      // Should include month count, current score, and range
      expect(ariaLabel).toContain('3 meses')
      expect(ariaLabel).toContain('92')  // Latest score
      expect(ariaLabel).toContain('70')  // Min score
    })
  })

  describe('Sizing', () => {
    it('should apply custom height', () => {
      const history = generateMockHistory(3)

      render(
        <PerformanceSparkline
          history={history}
          tier="top_25"
          height={60}
          data-testid="sparkline"
        />
      )

      const container = screen.getByTestId('sparkline')
      expect(container).toHaveStyle({ height: '60px' })
    })

    it('should apply custom width', () => {
      const history = generateMockHistory(3)

      render(
        <PerformanceSparkline
          history={history}
          tier="top_25"
          width={200}
          data-testid="sparkline"
        />
      )

      const container = screen.getByTestId('sparkline')
      expect(container).toHaveStyle({ width: '200px' })
    })

    it('should default to 100% width and 40px height', () => {
      const history = generateMockHistory(3)

      render(
        <PerformanceSparkline
          history={history}
          tier="top_25"
          data-testid="sparkline"
        />
      )

      const container = screen.getByTestId('sparkline')
      expect(container).toHaveStyle({ width: '100%', height: '40px' })
    })
  })

  describe('Custom className', () => {
    it('should apply custom className', () => {
      const history = generateMockHistory(3)

      render(
        <PerformanceSparkline
          history={history}
          tier="top_25"
          className="custom-sparkline-class"
          data-testid="sparkline"
        />
      )

      const container = screen.getByTestId('sparkline')
      expect(container.className).toContain('custom-sparkline-class')
    })
  })
})
