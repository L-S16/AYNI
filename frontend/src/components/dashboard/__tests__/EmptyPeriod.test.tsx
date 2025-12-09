/**
 * EmptyPeriod Component Tests
 * Story 5.7: Dashboard Empty States & Error Handling (Task 12.2)
 *
 * Tests for the EmptyPeriod component.
 * AC#3: Period Without Data
 * AC#6: Partial Data Display
 */

import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { EmptyPeriod, EmptyPeriodCompact } from '../EmptyPeriod'

describe('EmptyPeriod', () => {
  // AC#3: Period Without Data
  describe('AC#3: Period Without Data', () => {
    it('displays "Sin datos para este período" message', () => {
      render(<EmptyPeriod periodType="month" periodLabel="Diciembre 2025" />)

      expect(
        screen.getByText('Sin datos para este período')
      ).toBeInTheDocument()
    })

    it('displays period label in message', () => {
      render(<EmptyPeriod periodType="month" periodLabel="Diciembre 2025" />)

      expect(screen.getByText('Diciembre 2025')).toBeInTheDocument()
    })

    it('displays empty chart placeholder (SVG icon)', () => {
      const { container } = render(
        <EmptyPeriod periodType="year" periodLabel="2025" />
      )

      const svg = container.querySelector('svg')
      expect(svg).toBeInTheDocument()
    })

    it('displays suggestion text', () => {
      render(<EmptyPeriod periodType="month" periodLabel="Marzo 2024" />)

      expect(
        screen.getByText(/Prueba otro período o sube más datos/i)
      ).toBeInTheDocument()
    })

    it('renders navigation button when onNavigateOther provided', () => {
      const onNavigateOther = vi.fn()
      render(
        <EmptyPeriod
          periodType="month"
          periodLabel="Marzo 2024"
          onNavigateOther={onNavigateOther}
        />
      )

      // Button accessible name comes from aria-label "Ver otro mes"
      const navigateButton = screen.getByRole('button', { name: /ver otro mes/i })
      expect(navigateButton).toBeInTheDocument()

      fireEvent.click(navigateButton)
      expect(onNavigateOther).toHaveBeenCalledTimes(1)
    })

    it('does not render navigation button when onNavigateOther not provided', () => {
      render(<EmptyPeriod periodType="year" periodLabel="2023" />)

      expect(
        screen.queryByRole('button', { name: /ver otro/i })
      ).not.toBeInTheDocument()
    })
  })

  // AC#6: Partial Data Display
  describe('AC#6: Partial Data Display (compact variant)', () => {
    it('EmptyPeriodCompact renders "Sin datos" text', () => {
      render(<EmptyPeriodCompact periodLabel="Enero" />)

      expect(screen.getByText('Sin datos')).toBeInTheDocument()
    })

    it('EmptyPeriodCompact has dashed border styling', () => {
      const { container } = render(<EmptyPeriodCompact periodLabel="Febrero" />)

      expect(container.firstChild).toHaveClass('border-dashed')
    })

    it('EmptyPeriodCompact has grayed out styling', () => {
      const { container } = render(<EmptyPeriodCompact periodLabel="Marzo" />)

      expect(container.firstChild).toHaveClass('bg-gray-50')
    })

    it('EmptyPeriodCompact has accessible label', () => {
      render(<EmptyPeriodCompact periodLabel="Abril" />)

      const element = screen.getByRole('status')
      expect(element).toHaveAttribute('aria-label', 'Sin datos para Abril')
    })
  })

  // AC#10: Accessibility
  describe('AC#10: Accessibility', () => {
    it('has proper ARIA region role', () => {
      render(<EmptyPeriod periodType="month" periodLabel="Mayo 2025" />)

      const region = screen.getByRole('region')
      expect(region).toHaveAttribute('aria-labelledby', 'empty-period-title')
    })

    it('has aria-live for state changes', () => {
      render(<EmptyPeriod periodType="year" periodLabel="2024" />)

      const region = screen.getByRole('region')
      expect(region).toHaveAttribute('aria-live', 'polite')
    })

    it('navigation button has accessible label', () => {
      render(
        <EmptyPeriod
          periodType="month"
          periodLabel="Junio"
          onNavigateOther={() => {}}
        />
      )

      const button = screen.getByLabelText(/ver otro mes/i)
      expect(button).toBeInTheDocument()
    })
  })

  // Different period types
  describe('Period types', () => {
    it('works with year period type', () => {
      render(<EmptyPeriod periodType="year" periodLabel="2023" />)

      expect(screen.getByText('2023')).toBeInTheDocument()
    })

    it('works with month period type', () => {
      render(<EmptyPeriod periodType="month" periodLabel="Octubre 2025" />)

      expect(screen.getByText('Octubre 2025')).toBeInTheDocument()
    })

    it('works with day period type', () => {
      render(<EmptyPeriod periodType="day" periodLabel="15 de Noviembre" />)

      expect(screen.getByText('15 de Noviembre')).toBeInTheDocument()
    })
  })

  // Styling
  describe('Styling', () => {
    it('applies custom className', () => {
      const { container } = render(
        <EmptyPeriod
          periodType="month"
          periodLabel="Test"
          className="custom-class"
        />
      )

      expect(container.firstChild).toHaveClass('custom-class')
    })

    it('has default styling classes', () => {
      const { container } = render(
        <EmptyPeriod periodType="month" periodLabel="Test" />
      )

      expect(container.firstChild).toHaveClass('bg-gray-50', 'rounded-lg')
    })
  })
})
