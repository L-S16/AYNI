/**
 * LocationBreakdownPanel Component Tests
 * Story 3.6: Multi-Location Dashboard View Toggle (Task 9 - AC#1, AC#3)
 */

import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import { LocationBreakdownPanel } from '../LocationBreakdownPanel'
import type { LocationMetrics } from '../../../api/analytics'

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

  it('should NOT render when location_count < 2 (AC#3)', () => {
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

  it('should sort locations with primary first (AC#1)', () => {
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
})
