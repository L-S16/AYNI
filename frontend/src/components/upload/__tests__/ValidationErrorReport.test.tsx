/**
 * ValidationErrorReport Component Tests
 * Story 4.4 - AC#9, AC#12: Error report and download tests
 */

import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { ValidationErrorReport, ValidationErrorSummary } from '../ValidationErrorReport'
import type { ValidationResult, ValidationError } from '../../../types/column-mapping'

// Helper to create validation errors
function createError(overrides: Partial<ValidationError> = {}): ValidationError {
  return {
    row_number: 1,
    column: 'date',
    value: 'invalid',
    error_type: 'invalid_date',
    message: 'Fecha inválida',
    suggested_fix: 'Use formato DD/MM/YYYY',
    ...overrides,
  }
}

// Helper to create validation results
function createValidationResult(
  overrides: Partial<ValidationResult> = {}
): ValidationResult {
  return {
    is_valid: false,
    total_rows: 100,
    valid_rows: 90,
    error_count: 10,
    warning_count: 5,
    errors: [
      createError(),
      createError({ row_number: 2, error_type: 'invalid_number', column: 'quantity' }),
      createError({ row_number: 3, error_type: 'missing_required', column: 'trans_id' }),
    ],
    warnings: [
      createError({ row_number: 4, error_type: 'format_error', column: 'category' }),
    ],
    ...overrides,
  }
}

describe('ValidationErrorReport', () => {
  it('renders nothing when no errors or warnings', () => {
    const result = createValidationResult({
      error_count: 0,
      warning_count: 0,
      errors: [],
      warnings: [],
    })

    const { container } = render(<ValidationErrorReport result={result} />)
    expect(container.firstChild).toBeNull()
  })

  it('renders error report with tabs', () => {
    const result = createValidationResult()

    render(<ValidationErrorReport result={result} />)

    expect(screen.getByTestId('validation-error-report')).toBeInTheDocument()
    expect(screen.getByText(/Errores/)).toBeInTheDocument()
    expect(screen.getByText(/Advertencias/)).toBeInTheDocument()
  })

  it('shows error count in tab', () => {
    const result = createValidationResult({ error_count: 15 })

    render(<ValidationErrorReport result={result} />)

    // Chilean locale uses dots as thousands separator
    expect(screen.getByText(/Errores.*15/)).toBeInTheDocument()
  })

  it('renders error table with columns', () => {
    const result = createValidationResult()

    render(<ValidationErrorReport result={result} />)

    // Check table headers
    expect(screen.getByText('Fila')).toBeInTheDocument()
    expect(screen.getByText('Columna')).toBeInTheDocument()
    expect(screen.getByText('Tipo')).toBeInTheDocument()
    expect(screen.getByText('Valor')).toBeInTheDocument()
    expect(screen.getByText('Mensaje')).toBeInTheDocument()
    expect(screen.getByText('Sugerencia')).toBeInTheDocument()
  })

  it('displays error details in table rows', () => {
    const result = createValidationResult({
      errors: [
        createError({
          row_number: 42,
          column: 'fecha',
          value: '2024-13-45',
          message: 'Fecha fuera de rango',
          suggested_fix: 'Verifique mes y día',
        }),
      ],
    })

    render(<ValidationErrorReport result={result} />)

    expect(screen.getByText('42')).toBeInTheDocument()
    expect(screen.getByText('fecha')).toBeInTheDocument()
    expect(screen.getByText('2024-13-45')).toBeInTheDocument()
    expect(screen.getByText('Fecha fuera de rango')).toBeInTheDocument()
    expect(screen.getByText('Verifique mes y día')).toBeInTheDocument()
  })

  it('switches between errors and warnings tabs', () => {
    const result = createValidationResult({
      errors: [createError({ row_number: 1, message: 'Error message' })],
      warnings: [createError({ row_number: 2, message: 'Warning message' })],
    })

    render(<ValidationErrorReport result={result} />)

    // Initially shows errors
    expect(screen.getByText('Error message')).toBeInTheDocument()

    // Click warnings tab
    const warningsTab = screen.getByText(/Advertencias/)
    fireEvent.click(warningsTab)

    // Now shows warnings
    expect(screen.getByText('Warning message')).toBeInTheDocument()
  })

  it('shows download button when onDownloadRejected is provided', () => {
    const onDownload = vi.fn()
    const result = createValidationResult()

    render(
      <ValidationErrorReport result={result} onDownloadRejected={onDownload} />
    )

    const downloadButton = screen.getByText('Descargar filas rechazadas')
    expect(downloadButton).toBeInTheDocument()

    fireEvent.click(downloadButton)
    expect(onDownload).toHaveBeenCalled()
  })

  it('disables download button when downloading', () => {
    const result = createValidationResult()

    render(
      <ValidationErrorReport
        result={result}
        onDownloadRejected={() => {}}
        isDownloading={true}
      />
    )

    const downloadButton = screen.getByText('Descargar filas rechazadas')
    expect(downloadButton).toBeDisabled()
  })

  it('shows empty value indicator for missing values', () => {
    const result = createValidationResult({
      errors: [createError({ value: '' })],
    })

    render(<ValidationErrorReport result={result} />)

    expect(screen.getByText('(vacío)')).toBeInTheDocument()
  })

  describe('pagination', () => {
    it('paginates errors when more than page size', () => {
      // Create 50 errors to trigger pagination
      const errors = Array.from({ length: 50 }, (_, i) =>
        createError({ row_number: i + 1, message: `Error ${i + 1}` })
      )

      const result = createValidationResult({
        error_count: 50,
        errors,
      })

      render(<ValidationErrorReport result={result} />)

      // Default page size is 25, so should show page info
      expect(screen.getByText(/Mostrando 1-25 de 50/)).toBeInTheDocument()
    })

    it('navigates to next page', () => {
      const errors = Array.from({ length: 50 }, (_, i) =>
        createError({ row_number: i + 1 })
      )

      const result = createValidationResult({
        error_count: 50,
        errors,
      })

      render(<ValidationErrorReport result={result} />)

      // Click next page
      const nextButton = screen.getByTitle('Página siguiente')
      fireEvent.click(nextButton)

      expect(screen.getByText(/Mostrando 26-50 de 50/)).toBeInTheDocument()
    })
  })

  describe('sorting', () => {
    it('sorts by row number by default', () => {
      const result = createValidationResult({
        errors: [
          createError({ row_number: 5 }),
          createError({ row_number: 1 }),
          createError({ row_number: 10 }),
        ],
      })

      render(<ValidationErrorReport result={result} />)

      // Get all row number cells
      const rowCells = screen.getAllByText(/^\d+$/)
      const rowNumbers = rowCells
        .filter((cell) => cell.closest('td')?.classList.contains('font-mono'))
        .map((cell) => parseInt(cell.textContent || '0'))

      // Should be sorted ascending
      expect(rowNumbers).toEqual([1, 5, 10])
    })

    it('toggles sort direction on column header click', () => {
      const result = createValidationResult({
        errors: [
          createError({ row_number: 1 }),
          createError({ row_number: 5 }),
          createError({ row_number: 10 }),
        ],
      })

      render(<ValidationErrorReport result={result} />)

      // Click row header to toggle sort
      const rowHeader = screen.getByText('Fila')
      fireEvent.click(rowHeader)

      // Should now be descending (arrow changes)
      expect(screen.getByText('↓')).toBeInTheDocument()
    })
  })
})

describe('ValidationErrorSummary', () => {
  it('returns null when no errors', () => {
    const result = createValidationResult({
      error_count: 0,
      errors: [],
    })

    const { container } = render(<ValidationErrorSummary result={result} />)
    expect(container.firstChild).toBeNull()
  })

  it('groups errors by type', () => {
    const result = createValidationResult({
      errors: [
        createError({ error_type: 'invalid_date' }),
        createError({ error_type: 'invalid_date' }),
        createError({ error_type: 'invalid_number' }),
        createError({ error_type: 'missing_required' }),
        createError({ error_type: 'missing_required' }),
        createError({ error_type: 'missing_required' }),
      ],
    })

    render(<ValidationErrorSummary result={result} />)

    expect(screen.getByTestId('validation-error-summary')).toBeInTheDocument()

    // Check counts are displayed
    expect(screen.getByText('2')).toBeInTheDocument() // invalid_date
    expect(screen.getByText('1')).toBeInTheDocument() // invalid_number
    expect(screen.getByText('3')).toBeInTheDocument() // missing_required
  })

  it('shows error type labels', () => {
    const result = createValidationResult({
      errors: [
        createError({ error_type: 'invalid_date' }),
        createError({ error_type: 'duplicate' }),
      ],
    })

    render(<ValidationErrorSummary result={result} />)

    expect(screen.getByText('Fecha inválida')).toBeInTheDocument()
    expect(screen.getByText('Duplicado')).toBeInTheDocument()
  })
})
