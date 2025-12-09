/**
 * MonthlyCard Component Tests
 * Story 5.2: Annual Dashboard Frontend UI (Task 8)
 *
 * Tests for:
 * - AC#2: Monthly Card Display (revenue, growth, alert levels)
 * - AC#4: Navigation to Monthly View (click handler)
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { MonthlyCard } from '../MonthlyCard'
import type { MonthlyCardData, AlertLevel } from '../../../api/analytics'

// Create a wrapper component with QueryClientProvider
const createWrapper = () => {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
    },
  })
  return ({ children }: { children: React.ReactNode }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  )
}

describe('MonthlyCard', () => {
  // Mock data for a typical month with data
  const mockMonthData: MonthlyCardData = {
    month: 1,
    month_name: 'Enero',
    revenue: 2500000,
    revenue_formatted: '$2.500.000',
    transaction_count: 750,
    avg_transaction: 3333.33,
    growth_pct: 15.5,
    growth_direction: 'up',
    alert_level: 'success',
    has_data: true,
  }

  const mockOnClick = vi.fn()

  beforeEach(() => {
    mockOnClick.mockClear()
  })

  // ==========================================================================
  // Task 8.1: Test MonthlyCard renders correctly with various data
  // ==========================================================================

  it('should render month name in Spanish', () => {
    render(
      <MonthlyCard
        monthData={mockMonthData}
        isCurrentMonth={false}
        onClick={mockOnClick}
      />,
      { wrapper: createWrapper() }
    )

    expect(screen.getByText('Enero')).toBeInTheDocument()
  })

  it('should render revenue with Chilean formatting (AC#2)', () => {
    render(
      <MonthlyCard
        monthData={mockMonthData}
        isCurrentMonth={false}
        onClick={mockOnClick}
      />,
      { wrapper: createWrapper() }
    )

    expect(screen.getByText('$2.500.000')).toBeInTheDocument()
  })

  it('should render different months correctly', () => {
    const julyData: MonthlyCardData = {
      ...mockMonthData,
      month: 7,
      month_name: 'Julio',
      revenue_formatted: '$3.100.000',
    }

    render(
      <MonthlyCard
        monthData={julyData}
        isCurrentMonth={false}
        onClick={mockOnClick}
      />,
      { wrapper: createWrapper() }
    )

    expect(screen.getByText('Julio')).toBeInTheDocument()
    expect(screen.getByText('$3.100.000')).toBeInTheDocument()
  })

  // ==========================================================================
  // Task 8.2: Test growth arrow color logic (positive=green, negative=red)
  // ==========================================================================

  it('should display green arrow for positive growth (AC#2)', () => {
    render(
      <MonthlyCard
        monthData={mockMonthData}
        isCurrentMonth={false}
        onClick={mockOnClick}
      />,
      { wrapper: createWrapper() }
    )

    // Check for positive growth percentage text
    expect(screen.getByText('+15,5%')).toBeInTheDocument()

    // Verify green color
    const growthElement = screen.getByText('+15,5%')
    expect(growthElement.className).toContain('text-green')
  })

  it('should display red arrow for negative growth (AC#2)', () => {
    const negativeData: MonthlyCardData = {
      ...mockMonthData,
      growth_pct: -8.2,
      growth_direction: 'down',
      alert_level: 'warning',
    }

    render(
      <MonthlyCard
        monthData={negativeData}
        isCurrentMonth={false}
        onClick={mockOnClick}
      />,
      { wrapper: createWrapper() }
    )

    expect(screen.getByText('-8,2%')).toBeInTheDocument()

    const growthElement = screen.getByText('-8,2%')
    expect(growthElement.className).toContain('text-red')
  })

  it('should display gray dash for flat growth', () => {
    const flatData: MonthlyCardData = {
      ...mockMonthData,
      growth_pct: 0,
      growth_direction: 'flat',
    }

    render(
      <MonthlyCard
        monthData={flatData}
        isCurrentMonth={false}
        onClick={mockOnClick}
      />,
      { wrapper: createWrapper() }
    )

    expect(screen.getByText('+0,0%')).toBeInTheDocument()
  })

  it('should display placeholder when no growth data', () => {
    const noGrowthData: MonthlyCardData = {
      ...mockMonthData,
      growth_pct: null,
      growth_direction: null,
    }

    render(
      <MonthlyCard
        monthData={noGrowthData}
        isCurrentMonth={false}
        onClick={mockOnClick}
      />,
      { wrapper: createWrapper() }
    )

    expect(screen.getByText('--')).toBeInTheDocument()
  })

  // ==========================================================================
  // Task 8.3: Test alert level badge mapping
  // ==========================================================================

  it('should display success badge for success alert level (AC#2)', () => {
    render(
      <MonthlyCard
        monthData={mockMonthData}
        isCurrentMonth={false}
        onClick={mockOnClick}
      />,
      { wrapper: createWrapper() }
    )

    expect(screen.getByText('✅')).toBeInTheDocument()
  })

  it('should display warning badge for warning alert level (AC#2)', () => {
    const warningData: MonthlyCardData = {
      ...mockMonthData,
      alert_level: 'warning' as AlertLevel,
    }

    render(
      <MonthlyCard
        monthData={warningData}
        isCurrentMonth={false}
        onClick={mockOnClick}
      />,
      { wrapper: createWrapper() }
    )

    expect(screen.getByText('⚠️')).toBeInTheDocument()
  })

  it('should display critical badge for critical alert level (AC#2)', () => {
    const criticalData: MonthlyCardData = {
      ...mockMonthData,
      alert_level: 'critical' as AlertLevel,
    }

    render(
      <MonthlyCard
        monthData={criticalData}
        isCurrentMonth={false}
        onClick={mockOnClick}
      />,
      { wrapper: createWrapper() }
    )

    expect(screen.getByText('❌')).toBeInTheDocument()
  })

  // ==========================================================================
  // Task 8.4: Test Chilean number formatting
  // ==========================================================================

  it('should format large numbers with Chilean thousands separator', () => {
    const largeRevenueData: MonthlyCardData = {
      ...mockMonthData,
      revenue_formatted: '$12.345.678',
    }

    render(
      <MonthlyCard
        monthData={largeRevenueData}
        isCurrentMonth={false}
        onClick={mockOnClick}
      />,
      { wrapper: createWrapper() }
    )

    expect(screen.getByText('$12.345.678')).toBeInTheDocument()
  })

  it('should format percentage with comma decimal separator', () => {
    const preciseGrowthData: MonthlyCardData = {
      ...mockMonthData,
      growth_pct: 12.34,
      growth_direction: 'up',
    }

    render(
      <MonthlyCard
        monthData={preciseGrowthData}
        isCurrentMonth={false}
        onClick={mockOnClick}
      />,
      { wrapper: createWrapper() }
    )

    // Should show "+12,3%" (rounded to 1 decimal)
    expect(screen.getByText('+12,3%')).toBeInTheDocument()
  })

  // ==========================================================================
  // Task 8.5: Test "no data" state rendering
  // ==========================================================================

  it('should display "Sin datos" when has_data is false (AC#2)', () => {
    const noDataMonth: MonthlyCardData = {
      ...mockMonthData,
      has_data: false,
    }

    render(
      <MonthlyCard
        monthData={noDataMonth}
        isCurrentMonth={false}
        onClick={mockOnClick}
      />,
      { wrapper: createWrapper() }
    )

    expect(screen.getByText('Sin datos')).toBeInTheDocument()
    expect(screen.queryByText('$2.500.000')).not.toBeInTheDocument()
  })

  it('should still show month name when no data', () => {
    const noDataMonth: MonthlyCardData = {
      ...mockMonthData,
      month_name: 'Febrero',
      has_data: false,
    }

    render(
      <MonthlyCard
        monthData={noDataMonth}
        isCurrentMonth={false}
        onClick={mockOnClick}
      />,
      { wrapper: createWrapper() }
    )

    expect(screen.getByText('Febrero')).toBeInTheDocument()
  })

  it('should not be clickable when no data', () => {
    const noDataMonth: MonthlyCardData = {
      ...mockMonthData,
      has_data: false,
    }

    render(
      <MonthlyCard
        monthData={noDataMonth}
        isCurrentMonth={false}
        onClick={mockOnClick}
      />,
      { wrapper: createWrapper() }
    )

    // No data state renders a div, not a button
    expect(screen.queryByRole('button')).not.toBeInTheDocument()
  })

  // ==========================================================================
  // Navigation Tests (AC#4)
  // ==========================================================================

  it('should call onClick with month number when clicked (AC#4)', () => {
    render(
      <MonthlyCard
        monthData={mockMonthData}
        isCurrentMonth={false}
        onClick={mockOnClick}
      />,
      { wrapper: createWrapper() }
    )

    const card = screen.getByRole('button')
    fireEvent.click(card)

    expect(mockOnClick).toHaveBeenCalledWith(1) // January = month 1
    expect(mockOnClick).toHaveBeenCalledTimes(1)
  })

  it('should call onClick with correct month for different months', () => {
    const decemberData: MonthlyCardData = {
      ...mockMonthData,
      month: 12,
      month_name: 'Diciembre',
    }

    render(
      <MonthlyCard
        monthData={decemberData}
        isCurrentMonth={false}
        onClick={mockOnClick}
      />,
      { wrapper: createWrapper() }
    )

    const card = screen.getByRole('button')
    fireEvent.click(card)

    expect(mockOnClick).toHaveBeenCalledWith(12)
  })

  // ==========================================================================
  // Current Month Highlighting Tests
  // ==========================================================================

  it('should highlight current month with ring styling', () => {
    render(
      <MonthlyCard
        monthData={mockMonthData}
        isCurrentMonth={true}
        onClick={mockOnClick}
      />,
      { wrapper: createWrapper() }
    )

    const card = screen.getByRole('button')
    expect(card.className).toContain('ring-2')
    expect(card.className).toContain('ring-sky-500')
  })

  it('should show "Mes actual" text for current month', () => {
    render(
      <MonthlyCard
        monthData={mockMonthData}
        isCurrentMonth={true}
        onClick={mockOnClick}
      />,
      { wrapper: createWrapper() }
    )

    expect(screen.getByText('Mes actual')).toBeInTheDocument()
  })

  it('should NOT show "Mes actual" text for non-current months', () => {
    render(
      <MonthlyCard
        monthData={mockMonthData}
        isCurrentMonth={false}
        onClick={mockOnClick}
      />,
      { wrapper: createWrapper() }
    )

    expect(screen.queryByText('Mes actual')).not.toBeInTheDocument()
  })

  // ==========================================================================
  // Styling and Accessibility Tests
  // ==========================================================================

  it('should have hover styling', () => {
    render(
      <MonthlyCard
        monthData={mockMonthData}
        isCurrentMonth={false}
        onClick={mockOnClick}
      />,
      { wrapper: createWrapper() }
    )

    const card = screen.getByRole('button')
    expect(card.className).toContain('hover:shadow-md')
  })

  it('should have button type attribute', () => {
    render(
      <MonthlyCard
        monthData={mockMonthData}
        isCurrentMonth={false}
        onClick={mockOnClick}
      />,
      { wrapper: createWrapper() }
    )

    const card = screen.getByRole('button')
    expect(card).toHaveAttribute('type', 'button')
  })
})
