/**
 * LocationBreakdownPanel Component Tests
 * Story 5.5: Location Breakdown Panel Multi-Location Support (Task 8)
 * Updated from Story 3.6 to include new features: chart, selectedLocationId, showChart
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { LocationBreakdownPanel } from '../LocationBreakdownPanel'
import type { LocationMetrics } from '../../../api/analytics'

// Mock Recharts to avoid SVG rendering issues in tests
vi.mock('recharts', () => ({
  ResponsiveContainer: ({ children }: { children: React.ReactNode }) => (
    <div data-testid="responsive-container">{children}</div>
  ),
  BarChart: ({ children }: { children: React.ReactNode }) => (
    <div data-testid="bar-chart">{children}</div>
  ),
  Bar: () => <div data-testid="bar" />,
  XAxis: () => <div />,
  YAxis: () => <div />,
  Tooltip: () => <div />,
  Cell: () => <div />,
  LabelList: () => <div />,
}))

describe('LocationBreakdownPanel', () => {
  const mockLocations: LocationMetrics[] = [
    {
      id: 1,
      name: 'Casa Matriz',
      is_primary: true,
      revenue: 2500000,
      transaction_count: 750,
      avg_transaction: 3333.33,
      growth_pct: 15.0,
    },
    {
      id: 2,
      name: 'Sucursal Las Condes',
      is_primary: false,
      revenue: 1500000,
      transaction_count: 450,
      avg_transaction: 3333.33,
      growth_pct: 10.0,
    },
    {
      id: 3,
      name: 'Sucursal Providencia',
      is_primary: false,
      revenue: 1000000,
      transaction_count: 300,
      avg_transaction: 3333.33,
      growth_pct: 8.0,
    },
  ]

  const mockOnLocationClick = vi.fn()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('should render all locations', () => {
    render(
      <LocationBreakdownPanel
        locations={mockLocations}
        onLocationClick={mockOnLocationClick}
      />
    )

    expect(screen.getByText('Casa Matriz')).toBeInTheDocument()
    expect(screen.getByText('Sucursal Las Condes')).toBeInTheDocument()
    expect(screen.getByText('Sucursal Providencia')).toBeInTheDocument()
  })

  it('should NOT render when location_count < 2 (AC#1, AC#7)', () => {
    const { container } = render(
      <LocationBreakdownPanel
        locations={[mockLocations[0]]}
        onLocationClick={mockOnLocationClick}
      />
    )

    // Panel should not render at all
    expect(container.firstChild).toBeNull()
  })

  it('should NOT render when locations array is empty', () => {
    const { container } = render(
      <LocationBreakdownPanel locations={[]} onLocationClick={mockOnLocationClick} />
    )

    expect(container.firstChild).toBeNull()
  })

  it('should display panel title and description', () => {
    render(
      <LocationBreakdownPanel
        locations={mockLocations}
        onLocationClick={mockOnLocationClick}
      />
    )

    expect(screen.getByText('Rendimiento por Ubicación')).toBeInTheDocument()
    expect(
      screen.getByText('Haz clic en una ubicación para ver sus métricas detalladas')
    ).toBeInTheDocument()
  })

  it('should display location count', () => {
    render(
      <LocationBreakdownPanel
        locations={mockLocations}
        onLocationClick={mockOnLocationClick}
      />
    )

    expect(screen.getByText('3 ubicaciones')).toBeInTheDocument()
  })

  it('should sort locations with primary first (AC#6)', () => {
    // Shuffle locations to test sorting
    const shuffled = [mockLocations[2], mockLocations[1], mockLocations[0]]

    render(
      <LocationBreakdownPanel
        locations={shuffled}
        onLocationClick={mockOnLocationClick}
      />
    )

    // Get all location names in order
    const locationCards = screen.getAllByRole('button')

    // First card should be the primary location
    expect(locationCards[0]).toHaveTextContent('Casa Matriz')
    expect(locationCards[0]).toHaveTextContent('Principal')
  })

  it('should sort non-primary locations by revenue descending (AC#6)', () => {
    // All non-primary locations with different revenues
    const nonPrimaryLocations: LocationMetrics[] = [
      { ...mockLocations[1], id: 2, name: 'Low Revenue', revenue: 500000, is_primary: false },
      { ...mockLocations[2], id: 3, name: 'High Revenue', revenue: 2000000, is_primary: false },
      { ...mockLocations[0], id: 1, name: 'Primary', revenue: 1000000, is_primary: true },
    ]

    render(
      <LocationBreakdownPanel
        locations={nonPrimaryLocations}
        onLocationClick={mockOnLocationClick}
      />
    )

    const locationCards = screen.getAllByRole('button')

    // Order should be: Primary (is_primary), High Revenue, Low Revenue
    expect(locationCards[0]).toHaveTextContent('Primary')
    expect(locationCards[1]).toHaveTextContent('High Revenue')
    expect(locationCards[2]).toHaveTextContent('Low Revenue')
  })

  it('should use responsive grid layout', () => {
    render(
      <LocationBreakdownPanel
        locations={mockLocations}
        onLocationClick={mockOnLocationClick}
      />
    )

    // Check grid container has responsive classes
    const gridContainer = screen.getAllByRole('button')[0].parentElement
    expect(gridContainer?.className).toContain('grid')
    expect(gridContainer?.className).toContain('grid-cols-1') // Mobile
    expect(gridContainer?.className).toContain('md:grid-cols-2') // Tablet
    expect(gridContainer?.className).toContain('lg:grid-cols-3') // Desktop
  })

  // New tests for Story 5.5 features

  it('should calculate and pass rank to LocationCards', () => {
    render(
      <LocationBreakdownPanel
        locations={mockLocations}
        onLocationClick={mockOnLocationClick}
      />
    )

    // Check rank badges exist (rendered by LocationCard)
    expect(screen.getByText('#1')).toBeInTheDocument()
    expect(screen.getByText('#2')).toBeInTheDocument()
    expect(screen.getByText('#3')).toBeInTheDocument()
  })

  it('should calculate revenue percentage for each location', () => {
    render(
      <LocationBreakdownPanel
        locations={mockLocations}
        onLocationClick={mockOnLocationClick}
      />
    )

    // Total revenue = 2500000 + 1500000 + 1000000 = 5000000
    // Casa Matriz = 50%, Las Condes = 30%, Providencia = 20%
    expect(screen.getByText('50.0% del total')).toBeInTheDocument()
    expect(screen.getByText('30.0% del total')).toBeInTheDocument()
    expect(screen.getByText('20.0% del total')).toBeInTheDocument()
  })

  it('should pass selectedLocationId to LocationCards', () => {
    render(
      <LocationBreakdownPanel
        locations={mockLocations}
        selectedLocationId={2}
        onLocationClick={mockOnLocationClick}
      />
    )

    // The selected card (id=2) should have selected styling
    const selectedCard = screen.getByTestId('location-card-2')
    expect(selectedCard).toHaveClass('bg-sky-50')
    expect(selectedCard).toHaveClass('border-sky-500')
  })

  it('should render comparison chart by default (AC#8)', async () => {
    render(
      <LocationBreakdownPanel
        locations={mockLocations}
        onLocationClick={mockOnLocationClick}
        showChart={true}
      />
    )

    // Chart should be rendered (hidden on mobile via CSS, but present in DOM)
    // Wait for lazy-loaded component to render
    await waitFor(() => {
      expect(screen.getByText('Comparativa de Ingresos por Ubicación')).toBeInTheDocument()
    })
  })

  it('should NOT render comparison chart when showChart=false', () => {
    render(
      <LocationBreakdownPanel
        locations={mockLocations}
        onLocationClick={mockOnLocationClick}
        showChart={false}
      />
    )

    // Chart should not be rendered
    expect(screen.queryByText('Comparativa de Ingresos por Ubicación')).not.toBeInTheDocument()
  })

  it('should have location icon in title', () => {
    render(
      <LocationBreakdownPanel
        locations={mockLocations}
        onLocationClick={mockOnLocationClick}
      />
    )

    // Check for SVG icon in header
    const titleElement = screen.getByText('Rendimiento por Ubicación').parentElement
    const svgIcon = titleElement?.querySelector('svg')
    expect(svgIcon).toBeInTheDocument()
  })
})
