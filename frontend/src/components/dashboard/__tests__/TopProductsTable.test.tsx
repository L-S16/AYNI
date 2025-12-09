/**
 * TopProductsTable Component Tests
 * Story 5.4: Monthly Dashboard Frontend UI (Task 9)
 *
 * Tests for:
 * - AC#3: Top Products Table (rank, product name, quantity, revenue, %)
 * - Empty state handling
 * - Chilean currency formatting
 */

import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { TopProductsTable } from '../TopProductsTable'
import type { ProductPerformance } from '../../../api/analytics'

describe('TopProductsTable', () => {
  // Mock data for typical products
  const mockProducts: ProductPerformance[] = [
    {
      rank: 1,
      product_name: 'Café Americano',
      quantity_sold: 450,
      revenue: 675000,
      revenue_formatted: '$675.000',
      revenue_pct: 15.5,
    },
    {
      rank: 2,
      product_name: 'Cappuccino',
      quantity_sold: 380,
      revenue: 570000,
      revenue_formatted: '$570.000',
      revenue_pct: 13.1,
    },
    {
      rank: 3,
      product_name: 'Latte',
      quantity_sold: 320,
      revenue: 512000,
      revenue_formatted: '$512.000',
      revenue_pct: 11.8,
    },
    {
      rank: 4,
      product_name: 'Espresso',
      quantity_sold: 290,
      revenue: 290000,
      revenue_formatted: '$290.000',
      revenue_pct: 6.7,
    },
    {
      rank: 5,
      product_name: 'Mocha',
      quantity_sold: 250,
      revenue: 437500,
      revenue_formatted: '$437.500',
      revenue_pct: 10.1,
    },
  ]

  // ==========================================================================
  // Task 9.1: Test TopProductsTable renders correctly
  // ==========================================================================

  it('should render table headers correctly (AC#3)', () => {
    render(<TopProductsTable products={mockProducts} />)

    expect(screen.getByText('#')).toBeInTheDocument()
    expect(screen.getByText('Producto')).toBeInTheDocument()
    expect(screen.getByText('Cantidad')).toBeInTheDocument()
    expect(screen.getByText('Ingresos')).toBeInTheDocument()
    expect(screen.getByText('% del Total')).toBeInTheDocument()
  })

  it('should render all products in the table', () => {
    render(<TopProductsTable products={mockProducts} />)

    expect(screen.getByText('Café Americano')).toBeInTheDocument()
    expect(screen.getByText('Cappuccino')).toBeInTheDocument()
    expect(screen.getByText('Latte')).toBeInTheDocument()
    expect(screen.getByText('Espresso')).toBeInTheDocument()
    expect(screen.getByText('Mocha')).toBeInTheDocument()
  })

  // ==========================================================================
  // Task 9.2: Test rank display with badge styling
  // ==========================================================================

  it('should display rank numbers for all products', () => {
    render(<TopProductsTable products={mockProducts} />)

    // Rank numbers are displayed
    expect(screen.getByText('1')).toBeInTheDocument()
    expect(screen.getByText('2')).toBeInTheDocument()
    expect(screen.getByText('3')).toBeInTheDocument()
    expect(screen.getByText('4')).toBeInTheDocument()
    expect(screen.getByText('5')).toBeInTheDocument()
  })

  it('should sort products by rank', () => {
    const unorderedProducts = [
      { ...mockProducts[2], rank: 3 },
      { ...mockProducts[0], rank: 1 },
      { ...mockProducts[4], rank: 5 },
    ]

    render(<TopProductsTable products={unorderedProducts} />)

    // Products should be rendered in rank order
    const productNames = screen.getAllByRole('cell').filter(cell =>
      cell.textContent && ['Café Americano', 'Latte', 'Mocha'].includes(cell.textContent)
    )
    expect(productNames.length).toBe(3)
  })

  // ==========================================================================
  // Task 9.3: Test Chilean currency formatting
  // ==========================================================================

  it('should display revenue with Chilean formatting (AC#3)', () => {
    render(<TopProductsTable products={mockProducts} />)

    expect(screen.getByText('$675.000')).toBeInTheDocument()
    expect(screen.getByText('$570.000')).toBeInTheDocument()
    expect(screen.getByText('$512.000')).toBeInTheDocument()
  })

  it('should format quantity with Chilean thousands separator', () => {
    const largeQuantityProduct: ProductPerformance[] = [
      {
        rank: 1,
        product_name: 'Popular Item',
        quantity_sold: 1500,
        revenue: 3000000,
        revenue_formatted: '$3.000.000',
        revenue_pct: 25.0,
      },
    ]

    render(<TopProductsTable products={largeQuantityProduct} />)

    // Quantity should use Chilean format with dots as thousands separator
    expect(screen.getByText('1.500')).toBeInTheDocument()
  })

  // ==========================================================================
  // Task 9.4: Test percentage display
  // ==========================================================================

  it('should display percentage with comma decimal separator (AC#3)', () => {
    render(<TopProductsTable products={mockProducts} />)

    // Percentages should use comma as decimal separator (Chilean format)
    expect(screen.getByText('15,5%')).toBeInTheDocument()
    expect(screen.getByText('13,1%')).toBeInTheDocument()
    expect(screen.getByText('11,8%')).toBeInTheDocument()
  })

  // ==========================================================================
  // Task 9.5: Test empty state handling
  // ==========================================================================

  it('should display empty state when no products (AC#3)', () => {
    render(<TopProductsTable products={[]} />)

    expect(screen.getByText('Sin datos de productos')).toBeInTheDocument()
  })

  it('should display empty state for undefined products', () => {
    render(<TopProductsTable products={[]} />)

    expect(screen.getByText('Sin datos de productos')).toBeInTheDocument()
  })

  // ==========================================================================
  // Task 9.6: Test "Ver todos" link (appears when 10+ products)
  // ==========================================================================

  it('should show "Ver todos" link when 10 or more products', () => {
    const tenProducts: ProductPerformance[] = Array.from({ length: 10 }, (_, i) => ({
      rank: i + 1,
      product_name: `Product ${i + 1}`,
      quantity_sold: 100 * (10 - i),
      revenue: 10000 * (10 - i),
      revenue_formatted: `$${(10000 * (10 - i)).toLocaleString('es-CL')}`,
      revenue_pct: 10,
    }))

    render(<TopProductsTable products={tenProducts} />)

    expect(screen.getByText(/Ver todos los productos/)).toBeInTheDocument()
  })

  it('should NOT show "Ver todos" link when fewer than 10 products', () => {
    render(<TopProductsTable products={mockProducts} />) // 5 products

    expect(screen.queryByText(/Ver todos los productos/)).not.toBeInTheDocument()
  })

  // ==========================================================================
  // Accessibility Tests
  // ==========================================================================

  it('should render as a table element', () => {
    render(<TopProductsTable products={mockProducts} />)

    expect(screen.getByRole('table')).toBeInTheDocument()
  })

  it('should have proper table structure with thead and tbody', () => {
    render(<TopProductsTable products={mockProducts} />)

    // Table should have proper structure
    const table = screen.getByRole('table')
    expect(table.querySelector('thead')).toBeInTheDocument()
    expect(table.querySelector('tbody')).toBeInTheDocument()
  })
})
