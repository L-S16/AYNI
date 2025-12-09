/**
 * MonthSelector Component Tests
 * Story 5.6: Hybrid Time Granularity Navigation (AC#7)
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { MonthSelector, MonthSelectorCompact } from '../MonthSelector'
import { getSpanishMonthName, getSpanishMonthNameShort } from '../../../utils/dashboardUtils'

describe('MonthSelector', () => {
  const mockOnMonthChange = vi.fn()

  beforeEach(() => {
    mockOnMonthChange.mockClear()
  })

  // ==========================================================================
  // AC#7: Month Selector Display Tests
  // ==========================================================================

  it('should render with label and dropdown', () => {
    render(
      <MonthSelector
        selectedMonth={6}
        onMonthChange={mockOnMonthChange}
      />
    )

    expect(screen.getByText('Mes:')).toBeInTheDocument()
    expect(screen.getByRole('combobox')).toBeInTheDocument()
  })

  it('should show selected month', () => {
    render(
      <MonthSelector
        selectedMonth={6}
        onMonthChange={mockOnMonthChange}
      />
    )

    const select = screen.getByRole('combobox')
    expect(select).toHaveValue('6')
  })

  it('should show all 12 Spanish month names', () => {
    render(
      <MonthSelector
        selectedMonth={1}
        onMonthChange={mockOnMonthChange}
      />
    )

    const spanishMonths = [
      'Enero', 'Febrero', 'Marzo', 'Abril',
      'Mayo', 'Junio', 'Julio', 'Agosto',
      'Septiembre', 'Octubre', 'Noviembre', 'Diciembre',
    ]

    spanishMonths.forEach(month => {
      expect(screen.getByRole('option', { name: month })).toBeInTheDocument()
    })
  })

  // ==========================================================================
  // AC#7: Month Selection Tests
  // ==========================================================================

  it('should call onMonthChange when month is selected', () => {
    render(
      <MonthSelector
        selectedMonth={1}
        onMonthChange={mockOnMonthChange}
      />
    )

    fireEvent.change(screen.getByRole('combobox'), {
      target: { value: '12' },
    })

    expect(mockOnMonthChange).toHaveBeenCalledWith(12)
  })

  // ==========================================================================
  // AC#7: Months Without Data Tests
  // ==========================================================================

  it('should mark months without data as "Sin datos"', () => {
    render(
      <MonthSelector
        selectedMonth={1}
        onMonthChange={mockOnMonthChange}
        monthsWithData={[1, 2, 3]} // Only first 3 months have data
      />
    )

    // Month 4 (Abril) should be marked
    const options = screen.getAllByRole('option')
    const aprilOption = options.find(opt =>
      opt.textContent?.includes('Abril') &&
      opt.textContent?.includes('Sin datos')
    )
    expect(aprilOption).toBeDefined()
  })

  it('should NOT mark months with data', () => {
    render(
      <MonthSelector
        selectedMonth={1}
        onMonthChange={mockOnMonthChange}
        monthsWithData={[1, 2, 3]}
      />
    )

    const januaryOption = screen.getByRole('option', { name: 'Enero' })
    expect(januaryOption.textContent).not.toContain('Sin datos')
  })

  // ==========================================================================
  // AC#7: Future Month Disabling Tests
  // ==========================================================================

  it('should disable future months when disableFuture is true', () => {
    const now = new Date()
    const currentMonth = now.getMonth() + 1
    const currentYear = now.getFullYear()

    // Only test if not December
    if (currentMonth < 12) {
      render(
        <MonthSelector
          selectedMonth={currentMonth}
          onMonthChange={mockOnMonthChange}
          disableFuture={true}
          year={currentYear}
        />
      )

      const options = screen.getAllByRole('option')
      const futureMonthOption = options.find(opt => {
        const value = parseInt(opt.getAttribute('value') || '0', 10)
        return value > currentMonth
      })

      if (futureMonthOption) {
        expect(futureMonthOption).toBeDisabled()
        expect(futureMonthOption.textContent).toContain('Futuro')
      }
    }
  })

  it('should NOT disable future months for past years', () => {
    render(
      <MonthSelector
        selectedMonth={6}
        onMonthChange={mockOnMonthChange}
        disableFuture={true}
        year={2020} // Past year
      />
    )

    // All months should be enabled for past years
    const options = screen.getAllByRole('option')
    options.forEach(opt => {
      expect(opt).not.toBeDisabled()
    })
  })

  // ==========================================================================
  // Accessibility Tests
  // ==========================================================================

  it('should have proper aria-label', () => {
    render(
      <MonthSelector
        selectedMonth={1}
        onMonthChange={mockOnMonthChange}
      />
    )

    expect(screen.getByRole('combobox')).toHaveAttribute('aria-label', 'Seleccionar mes')
  })

  it('should have associated label', () => {
    render(
      <MonthSelector
        selectedMonth={1}
        onMonthChange={mockOnMonthChange}
      />
    )

    const label = screen.getByText('Mes:')
    const select = screen.getByRole('combobox')
    expect(label).toHaveAttribute('for', 'month-selector')
    expect(select).toHaveAttribute('id', 'month-selector')
  })
})

describe('MonthSelectorCompact', () => {
  const mockOnMonthChange = vi.fn()

  beforeEach(() => {
    mockOnMonthChange.mockClear()
  })

  it('should render without label (compact version)', () => {
    render(
      <MonthSelectorCompact
        selectedMonth={6}
        onMonthChange={mockOnMonthChange}
      />
    )

    expect(screen.queryByText('Mes:')).not.toBeInTheDocument()
    expect(screen.getByRole('combobox')).toBeInTheDocument()
  })

  it('should call onMonthChange when month is selected', () => {
    render(
      <MonthSelectorCompact
        selectedMonth={1}
        onMonthChange={mockOnMonthChange}
      />
    )

    fireEvent.change(screen.getByRole('combobox'), {
      target: { value: '6' },
    })

    expect(mockOnMonthChange).toHaveBeenCalledWith(6)
  })
})

describe('Utility Functions', () => {
  describe('getSpanishMonthName', () => {
    it('should return correct Spanish month names', () => {
      expect(getSpanishMonthName(1)).toBe('Enero')
      expect(getSpanishMonthName(6)).toBe('Junio')
      expect(getSpanishMonthName(12)).toBe('Diciembre')
    })

    it('should return empty string for invalid month', () => {
      expect(getSpanishMonthName(0)).toBe('')
      expect(getSpanishMonthName(13)).toBe('')
    })
  })

  describe('getSpanishMonthNameShort', () => {
    it('should return correct Spanish month abbreviations', () => {
      expect(getSpanishMonthNameShort(1)).toBe('Ene')
      expect(getSpanishMonthNameShort(6)).toBe('Jun')
      expect(getSpanishMonthNameShort(12)).toBe('Dic')
    })

    it('should return empty string for invalid month', () => {
      expect(getSpanishMonthNameShort(0)).toBe('')
      expect(getSpanishMonthNameShort(13)).toBe('')
    })
  })
})
