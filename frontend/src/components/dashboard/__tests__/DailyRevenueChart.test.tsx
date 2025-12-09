/**
 * DailyRevenueChart Component Tests
 * Story 5.4: Monthly Dashboard Frontend UI (Task 9)
 *
 * Tests for:
 * - AC#2: Daily Revenue Chart (X-axis days, Y-axis revenue, tooltip)
 * - Best/worst day highlighting
 * - Empty state handling
 */

import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import { DailyRevenueChart } from '../DailyRevenueChart'
import type { DailyDataPoint } from '../../../api/analytics'

// Mock recharts to avoid rendering issues in tests
vi.mock('recharts', () => ({
  ResponsiveContainer: ({ children }: { children: React.ReactNode }) => <div data-testid="responsive-container">{children}</div>,
  LineChart: ({ children }: { children: React.ReactNode }) => <div data-testid="line-chart">{children}</div>,
  Line: () => <div data-testid="line" />,
  XAxis: () => <div data-testid="x-axis" />,
  YAxis: () => <div data-testid="y-axis" />,
  CartesianGrid: () => <div data-testid="cartesian-grid" />,
  Tooltip: () => <div data-testid="tooltip" />,
  ReferenceDot: ({ x, y, fill }: { x: number; y: number; fill: string }) => (
    <div data-testid={`reference-dot-${fill}`} data-x={x} data-y={y} />
  ),
}))

describe('DailyRevenueChart', () => {
  // Mock data for a typical month with daily data
  const mockDailyData: DailyDataPoint[] = [
    {
      date: '2025-12-01',
      day_of_week: 'Lunes',
      revenue: 150000,
      revenue_formatted: '$150.000',
      transactions: 45,
      avg_ticket: 3333.33,
      vs_prev_day_pct: null,
      alert_level: 'success',
      has_data: true,
    },
    {
      date: '2025-12-02',
      day_of_week: 'Martes',
      revenue: 180000,
      revenue_formatted: '$180.000',
      transactions: 52,
      avg_ticket: 3461.54,
      vs_prev_day_pct: 20.0,
      alert_level: 'success',
      has_data: true,
    },
    {
      date: '2025-12-03',
      day_of_week: 'Miércoles',
      revenue: 120000,
      revenue_formatted: '$120.000',
      transactions: 38,
      avg_ticket: 3157.89,
      vs_prev_day_pct: -33.3,
      alert_level: 'warning',
      has_data: true,
    },
    {
      date: '2025-12-04',
      day_of_week: 'Jueves',
      revenue: 200000,
      revenue_formatted: '$200.000',
      transactions: 58,
      avg_ticket: 3448.28,
      vs_prev_day_pct: 66.7,
      alert_level: 'success',
      has_data: true,
    },
    {
      date: '2025-12-05',
      day_of_week: 'Viernes',
      revenue: 90000,
      revenue_formatted: '$90.000',
      transactions: 28,
      avg_ticket: 3214.29,
      vs_prev_day_pct: -55.0,
      alert_level: 'critical',
      has_data: true,
    },
  ]

  // ==========================================================================
  // Task 9.1: Test DailyRevenueChart renders chart components
  // ==========================================================================

  it('should render the chart container (AC#2)', () => {
    render(<DailyRevenueChart data={mockDailyData} year={2025} month={12} />)

    expect(screen.getByTestId('responsive-container')).toBeInTheDocument()
    expect(screen.getByTestId('line-chart')).toBeInTheDocument()
  })

  it('should render chart axis components', () => {
    render(<DailyRevenueChart data={mockDailyData} year={2025} month={12} />)

    expect(screen.getByTestId('x-axis')).toBeInTheDocument()
    expect(screen.getByTestId('y-axis')).toBeInTheDocument()
    expect(screen.getByTestId('cartesian-grid')).toBeInTheDocument()
  })

  it('should render the line component', () => {
    render(<DailyRevenueChart data={mockDailyData} year={2025} month={12} />)

    expect(screen.getByTestId('line')).toBeInTheDocument()
  })

  // ==========================================================================
  // Task 9.2: Test best/worst day highlighting
  // ==========================================================================

  it('should highlight best day with green dot (AC#2)', () => {
    render(<DailyRevenueChart data={mockDailyData} year={2025} month={12} />)

    // Best day is December 4 with $200,000
    const bestDayDot = screen.getByTestId('reference-dot-#22c55e')
    expect(bestDayDot).toBeInTheDocument()
    expect(bestDayDot).toHaveAttribute('data-x', '4') // Day 4
    expect(bestDayDot).toHaveAttribute('data-y', '200000') // Revenue
  })

  it('should highlight worst day with red dot (AC#2)', () => {
    render(<DailyRevenueChart data={mockDailyData} year={2025} month={12} />)

    // Worst day is December 5 with $90,000
    const worstDayDot = screen.getByTestId('reference-dot-#ef4444')
    expect(worstDayDot).toBeInTheDocument()
    expect(worstDayDot).toHaveAttribute('data-x', '5') // Day 5
    expect(worstDayDot).toHaveAttribute('data-y', '90000') // Revenue
  })

  it('should display legend for best/worst days', () => {
    render(<DailyRevenueChart data={mockDailyData} year={2025} month={12} />)

    // Legend text should be present
    expect(screen.getByText(/Mejor día/)).toBeInTheDocument()
    expect(screen.getByText(/Peor día/)).toBeInTheDocument()
  })

  // ==========================================================================
  // Task 9.3: Test empty state handling
  // ==========================================================================

  it('should display empty state when no data (AC#2)', () => {
    const emptyData: DailyDataPoint[] = []

    render(<DailyRevenueChart data={emptyData} year={2025} month={12} />)

    expect(screen.getByText('Sin datos para mostrar')).toBeInTheDocument()
  })

  it('should display empty state when all days have no data', () => {
    const noDataDays: DailyDataPoint[] = mockDailyData.map(d => ({
      ...d,
      has_data: false,
      revenue: 0,
    }))

    render(<DailyRevenueChart data={noDataDays} year={2025} month={12} />)

    expect(screen.getByText('Sin datos para mostrar')).toBeInTheDocument()
  })

  // ==========================================================================
  // Task 9.4: Test with single data point (no worst day)
  // ==========================================================================

  it('should not show worst day when only one data point with data', () => {
    const singleDayData: DailyDataPoint[] = [
      {
        date: '2025-12-01',
        day_of_week: 'Lunes',
        revenue: 150000,
        revenue_formatted: '$150.000',
        transactions: 45,
        avg_ticket: 3333.33,
        vs_prev_day_pct: null,
        alert_level: 'success',
        has_data: true,
      },
    ]

    render(<DailyRevenueChart data={singleDayData} year={2025} month={12} />)

    // Should only show best day, not worst
    expect(screen.getByText(/Mejor día/)).toBeInTheDocument()
    expect(screen.queryByText(/Peor día/)).not.toBeInTheDocument()
  })

  // ==========================================================================
  // Task 9.5: Test date formatting in legend
  // ==========================================================================

  it('should show day/month format in legend', () => {
    render(<DailyRevenueChart data={mockDailyData} year={2025} month={12} />)

    // Best day legend should show "4/12" format
    expect(screen.getByText(/4\/12/)).toBeInTheDocument()
    // Worst day legend should show "5/12" format
    expect(screen.getByText(/5\/12/)).toBeInTheDocument()
  })

  it('should show revenue in legend', () => {
    render(<DailyRevenueChart data={mockDailyData} year={2025} month={12} />)

    // Best day revenue in legend
    expect(screen.getByText(/\$200\.000/)).toBeInTheDocument()
    // Worst day revenue in legend
    expect(screen.getByText(/\$90\.000/)).toBeInTheDocument()
  })
})
