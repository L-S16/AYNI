/**
 * ValidationStatus Component Tests
 * Story 4.4 - AC#9: Validation status display tests
 */

import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { ValidationStatus, ValidationSummaryBadge } from '../ValidationStatus'
import type { ValidationResult } from '../../../types/column-mapping'

// Helper to create validation results
function createValidationResult(
  overrides: Partial<ValidationResult> = {}
): ValidationResult {
  return {
    is_valid: true,
    total_rows: 100,
    valid_rows: 100,
    error_count: 0,
    warning_count: 0,
    errors: [],
    warnings: [],
    ...overrides,
  }
}

describe('ValidationStatus', () => {
  describe('idle state', () => {
    it('renders nothing when idle', () => {
      const { container } = render(
        <ValidationStatus state="idle" result={null} />
      )
      expect(container.firstChild).toBeNull()
    })
  })

  describe('validating state', () => {
    it('shows loading spinner and progress bar', () => {
      render(
        <ValidationStatus state="validating" result={null} progress={45} />
      )

      expect(screen.getByTestId('validation-status-validating')).toBeInTheDocument()
      expect(screen.getByText('Validando archivo CSV...')).toBeInTheDocument()
      expect(screen.getByText('45%')).toBeInTheDocument()
    })

    it('has animated spinner', () => {
      render(
        <ValidationStatus state="validating" result={null} progress={0} />
      )

      // Check for the animate-spin class on the loader icon
      const spinner = document.querySelector('.animate-spin')
      expect(spinner).toBeInTheDocument()
    })

    it('shows progress bar at correct width', () => {
      render(
        <ValidationStatus state="validating" result={null} progress={75} />
      )

      const progressBar = screen.getByRole('progressbar')
      expect(progressBar).toHaveStyle({ width: '75%' })
    })
  })

  describe('success state', () => {
    it('shows success message for valid file with no warnings', () => {
      const result = createValidationResult()

      render(<ValidationStatus state="success" result={result} />)

      expect(screen.getByTestId('validation-status-success')).toBeInTheDocument()
      expect(screen.getByText('Validación exitosa')).toBeInTheDocument()
    })

    it('shows success with warnings message', () => {
      const result = createValidationResult({
        warning_count: 5,
        warnings: [
          {
            row_number: 1,
            column: 'category',
            value: '',
            error_type: 'missing_optional',
            message: 'Campo opcional vacío',
            suggested_fix: null,
          },
        ],
      })

      render(<ValidationStatus state="success" result={result} />)

      expect(
        screen.getByText('Validación completada con advertencias')
      ).toBeInTheDocument()
    })

    it('displays row counts formatted in Chilean locale', () => {
      const result = createValidationResult({
        total_rows: 1234567,
        valid_rows: 1234567,
      })

      render(<ValidationStatus state="success" result={result} />)

      // Chilean locale uses dots as thousands separator
      // Both total_rows and valid_rows will show this value
      const formattedNumbers = screen.getAllByText('1.234.567')
      expect(formattedNumbers.length).toBe(2) // total and valid rows
    })
  })

  describe('error state', () => {
    it('shows error message with error count', () => {
      const result = createValidationResult({
        is_valid: false,
        total_rows: 100,
        valid_rows: 90,
        error_count: 15,
        errors: [
          {
            row_number: 1,
            column: 'date',
            value: 'invalid',
            error_type: 'invalid_date',
            message: 'Fecha inválida',
            suggested_fix: 'Use formato DD/MM/YYYY',
          },
        ],
      })

      render(<ValidationStatus state="error" result={result} />)

      expect(screen.getByTestId('validation-status-error')).toBeInTheDocument()
      expect(
        screen.getByText('Se encontraron errores de validación')
      ).toBeInTheDocument()
    })

    it('shows retry button when onRetry is provided', () => {
      const onRetry = vi.fn()
      const result = createValidationResult({
        is_valid: false,
        error_count: 5,
      })

      render(<ValidationStatus state="error" result={result} onRetry={onRetry} />)

      const retryButton = screen.getByText('Corregir archivo y volver a validar')
      expect(retryButton).toBeInTheDocument()

      fireEvent.click(retryButton)
      expect(onRetry).toHaveBeenCalled()
    })

    it('shows fallback error when result is null', () => {
      render(<ValidationStatus state="error" result={null} />)

      expect(screen.getByText('Error al validar el archivo')).toBeInTheDocument()
    })
  })
})

describe('ValidationSummaryBadge', () => {
  it('returns null when result is null', () => {
    const { container } = render(<ValidationSummaryBadge result={null} />)
    expect(container.firstChild).toBeNull()
  })

  it('shows valid badge for valid file', () => {
    const result = createValidationResult()

    render(<ValidationSummaryBadge result={result} />)

    expect(screen.getByText('Válido')).toBeInTheDocument()
  })

  it('shows warning badge for valid file with warnings', () => {
    const result = createValidationResult({
      warning_count: 3,
    })

    render(<ValidationSummaryBadge result={result} />)

    expect(screen.getByText('3 advertencias')).toBeInTheDocument()
  })

  it('shows error badge for invalid file', () => {
    const result = createValidationResult({
      is_valid: false,
      error_count: 10,
    })

    render(<ValidationSummaryBadge result={result} />)

    expect(screen.getByText('10 errores')).toBeInTheDocument()
  })

  it('renders in small size when specified', () => {
    const result = createValidationResult()

    const { container } = render(<ValidationSummaryBadge result={result} size="sm" />)

    // Check that the badge text is rendered
    const badgeText = screen.getByText('Válido')
    expect(badgeText).toBeInTheDocument()

    // The outer span should have text-xs class for small size
    const outerSpan = container.querySelector('span.text-xs')
    expect(outerSpan).toBeInTheDocument()
  })
})
