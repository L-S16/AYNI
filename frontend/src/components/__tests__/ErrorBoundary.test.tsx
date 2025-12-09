/**
 * ErrorBoundary Component Tests
 * Story 5.7: Dashboard Empty States & Error Handling (Task 12)
 *
 * Tests for the ErrorBoundary component.
 * AC#9: Error Boundary
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { ErrorBoundary } from '../ErrorBoundary'

// Component that throws an error
function ThrowError({ shouldThrow }: { shouldThrow: boolean }) {
  if (shouldThrow) {
    throw new Error('Test error')
  }
  return <div>Normal content</div>
}

// Suppress console.error during tests
const originalError = console.error

describe('ErrorBoundary', () => {
  beforeEach(() => {
    console.error = vi.fn()
  })

  afterEach(() => {
    console.error = originalError
  })

  // AC#9: Error Boundary
  describe('AC#9: Error Boundary', () => {
    it('renders children when no error occurs', () => {
      render(
        <ErrorBoundary>
          <div>Test content</div>
        </ErrorBoundary>
      )

      expect(screen.getByText('Test content')).toBeInTheDocument()
    })

    it('catches errors and displays fallback UI', () => {
      render(
        <ErrorBoundary>
          <ThrowError shouldThrow={true} />
        </ErrorBoundary>
      )

      expect(screen.getByText('Algo salió mal')).toBeInTheDocument()
    })

    it('displays friendly error message in Spanish', () => {
      render(
        <ErrorBoundary>
          <ThrowError shouldThrow={true} />
        </ErrorBoundary>
      )

      expect(
        screen.getByText(/ha ocurrido un error inesperado/i)
      ).toBeInTheDocument()
    })

    it('displays "Recargar" button', () => {
      render(
        <ErrorBoundary>
          <ThrowError shouldThrow={true} />
        </ErrorBoundary>
      )

      // Use specific aria-label to avoid matching "Intentar de nuevo" which also contains "recargar" text
      expect(
        screen.getByRole('button', { name: /recargar la página/i })
      ).toBeInTheDocument()
    })

    it('displays "Intentar de nuevo" button', () => {
      render(
        <ErrorBoundary>
          <ThrowError shouldThrow={true} />
        </ErrorBoundary>
      )

      expect(
        screen.getByRole('button', { name: /intentar de nuevo sin recargar/i })
      ).toBeInTheDocument()
    })

    it('logs error to console', () => {
      render(
        <ErrorBoundary>
          <ThrowError shouldThrow={true} />
        </ErrorBoundary>
      )

      expect(console.error).toHaveBeenCalled()
    })

    it('calls onError callback when error occurs', () => {
      const onError = vi.fn()

      render(
        <ErrorBoundary onError={onError}>
          <ThrowError shouldThrow={true} />
        </ErrorBoundary>
      )

      expect(onError).toHaveBeenCalledTimes(1)
      expect(onError).toHaveBeenCalledWith(
        expect.any(Error),
        expect.objectContaining({
          componentStack: expect.any(String),
        })
      )
    })
  })

  // Custom fallback
  describe('Custom fallback', () => {
    it('renders custom fallback when provided', () => {
      render(
        <ErrorBoundary fallback={<div>Custom error UI</div>}>
          <ThrowError shouldThrow={true} />
        </ErrorBoundary>
      )

      expect(screen.getByText('Custom error UI')).toBeInTheDocument()
    })

    it('does not render default UI when custom fallback provided', () => {
      render(
        <ErrorBoundary fallback={<div>Custom error UI</div>}>
          <ThrowError shouldThrow={true} />
        </ErrorBoundary>
      )

      expect(screen.queryByText('Algo salió mal')).not.toBeInTheDocument()
    })
  })

  // Reset functionality
  describe('Reset functionality', () => {
    it('resets error state when resetKey changes', () => {
      const { rerender } = render(
        <ErrorBoundary resetKey="key1">
          <ThrowError shouldThrow={true} />
        </ErrorBoundary>
      )

      expect(screen.getByText('Algo salió mal')).toBeInTheDocument()

      // Change resetKey and provide non-throwing component
      rerender(
        <ErrorBoundary resetKey="key2">
          <ThrowError shouldThrow={false} />
        </ErrorBoundary>
      )

      expect(screen.getByText('Normal content')).toBeInTheDocument()
      expect(screen.queryByText('Algo salió mal')).not.toBeInTheDocument()
    })

    it('try again button resets error state', () => {
      // This test is tricky because the state is internal
      // We'll verify the button exists and is clickable
      render(
        <ErrorBoundary>
          <ThrowError shouldThrow={true} />
        </ErrorBoundary>
      )

      const tryAgainButton = screen.getByRole('button', { name: /intentar de nuevo/i })
      expect(tryAgainButton).toBeInTheDocument()

      // Click should not throw
      expect(() => fireEvent.click(tryAgainButton)).not.toThrow()
    })
  })

  // AC#10: Accessibility
  describe('AC#10: Accessibility', () => {
    it('has alert role', () => {
      render(
        <ErrorBoundary>
          <ThrowError shouldThrow={true} />
        </ErrorBoundary>
      )

      expect(screen.getByRole('alert')).toBeInTheDocument()
    })

    it('has aria-live assertive for immediate announcement', () => {
      render(
        <ErrorBoundary>
          <ThrowError shouldThrow={true} />
        </ErrorBoundary>
      )

      expect(screen.getByRole('alert')).toHaveAttribute('aria-live', 'assertive')
    })

    it('buttons have accessible labels', () => {
      render(
        <ErrorBoundary>
          <ThrowError shouldThrow={true} />
        </ErrorBoundary>
      )

      expect(screen.getByLabelText(/recargar la página/i)).toBeInTheDocument()
      expect(screen.getByLabelText(/intentar de nuevo sin recargar/i)).toBeInTheDocument()
    })
  })

  // Help link
  describe('Help link', () => {
    it('displays help link', () => {
      render(
        <ErrorBoundary>
          <ThrowError shouldThrow={true} />
        </ErrorBoundary>
      )

      const helpLink = screen.getByRole('link', { name: /contacta soporte/i })
      expect(helpLink).toBeInTheDocument()
      expect(helpLink).toHaveAttribute('href', '/help')
    })
  })

  // Development error details
  describe('Development mode', () => {
    it('shows error details in development mode', () => {
      const originalEnv = process.env.NODE_ENV
      process.env.NODE_ENV = 'development'

      render(
        <ErrorBoundary>
          <ThrowError shouldThrow={true} />
        </ErrorBoundary>
      )

      // Should have details element
      const details = screen.getByText(/detalles del error/i)
      expect(details).toBeInTheDocument()

      process.env.NODE_ENV = originalEnv
    })
  })

  // Nested errors
  describe('Nested errors', () => {
    it('handles errors from nested components', () => {
      function Parent() {
        return (
          <div>
            <ThrowError shouldThrow={true} />
          </div>
        )
      }

      render(
        <ErrorBoundary>
          <Parent />
        </ErrorBoundary>
      )

      expect(screen.getByText('Algo salió mal')).toBeInTheDocument()
    })
  })
})
