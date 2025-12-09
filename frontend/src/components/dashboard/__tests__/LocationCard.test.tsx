/**
 * LocationCard Component Tests
 * Story 5.5: Location Breakdown Panel Multi-Location Support (Task 8)
 * Updated from Story 3.6 to include new props: rank, revenuePct, isSelected
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { LocationCard } from '../LocationCard'
import type { LocationMetrics } from '../../../api/analytics'

describe('LocationCard', () => {
  const mockLocation: LocationMetrics = {
    id: 1,
    name: 'Casa Matriz',
    is_primary: true,
    revenue: 2500000,
    transaction_count: 750,
    avg_transaction: 3333.33,
    growth_pct: 15.0,
  }

  const mockOnClick = vi.fn()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('should render location name', () => {
    render(<LocationCard location={mockLocation} onClick={mockOnClick} />)

    expect(screen.getByText('Casa Matriz')).toBeInTheDocument()
  })

  it('should display primary badge when is_primary=true (AC#4)', () => {
    render(<LocationCard location={mockLocation} onClick={mockOnClick} />)

    expect(screen.getByText('Principal')).toBeInTheDocument()
  })

  it('should NOT display primary badge when is_primary=false', () => {
    const nonPrimaryLocation = { ...mockLocation, is_primary: false }
    render(<LocationCard location={nonPrimaryLocation} onClick={mockOnClick} />)

    expect(screen.queryByText('Principal')).not.toBeInTheDocument()
  })

  it('should display all metrics correctly', () => {
    render(<LocationCard location={mockLocation} onClick={mockOnClick} />)

    // Check headers
    expect(screen.getByText('Ingresos')).toBeInTheDocument()
    expect(screen.getByText('Transacciones')).toBeInTheDocument()
    expect(screen.getByText('Promedio')).toBeInTheDocument()

    // Check formatted values (Chilean locale)
    expect(screen.getByText(/2\.500\.000/)).toBeInTheDocument() // Revenue
    expect(screen.getByText('750')).toBeInTheDocument() // Transactions
    expect(screen.getByText(/3\.333/)).toBeInTheDocument() // Avg transaction
  })

  it('should display positive growth indicator correctly (AC#2)', () => {
    render(<LocationCard location={mockLocation} onClick={mockOnClick} />)

    // Check for positive growth percentage
    expect(screen.getByText('+15.0%')).toBeInTheDocument()

    // Verify green color (via className check)
    const growthElement = screen.getByText('+15.0%')
    expect(growthElement.className).toContain('text-green')
  })

  it('should display negative growth with warning color for small decline (AC#2)', () => {
    const warningGrowthLocation = { ...mockLocation, growth_pct: -5.2 }
    render(<LocationCard location={warningGrowthLocation} onClick={mockOnClick} />)

    // Check for negative growth percentage
    expect(screen.getByText('-5.2%')).toBeInTheDocument()

    // Verify amber/warning color for -10 to 0 range
    const growthElement = screen.getByText('-5.2%')
    expect(growthElement.className).toContain('text-amber')
  })

  it('should display critical red color for large decline (AC#2)', () => {
    const criticalGrowthLocation = { ...mockLocation, growth_pct: -15.0 }
    render(<LocationCard location={criticalGrowthLocation} onClick={mockOnClick} />)

    // Check for negative growth percentage
    expect(screen.getByText('-15.0%')).toBeInTheDocument()

    // Verify red color for < -10
    const growthElement = screen.getByText('-15.0%')
    expect(growthElement.className).toContain('text-red')
  })

  it('should call onClick with location ID when clicked', () => {
    render(<LocationCard location={mockLocation} onClick={mockOnClick} />)

    const card = screen.getByRole('button')
    fireEvent.click(card)

    expect(mockOnClick).toHaveBeenCalledWith(1)
    expect(mockOnClick).toHaveBeenCalledTimes(1)
  })

  it('should have hover styling', () => {
    render(<LocationCard location={mockLocation} onClick={mockOnClick} />)

    const card = screen.getByRole('button')
    expect(card.className).toContain('hover:shadow-md')
  })

  // New tests for Story 5.5 features

  it('should display rank badge when rank prop is provided (AC#3)', () => {
    render(<LocationCard location={mockLocation} rank={1} onClick={mockOnClick} />)

    expect(screen.getByText('#1')).toBeInTheDocument()
  })

  it('should display gold styling for rank 1 (AC#3)', () => {
    render(<LocationCard location={mockLocation} rank={1} onClick={mockOnClick} />)

    const rankBadge = screen.getByText('#1')
    expect(rankBadge.className).toContain('bg-yellow')
  })

  it('should display silver styling for rank 2 (AC#3)', () => {
    const location2 = { ...mockLocation, id: 2, name: 'Location 2' }
    render(<LocationCard location={location2} rank={2} onClick={mockOnClick} />)

    const rankBadge = screen.getByText('#2')
    expect(rankBadge.className).toContain('bg-gray')
  })

  it('should display bronze styling for rank 3 (AC#3)', () => {
    const location3 = { ...mockLocation, id: 3, name: 'Location 3' }
    render(<LocationCard location={location3} rank={3} onClick={mockOnClick} />)

    const rankBadge = screen.getByText('#3')
    expect(rankBadge.className).toContain('bg-orange')
  })

  it('should display revenue percentage when revenuePct prop is provided', () => {
    render(
      <LocationCard location={mockLocation} revenuePct={45.5} onClick={mockOnClick} />
    )

    expect(screen.getByText('45.5% del total')).toBeInTheDocument()
  })

  it('should display percentage progress bar when revenuePct is provided', () => {
    const { container } = render(
      <LocationCard location={mockLocation} revenuePct={60} onClick={mockOnClick} />
    )

    // Check for progress bar with correct width
    const progressBar = container.querySelector('[style*="width: 60%"]')
    expect(progressBar).toBeInTheDocument()
  })

  it('should apply selected styling when isSelected=true (AC#5)', () => {
    render(
      <LocationCard location={mockLocation} isSelected={true} onClick={mockOnClick} />
    )

    const card = screen.getByRole('button')
    expect(card.className).toContain('border-sky-500')
    expect(card.className).toContain('ring-2')
    expect(card.className).toContain('bg-sky-50')
  })

  it('should show "✓ Seleccionado" text when selected (AC#5)', () => {
    render(
      <LocationCard location={mockLocation} isSelected={true} onClick={mockOnClick} />
    )

    expect(screen.getByText('✓ Seleccionado')).toBeInTheDocument()
  })

  it('should show "Ver detalles →" when not selected', () => {
    render(
      <LocationCard location={mockLocation} isSelected={false} onClick={mockOnClick} />
    )

    expect(screen.getByText('Ver detalles →')).toBeInTheDocument()
  })

  it('should have aria-pressed attribute reflecting selection state', () => {
    const { rerender } = render(
      <LocationCard location={mockLocation} isSelected={true} onClick={mockOnClick} />
    )

    expect(screen.getByRole('button')).toHaveAttribute('aria-pressed', 'true')

    rerender(
      <LocationCard location={mockLocation} isSelected={false} onClick={mockOnClick} />
    )

    expect(screen.getByRole('button')).toHaveAttribute('aria-pressed', 'false')
  })

  it('should have data-testid for testing purposes', () => {
    render(<LocationCard location={mockLocation} onClick={mockOnClick} />)

    expect(screen.getByTestId('location-card-1')).toBeInTheDocument()
  })
})
