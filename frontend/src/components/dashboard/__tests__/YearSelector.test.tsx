/**
 * YearSelector Component Tests
 * Story 5.6: Hybrid Time Granularity Navigation (AC#6)
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { YearSelector, YearSelectorCompact } from '../YearSelector'

describe('YearSelector', () => {
  const mockOnYearChange = vi.fn()
  const currentYear = new Date().getFullYear()

  beforeEach(() => {
    mockOnYearChange.mockClear()
  })

  // ==========================================================================
  // AC#6: Year Selector Display Tests
  // ==========================================================================

  it('should render with label and dropdown', () => {
    render(
      <YearSelector
        selectedYear={currentYear}
        onYearChange={mockOnYearChange}
      />
    )

    expect(screen.getByText('Año:')).toBeInTheDocument()
    expect(screen.getByRole('combobox')).toBeInTheDocument()
  })

  it('should show current year as selected', () => {
    render(
      <YearSelector
        selectedYear={currentYear}
        onYearChange={mockOnYearChange}
      />
    )

    const select = screen.getByRole('combobox')
    expect(select).toHaveValue(String(currentYear))
  })

  it('should show default 3 years (current and 2 previous)', () => {
    render(
      <YearSelector
        selectedYear={currentYear}
        onYearChange={mockOnYearChange}
      />
    )

    expect(screen.getByText(String(currentYear))).toBeInTheDocument()
    expect(screen.getByText(String(currentYear - 1))).toBeInTheDocument()
    expect(screen.getByText(String(currentYear - 2))).toBeInTheDocument()
  })

  // ==========================================================================
  // AC#6: Year Selection Tests
  // ==========================================================================

  it('should call onYearChange when year is selected', () => {
    render(
      <YearSelector
        selectedYear={currentYear}
        onYearChange={mockOnYearChange}
      />
    )

    fireEvent.change(screen.getByRole('combobox'), {
      target: { value: String(currentYear - 1) },
    })

    expect(mockOnYearChange).toHaveBeenCalledWith(currentYear - 1)
  })

  // ==========================================================================
  // AC#6: Years Without Data Tests
  // ==========================================================================

  it('should mark years without data as "Sin datos"', () => {
    render(
      <YearSelector
        selectedYear={currentYear}
        onYearChange={mockOnYearChange}
        yearsWithData={[currentYear]} // Only current year has data
      />
    )

    // Check that other years have "Sin datos" marker
    const options = screen.getAllByRole('option')
    const yearWithoutData = options.find(opt =>
      opt.textContent?.includes(String(currentYear - 1)) &&
      opt.textContent?.includes('Sin datos')
    )
    expect(yearWithoutData).toBeDefined()
  })

  it('should NOT mark years with data', () => {
    render(
      <YearSelector
        selectedYear={currentYear}
        onYearChange={mockOnYearChange}
        yearsWithData={[currentYear, currentYear - 1]}
      />
    )

    const currentYearOption = screen.getByRole('option', { name: String(currentYear) })
    expect(currentYearOption.textContent).not.toContain('Sin datos')
  })

  // ==========================================================================
  // Custom Configuration Tests
  // ==========================================================================

  it('should respect custom availableYears', () => {
    render(
      <YearSelector
        selectedYear={2020}
        onYearChange={mockOnYearChange}
        availableYears={[2020, 2019, 2018, 2017]}
      />
    )

    expect(screen.getByRole('option', { name: '2020' })).toBeInTheDocument()
    expect(screen.getByRole('option', { name: '2017' })).toBeInTheDocument()
    expect(screen.queryByRole('option', { name: String(currentYear) })).not.toBeInTheDocument()
  })

  it('should respect custom yearRange', () => {
    render(
      <YearSelector
        selectedYear={currentYear}
        onYearChange={mockOnYearChange}
        yearRange={5}
      />
    )

    const options = screen.getAllByRole('option')
    expect(options.length).toBe(5)
  })

  // ==========================================================================
  // Accessibility Tests
  // ==========================================================================

  it('should have proper aria-label', () => {
    render(
      <YearSelector
        selectedYear={currentYear}
        onYearChange={mockOnYearChange}
      />
    )

    expect(screen.getByRole('combobox')).toHaveAttribute('aria-label', 'Seleccionar año')
  })

  it('should have associated label', () => {
    render(
      <YearSelector
        selectedYear={currentYear}
        onYearChange={mockOnYearChange}
      />
    )

    const label = screen.getByText('Año:')
    const select = screen.getByRole('combobox')
    expect(label).toHaveAttribute('for', 'year-selector')
    expect(select).toHaveAttribute('id', 'year-selector')
  })
})

describe('YearSelectorCompact', () => {
  const mockOnYearChange = vi.fn()
  const currentYear = new Date().getFullYear()

  beforeEach(() => {
    mockOnYearChange.mockClear()
  })

  it('should render without label (compact version)', () => {
    render(
      <YearSelectorCompact
        selectedYear={currentYear}
        onYearChange={mockOnYearChange}
      />
    )

    expect(screen.queryByText('Año:')).not.toBeInTheDocument()
    expect(screen.getByRole('combobox')).toBeInTheDocument()
  })

  it('should call onYearChange when year is selected', () => {
    render(
      <YearSelectorCompact
        selectedYear={currentYear}
        onYearChange={mockOnYearChange}
      />
    )

    fireEvent.change(screen.getByRole('combobox'), {
      target: { value: String(currentYear - 1) },
    })

    expect(mockOnYearChange).toHaveBeenCalledWith(currentYear - 1)
  })

  it('should use shorter marker for years without data', () => {
    render(
      <YearSelectorCompact
        selectedYear={currentYear}
        onYearChange={mockOnYearChange}
        yearsWithData={[currentYear]}
      />
    )

    const options = screen.getAllByRole('option')
    const yearWithoutData = options.find(opt =>
      opt.textContent?.includes(String(currentYear - 1)) &&
      opt.textContent?.includes('∅')
    )
    expect(yearWithoutData).toBeDefined()
  })
})
