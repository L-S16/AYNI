/**
 * PeriodNavigationArrows Component Tests
 * Story 5.6: Hybrid Time Granularity Navigation (Task 10.3 - AC#4)
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { PeriodNavigationArrows } from '../PeriodNavigationArrows'
import {
  calculatePreviousPeriod,
  calculateNextPeriod,
  canNavigateToNext,
} from '../../../utils/dashboardUtils'

describe('PeriodNavigationArrows', () => {
  const mockOnPrevious = vi.fn()
  const mockOnNext = vi.fn()

  beforeEach(() => {
    mockOnPrevious.mockClear()
    mockOnNext.mockClear()
  })

  // ==========================================================================
  // AC#4: Annual View Navigation Tests
  // ==========================================================================

  describe('Annual View', () => {
    it('should show previous year label', () => {
      render(
        <PeriodNavigationArrows
          view="annual"
          year={2025}
          onPrevious={mockOnPrevious}
          onNext={mockOnNext}
        />
      )

      expect(screen.getByText('2024')).toBeInTheDocument()
    })

    it('should show next year label', () => {
      render(
        <PeriodNavigationArrows
          view="annual"
          year={2023}
          onPrevious={mockOnPrevious}
          onNext={mockOnNext}
        />
      )

      expect(screen.getByText('2024')).toBeInTheDocument()
    })

    it('should call onPrevious when clicking left arrow', () => {
      render(
        <PeriodNavigationArrows
          view="annual"
          year={2025}
          onPrevious={mockOnPrevious}
          onNext={mockOnNext}
        />
      )

      const prevButton = screen.getByLabelText(/Ir al período anterior/i)
      fireEvent.click(prevButton)
      expect(mockOnPrevious).toHaveBeenCalledTimes(1)
    })

    it('should call onNext when clicking right arrow', () => {
      render(
        <PeriodNavigationArrows
          view="annual"
          year={2020}
          onPrevious={mockOnPrevious}
          onNext={mockOnNext}
          canGoNext={true}
        />
      )

      const nextButton = screen.getByLabelText(/Ir al período siguiente/i)
      fireEvent.click(nextButton)
      expect(mockOnNext).toHaveBeenCalledTimes(1)
    })
  })

  // ==========================================================================
  // AC#4: Monthly View Navigation Tests
  // ==========================================================================

  describe('Monthly View', () => {
    it('should show previous month abbreviation (middle of year)', () => {
      render(
        <PeriodNavigationArrows
          view="monthly"
          year={2025}
          month={6} // June
          onPrevious={mockOnPrevious}
          onNext={mockOnNext}
        />
      )

      expect(screen.getByText('May')).toBeInTheDocument() // May before June
    })

    it('should show next month abbreviation (middle of year)', () => {
      render(
        <PeriodNavigationArrows
          view="monthly"
          year={2024}
          month={6} // June
          onPrevious={mockOnPrevious}
          onNext={mockOnNext}
          canGoNext={true}
        />
      )

      expect(screen.getByText('Jul')).toBeInTheDocument() // July after June
    })

    it('should handle year boundary (January -> December)', () => {
      render(
        <PeriodNavigationArrows
          view="monthly"
          year={2025}
          month={1} // January
          onPrevious={mockOnPrevious}
          onNext={mockOnNext}
        />
      )

      expect(screen.getByText('Dic')).toBeInTheDocument() // December of previous year
    })

    it('should handle year boundary (December -> January)', () => {
      render(
        <PeriodNavigationArrows
          view="monthly"
          year={2024}
          month={12} // December
          onPrevious={mockOnPrevious}
          onNext={mockOnNext}
          canGoNext={true}
        />
      )

      expect(screen.getByText('Ene')).toBeInTheDocument() // January of next year
    })
  })

  // ==========================================================================
  // AC#4: Future Period Disabling Tests
  // ==========================================================================

  describe('Future Period Disabling', () => {
    it('should disable next button when canGoNext is false', () => {
      render(
        <PeriodNavigationArrows
          view="annual"
          year={2025}
          onPrevious={mockOnPrevious}
          onNext={mockOnNext}
          canGoNext={false}
        />
      )

      const nextButton = screen.getByText('2026').closest('button')
      expect(nextButton).toBeDisabled()
      expect(nextButton?.className).toContain('cursor-not-allowed')
    })

    it('should NOT call onNext when button is disabled', () => {
      render(
        <PeriodNavigationArrows
          view="annual"
          year={2025}
          onPrevious={mockOnPrevious}
          onNext={mockOnNext}
          canGoNext={false}
        />
      )

      const nextButton = screen.getByText('2026').closest('button')
      if (nextButton) fireEvent.click(nextButton)
      expect(mockOnNext).not.toHaveBeenCalled()
    })

    it('should always allow previous navigation', () => {
      render(
        <PeriodNavigationArrows
          view="annual"
          year={2025}
          onPrevious={mockOnPrevious}
          onNext={mockOnNext}
        />
      )

      const prevButton = screen.getByText('2024').closest('button')
      expect(prevButton).not.toBeDisabled()
    })
  })

  // ==========================================================================
  // Utility Function Tests
  // ==========================================================================

  describe('calculatePreviousPeriod', () => {
    it('should calculate previous year for annual view', () => {
      const result = calculatePreviousPeriod('annual', 2025)
      expect(result).toEqual({ year: 2024, month: undefined })
    })

    it('should calculate previous month (same year)', () => {
      const result = calculatePreviousPeriod('monthly', 2025, 6)
      expect(result).toEqual({ year: 2025, month: 5 })
    })

    it('should wrap to December when going before January', () => {
      const result = calculatePreviousPeriod('monthly', 2025, 1)
      expect(result).toEqual({ year: 2024, month: 12 })
    })
  })

  describe('calculateNextPeriod', () => {
    it('should calculate next year for annual view', () => {
      const result = calculateNextPeriod('annual', 2024)
      expect(result).toEqual({ year: 2025, month: undefined })
    })

    it('should calculate next month (same year)', () => {
      const result = calculateNextPeriod('monthly', 2024, 6)
      expect(result).toEqual({ year: 2024, month: 7 })
    })

    it('should wrap to January when going after December', () => {
      const result = calculateNextPeriod('monthly', 2024, 12)
      expect(result).toEqual({ year: 2025, month: 1 })
    })
  })

  describe('canNavigateToNext', () => {
    // Note: These tests may be time-sensitive. We test basic logic.

    it('should return false for current year in annual view', () => {
      const currentYear = new Date().getFullYear()
      const result = canNavigateToNext('annual', currentYear)
      expect(result).toBe(false)
    })

    it('should return true for past year in annual view', () => {
      const result = canNavigateToNext('annual', 2020)
      expect(result).toBe(true)
    })

    it('should return true for past month in monthly view', () => {
      const result = canNavigateToNext('monthly', 2020, 1)
      expect(result).toBe(true)
    })
  })

  // ==========================================================================
  // Accessibility Tests
  // ==========================================================================

  describe('Accessibility', () => {
    it('should have navigation role', () => {
      render(
        <PeriodNavigationArrows
          view="annual"
          year={2025}
          onPrevious={mockOnPrevious}
          onNext={mockOnNext}
        />
      )

      expect(screen.getByRole('navigation')).toHaveAttribute('aria-label', 'Navegación de período')
    })

    it('should have descriptive aria-labels on buttons', () => {
      render(
        <PeriodNavigationArrows
          view="monthly"
          year={2025}
          month={6}
          onPrevious={mockOnPrevious}
          onNext={mockOnNext}
        />
      )

      expect(screen.getByLabelText(/Ir al período anterior: May/i)).toBeInTheDocument()
    })

    it('should have aria-disabled on disabled next button', () => {
      render(
        <PeriodNavigationArrows
          view="annual"
          year={2025}
          onPrevious={mockOnPrevious}
          onNext={mockOnNext}
          canGoNext={false}
        />
      )

      const nextButton = screen.getByText('2026').closest('button')
      expect(nextButton).toHaveAttribute('aria-disabled', 'true')
    })
  })
})
