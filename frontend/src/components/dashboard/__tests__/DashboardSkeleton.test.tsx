/**
 * DashboardSkeleton Component Tests
 * Story 5.7: Dashboard Empty States & Error Handling (Task 12.4)
 *
 * Tests for the DashboardSkeleton component.
 * AC#5: Loading Skeleton States
 */

import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import {
  DashboardSkeleton,
  SummaryCardSkeleton,
  MonthlyGridSkeleton,
  MonthlyCardSkeleton,
  DailyChartSkeleton,
  ChartSkeleton,
  LocationBreakdownSkeleton,
  TopProductsSkeleton,
} from '../DashboardSkeleton'

describe('DashboardSkeleton', () => {
  // AC#5: Loading Skeleton States
  describe('AC#5: Loading Skeleton States', () => {
    it('renders loading state with proper ARIA attributes', () => {
      render(<DashboardSkeleton />)

      const skeleton = screen.getByRole('status')
      expect(skeleton).toHaveAttribute('aria-label', 'Cargando dashboard...')
      expect(skeleton).toHaveAttribute('aria-busy', 'true')
    })

    it('has screen reader announcement text', () => {
      render(<DashboardSkeleton />)

      expect(
        screen.getByText(/cargando datos del dashboard/i)
      ).toHaveClass('sr-only')
    })

    it('renders header skeleton placeholders', () => {
      const { container } = render(<DashboardSkeleton />)

      // Header should have placeholder divs
      const headerPlaceholders = container.querySelectorAll('.h-8.bg-gray-200, .h-10.bg-gray-200')
      expect(headerPlaceholders.length).toBeGreaterThan(0)
    })

    it('has animate-pulse class for animation', () => {
      const { container } = render(<DashboardSkeleton />)

      expect(container.firstChild).toHaveClass('animate-pulse')
    })

    it('renders annual type skeleton by default', () => {
      const { container } = render(<DashboardSkeleton />)

      // Should have 12 monthly card placeholders
      const monthCards = container.querySelectorAll('.bg-gray-100.rounded-lg')
      expect(monthCards.length).toBeGreaterThanOrEqual(12)
    })

    it('renders monthly type skeleton when specified', () => {
      const { container } = render(<DashboardSkeleton type="monthly" />)

      // Should have chart placeholder (bars)
      const chartBars = container.querySelectorAll('.bg-gray-200.rounded-t')
      expect(chartBars.length).toBeGreaterThan(0)
    })
  })

  // SummaryCardSkeleton
  describe('SummaryCardSkeleton', () => {
    it('renders three summary card placeholders', () => {
      const { container } = render(<SummaryCardSkeleton />)

      const cards = container.querySelectorAll('.bg-gray-100.rounded-lg')
      expect(cards.length).toBe(3)
    })

    it('has white background with shadow', () => {
      const { container } = render(<SummaryCardSkeleton />)

      expect(container.firstChild).toHaveClass('bg-white', 'rounded-lg', 'shadow')
    })
  })

  // MonthlyGridSkeleton
  describe('MonthlyGridSkeleton', () => {
    it('renders 12 monthly card skeletons', () => {
      render(<MonthlyGridSkeleton />)

      // Count the monthly card skeletons
      const cards = document.querySelectorAll('.bg-gray-100.rounded-lg')
      expect(cards.length).toBe(12)
    })

    it('has responsive grid layout', () => {
      const { container } = render(<MonthlyGridSkeleton />)

      const grid = container.querySelector('.grid')
      expect(grid).toHaveClass(
        'grid-cols-1',
        'sm:grid-cols-2',
        'md:grid-cols-3',
        'lg:grid-cols-4'
      )
    })
  })

  // MonthlyCardSkeleton
  describe('MonthlyCardSkeleton', () => {
    it('matches MonthlyCard dimensions', () => {
      const { container } = render(<MonthlyCardSkeleton />)

      // Should have proper padding to match MonthlyCard
      expect(container.firstChild).toHaveClass('rounded-lg', 'p-4')
    })

    it('has month name placeholder', () => {
      const { container } = render(<MonthlyCardSkeleton />)

      const monthNamePlaceholder = container.querySelector('.h-4.bg-gray-200.w-16')
      expect(monthNamePlaceholder).toBeInTheDocument()
    })

    it('has revenue placeholder', () => {
      const { container } = render(<MonthlyCardSkeleton />)

      const revenuePlaceholder = container.querySelector('.h-6.bg-gray-200.w-24')
      expect(revenuePlaceholder).toBeInTheDocument()
    })

    it('has alert badge placeholder (circular)', () => {
      const { container } = render(<MonthlyCardSkeleton />)

      const badgePlaceholder = container.querySelector('.h-6.w-6.bg-gray-200.rounded-full')
      expect(badgePlaceholder).toBeInTheDocument()
    })
  })

  // DailyChartSkeleton
  describe('DailyChartSkeleton', () => {
    it('renders chart area with bars', () => {
      const { container } = render(<DailyChartSkeleton />)

      // Should have bar elements
      const bars = container.querySelectorAll('.bg-gray-200.rounded-t')
      expect(bars.length).toBeGreaterThan(0)
    })

    it('has title placeholder', () => {
      const { container } = render(<DailyChartSkeleton />)

      const titlePlaceholder = container.querySelector('.h-6.bg-gray-200.w-48')
      expect(titlePlaceholder).toBeInTheDocument()
    })
  })

  // ChartSkeleton
  describe('ChartSkeleton', () => {
    it('renders with default height', () => {
      const { container } = render(<ChartSkeleton />)

      expect(container.firstChild).toHaveStyle({ height: '256px' })
    })

    it('renders with custom height', () => {
      const { container } = render(<ChartSkeleton height={400} />)

      expect(container.firstChild).toHaveStyle({ height: '400px' })
    })

    it('displays loading chart text', () => {
      render(<ChartSkeleton />)

      expect(screen.getByText('Cargando gráfico...')).toBeInTheDocument()
    })
  })

  // LocationBreakdownSkeleton
  describe('LocationBreakdownSkeleton', () => {
    it('renders 3 location card placeholders', () => {
      const { container } = render(<LocationBreakdownSkeleton />)

      const cards = container.querySelectorAll('.bg-white.rounded-lg.shadow')
      expect(cards.length).toBe(3)
    })

    it('has title placeholder', () => {
      const { container } = render(<LocationBreakdownSkeleton />)

      const titlePlaceholder = container.querySelector('.h-6.bg-gray-200.w-32')
      expect(titlePlaceholder).toBeInTheDocument()
    })

    it('has responsive grid layout', () => {
      const { container } = render(<LocationBreakdownSkeleton />)

      const grid = container.querySelector('.grid')
      expect(grid).toHaveClass(
        'grid-cols-1',
        'md:grid-cols-2',
        'lg:grid-cols-3'
      )
    })
  })

  // TopProductsSkeleton
  describe('TopProductsSkeleton', () => {
    it('renders 5 product row placeholders', () => {
      const { container } = render(<TopProductsSkeleton />)

      const rows = container.querySelectorAll('.border-b.border-gray-100')
      expect(rows.length).toBe(5)
    })

    it('has title placeholder', () => {
      const { container } = render(<TopProductsSkeleton />)

      const titlePlaceholder = container.querySelector('.h-6.bg-gray-200.w-40')
      expect(titlePlaceholder).toBeInTheDocument()
    })
  })

  // No layout shift (AC#5)
  describe('No layout shift', () => {
    it('skeleton dimensions match final component dimensions', () => {
      // MonthlyCardSkeleton should have same padding as MonthlyCard
      const { container: skeletonContainer } = render(<MonthlyCardSkeleton />)
      expect(skeletonContainer.firstChild).toHaveClass('p-4')

      // SummaryCardSkeleton should have same padding as summary cards
      const { container: summaryContainer } = render(<SummaryCardSkeleton />)
      expect(summaryContainer.firstChild).toHaveClass('p-6')
    })
  })

  // Custom className
  describe('Styling', () => {
    it('applies custom className to DashboardSkeleton', () => {
      const { container } = render(<DashboardSkeleton className="custom-class" />)

      expect(container.firstChild).toHaveClass('custom-class')
    })

    it('applies custom className to individual skeletons', () => {
      const { container } = render(<SummaryCardSkeleton className="custom-class" />)

      expect(container.firstChild).toHaveClass('custom-class')
    })
  })
})
