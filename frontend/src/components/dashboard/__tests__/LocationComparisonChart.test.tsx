/**
 * LocationComparisonChart Component Tests
 * Story 5.5: Location Breakdown Panel Multi-Location Support (Task 8)
 * Tests horizontal bar chart comparing revenue across locations (AC#8)
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen } from '@testing-library/react'
import { LocationComparisonChart } from '../LocationComparisonChart'
import type { LocationMetrics } from '../../../api/analytics'

// Extended type with rank and revenue_pct
interface RankedLocation extends LocationMetrics {
  rank: number
  revenue_pct: number
}

// Mock Recharts to avoid SVG rendering issues in tests
vi.mock('recharts', () => ({
  ResponsiveContainer: ({ children, height }: { children: React.ReactNode; height: number }) => (
    <div data-testid="responsive-container" style={{ height }}>{children}</div>
  ),
  BarChart: ({ children, data }: { children: React.ReactNode; data: RankedLocation[] }) => (
    <div data-testid="bar-chart" data-location-count={data?.length || 0}>
      {children}
    </div>
  ),
  Bar: ({ onClick }: { onClick?: (data: unknown, index: number) => void }) => (
    <div data-testid="bar" onClick={() => onClick?.(null, 0)} />
  ),
  XAxis: () => <div data-testid="x-axis" />,
  YAxis: () => <div data-testid="y-axis" />,
  Tooltip: () => <div data-testid="tooltip" />,
  Cell: ({ fill }: { fill: string }) => <div data-testid="cell" data-fill={fill} />,
  LabelList: () => <div data-testid="label-list" />,
}))

describe('LocationComparisonChart', () => {
  const mockRankedLocations: RankedLocation[] = [
    {
      id: 1,
      name: 'Casa Matriz',
      is_primary: true,
      revenue: 2500000,
      transaction_count: 750,
      avg_transaction: 3333.33,
      growth_pct: 15.0,
      rank: 1,
      revenue_pct: 50.0,
    },
    {
      id: 2,
      name: 'Sucursal Las Condes',
      is_primary: false,
      revenue: 1500000,
      transaction_count: 450,
      avg_transaction: 3333.33,
      growth_pct: 10.0,
      rank: 2,
      revenue_pct: 30.0,
    },
    {
      id: 3,
      name: 'Sucursal Providencia',
      is_primary: false,
      revenue: 1000000,
      transaction_count: 300,
      avg_transaction: 3333.33,
      growth_pct: 8.0,
      rank: 3,
      revenue_pct: 20.0,
    },
  ]

  const mockOnLocationClick = vi.fn()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('should render chart title', () => {
    render(
      <LocationComparisonChart
        locations={mockRankedLocations}
        onLocationClick={mockOnLocationClick}
      />
    )

    expect(screen.getByText('Comparativa de Ingresos por Ubicación')).toBeInTheDocument()
  })

  it('should render ResponsiveContainer', () => {
    render(
      <LocationComparisonChart
        locations={mockRankedLocations}
        onLocationClick={mockOnLocationClick}
      />
    )

    expect(screen.getByTestId('responsive-container')).toBeInTheDocument()
  })

  it('should render BarChart with correct location count', () => {
    render(
      <LocationComparisonChart
        locations={mockRankedLocations}
        onLocationClick={mockOnLocationClick}
      />
    )

    const barChart = screen.getByTestId('bar-chart')
    expect(barChart).toHaveAttribute('data-location-count', '3')
  })

  it('should render chart axes', () => {
    render(
      <LocationComparisonChart
        locations={mockRankedLocations}
        onLocationClick={mockOnLocationClick}
      />
    )

    expect(screen.getByTestId('x-axis')).toBeInTheDocument()
    expect(screen.getByTestId('y-axis')).toBeInTheDocument()
  })

  it('should render legend with "Principal" and "Sucursal"', () => {
    render(
      <LocationComparisonChart
        locations={mockRankedLocations}
        onLocationClick={mockOnLocationClick}
      />
    )

    expect(screen.getByText('Principal')).toBeInTheDocument()
    expect(screen.getByText('Sucursal')).toBeInTheDocument()
  })

  it('should render "Seleccionado" in legend when selectedLocationId is set', () => {
    render(
      <LocationComparisonChart
        locations={mockRankedLocations}
        selectedLocationId={2}
        onLocationClick={mockOnLocationClick}
      />
    )

    expect(screen.getByText('Seleccionado')).toBeInTheDocument()
  })

  it('should NOT render "Seleccionado" legend when no location is selected', () => {
    render(
      <LocationComparisonChart
        locations={mockRankedLocations}
        onLocationClick={mockOnLocationClick}
      />
    )

    expect(screen.queryByText('Seleccionado')).not.toBeInTheDocument()
  })

  it('should return null when locations array is empty', () => {
    const { container } = render(
      <LocationComparisonChart locations={[]} onLocationClick={mockOnLocationClick} />
    )

    expect(container.firstChild).toBeNull()
  })

  it('should have container with proper styling', () => {
    const { container } = render(
      <LocationComparisonChart
        locations={mockRankedLocations}
        onLocationClick={mockOnLocationClick}
      />
    )

    const chartContainer = container.firstChild
    expect(chartContainer).toHaveClass('bg-white')
    expect(chartContainer).toHaveClass('rounded-lg')
    expect(chartContainer).toHaveClass('shadow-sm')
  })

  it('should have chart icon in title', () => {
    render(
      <LocationComparisonChart
        locations={mockRankedLocations}
        onLocationClick={mockOnLocationClick}
      />
    )

    const titleElement = screen.getByText('Comparativa de Ingresos por Ubicación').parentElement
    const svgIcon = titleElement?.querySelector('svg')
    expect(svgIcon).toBeInTheDocument()
  })

  it('should dynamically adjust height based on location count', () => {
    // Height calculation: Math.max(200, locations.length * 50)
    // For 3 locations: Math.max(200, 150) = 200
    render(
      <LocationComparisonChart
        locations={mockRankedLocations}
        onLocationClick={mockOnLocationClick}
      />
    )

    const container = screen.getByTestId('responsive-container')
    expect(container.style.height).toBe('200px')
  })

  it('should adjust height for many locations', () => {
    // Create 6 locations (height = 6 * 50 = 300)
    const manyLocations = Array.from({ length: 6 }, (_, i) => ({
      ...mockRankedLocations[0],
      id: i + 1,
      name: `Location ${i + 1}`,
      rank: i + 1,
      revenue_pct: 100 / 6,
    }))

    render(
      <LocationComparisonChart
        locations={manyLocations}
        onLocationClick={mockOnLocationClick}
      />
    )

    const container = screen.getByTestId('responsive-container')
    expect(container.style.height).toBe('300px')
  })
})
