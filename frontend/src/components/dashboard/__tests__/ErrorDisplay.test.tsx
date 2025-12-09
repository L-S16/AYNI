/**
 * ErrorDisplay Component Tests
 * Story 5.7: Dashboard Empty States & Error Handling (Task 12.3)
 *
 * Tests for the ErrorDisplay component.
 * AC#4: API Error Handling
 */

import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { ErrorDisplay, ErrorDisplayInline } from '../ErrorDisplay'

describe('ErrorDisplay', () => {
  // AC#4: API Error Handling
  describe('AC#4: API Error Handling', () => {
    it('displays "No pudimos cargar los datos" message', () => {
      render(<ErrorDisplay error={new Error('Test error')} />)

      expect(
        screen.getByText('No pudimos cargar los datos')
      ).toBeInTheDocument()
    })

    it('displays retry button "Intentar de nuevo"', () => {
      render(<ErrorDisplay error={new Error('Test error')} onRetry={() => {}} />)

      // Button accessible name comes from aria-label
      expect(
        screen.getByRole('button', { name: /intentar cargar los datos de nuevo/i })
      ).toBeInTheDocument()
    })

    it('calls onRetry when retry button clicked', () => {
      const onRetry = vi.fn()
      render(<ErrorDisplay error={new Error('Test error')} onRetry={onRetry} />)

      const retryButton = screen.getByRole('button', { name: /intentar cargar los datos de nuevo/i })
      fireEvent.click(retryButton)

      expect(onRetry).toHaveBeenCalledTimes(1)
    })

    it('translates "Network Error" to Spanish', () => {
      render(<ErrorDisplay error={new Error('Network Error')} />)

      expect(
        screen.getByText('No pudimos conectar con el servidor')
      ).toBeInTheDocument()
    })

    it('translates "timeout" to Spanish', () => {
      render(<ErrorDisplay error={new Error('request timeout')} />)

      expect(
        screen.getByText('La solicitud tardó demasiado')
      ).toBeInTheDocument()
    })

    it('translates "500" error to Spanish', () => {
      render(<ErrorDisplay error={new Error('Error 500: Server Error')} />)

      expect(
        screen.getByText('Hubo un problema en el servidor')
      ).toBeInTheDocument()
    })

    it('shows cached data warning when showCachedDataWarning is true', () => {
      render(
        <ErrorDisplay
          error={new Error('Test error')}
          showCachedDataWarning={true}
        />
      )

      expect(
        screen.getByText(/datos guardados.*pueden estar desactualizados/i)
      ).toBeInTheDocument()
    })

    it('does not show cached data warning by default', () => {
      render(<ErrorDisplay error={new Error('Test error')} />)

      expect(
        screen.queryByText(/datos guardados/i)
      ).not.toBeInTheDocument()
    })

    it('handles null error gracefully', () => {
      render(<ErrorDisplay error={null} />)

      expect(
        screen.getByText('Ocurrió un error inesperado')
      ).toBeInTheDocument()
    })

    it('handles string error', () => {
      render(<ErrorDisplay error="Custom error message" />)

      expect(screen.getByText('Custom error message')).toBeInTheDocument()
    })
  })

  // AC#10: Accessibility
  describe('AC#10: Accessibility', () => {
    it('has alert role', () => {
      render(<ErrorDisplay error={new Error('Test')} />)

      const alert = screen.getByRole('alert')
      expect(alert).toBeInTheDocument()
    })

    it('has aria-live assertive for immediate announcement', () => {
      render(<ErrorDisplay error={new Error('Test')} />)

      const alert = screen.getByRole('alert')
      expect(alert).toHaveAttribute('aria-live', 'assertive')
    })

    it('retry button has accessible label', () => {
      render(<ErrorDisplay error={new Error('Test')} onRetry={() => {}} />)

      expect(
        screen.getByLabelText(/intentar cargar los datos de nuevo/i)
      ).toBeInTheDocument()
    })

    it('has decorative icon with aria-hidden', () => {
      const { container } = render(<ErrorDisplay error={new Error('Test')} />)

      const iconContainer = container.querySelector('svg')
      expect(iconContainer).toHaveAttribute('aria-hidden', 'true')
    })
  })

  // Variants
  describe('Variants', () => {
    it('applies compact variant styles', () => {
      const { container } = render(
        <ErrorDisplay error={new Error('Test')} variant="compact" />
      )

      expect(container.firstChild).toHaveClass('p-4')
    })

    it('applies full-page variant styles', () => {
      const { container } = render(
        <ErrorDisplay error={new Error('Test')} variant="full-page" />
      )

      expect(container.firstChild).toHaveClass('p-12')
    })

    it('applies default variant styles', () => {
      const { container } = render(
        <ErrorDisplay error={new Error('Test')} variant="default" />
      )

      expect(container.firstChild).toHaveClass('p-6')
    })
  })

  // ErrorDisplayInline
  describe('ErrorDisplayInline', () => {
    it('renders inline error display', () => {
      render(<ErrorDisplayInline error={new Error('Inline error')} />)

      expect(screen.getByRole('alert')).toBeInTheDocument()
    })

    it('shows retry link when onRetry provided', () => {
      const onRetry = vi.fn()
      render(<ErrorDisplayInline error={new Error('Test')} onRetry={onRetry} />)

      const retryLink = screen.getByText('Reintentar')
      expect(retryLink).toBeInTheDocument()

      fireEvent.click(retryLink)
      expect(onRetry).toHaveBeenCalledTimes(1)
    })

    it('does not show retry link when onRetry not provided', () => {
      render(<ErrorDisplayInline error={new Error('Test')} />)

      expect(screen.queryByText('Reintentar')).not.toBeInTheDocument()
    })
  })

  // Details prop
  describe('Additional details', () => {
    it('displays additional details when provided', () => {
      render(
        <ErrorDisplay
          error={new Error('Test error')}
          details="Additional context about the error"
        />
      )

      expect(
        screen.getByText('Additional context about the error')
      ).toBeInTheDocument()
    })
  })

  // Custom className
  describe('Styling', () => {
    it('applies custom className', () => {
      const { container } = render(
        <ErrorDisplay error={new Error('Test')} className="custom-class" />
      )

      expect(container.firstChild).toHaveClass('custom-class')
    })
  })
})
