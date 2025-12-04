/**
 * LocationCard Component Tests
 * Story 3.6: Multi-Location Dashboard View Toggle (Task 9 - AC#6)
 */

import { describe, it, expect, vi } from 'vitest'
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

  it('should render location name', () => {
    render(<LocationCard location={mockLocation} onClick={mockOnClick} />)

    expect(screen.getByText('Casa Matriz')).toBeInTheDocument()
  })

  it('should display primary badge when is_primary=true', () => {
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

  it('should display positive growth indicator correctly', () => {
    render(<LocationCard location={mockLocation} onClick={mockOnClick} />)

    // Check for positive growth percentage
    expect(screen.getByText('+15.0%')).toBeInTheDocument()

    // Verify green color (via className check)
    const growthElement = screen.getByText('+15.0%')
    expect(growthElement.className).toContain('text-green')
  })

  it('should display negative growth indicator correctly', () => {
    const negativeGrowthLocation = { ...mockLocation, growth_pct: -5.2 }
    render(<LocationCard location={negativeGrowthLocation} onClick={mockOnClick} />)

    // Check for negative growth percentage
    expect(screen.getByText('-5.2%')).toBeInTheDocument()

    // Verify red color
    const growthElement = screen.getByText('-5.2%')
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
})
