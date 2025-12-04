/**
 * CSVUploadZone Component Tests
 * Story 4.1 - Task 6.3 (H3 Fix)
 * Tests drag-drop, file picker, validation, visual feedback
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { CSVUploadZone } from '../CSVUploadZone'

describe('CSVUploadZone', () => {
  const mockOnFileSelect = vi.fn()
  const mockOnFileRemove = vi.fn()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  describe('File Picker (AC#1)', () => {
    it('should render "Seleccionar Archivo" button', () => {
      render(
        <CSVUploadZone
          onFileSelect={mockOnFileSelect}
          onFileRemove={mockOnFileRemove}
          selectedFile={null}
        />
      )

      expect(screen.getByText(/Seleccionar Archivo/i)).toBeInTheDocument()
    })

    it('should call onFileSelect when valid CSV file is selected via input', () => {
      render(
        <CSVUploadZone
          onFileSelect={mockOnFileSelect}
          onFileRemove={mockOnFileRemove}
          selectedFile={null}
        />
      )

      const file = new File(['Fecha,Producto,Cantidad\n2024-01-01,Item,10'], 'test.csv', {
        type: 'text/csv',
      })

      const input = screen.getByLabelText(/Archivo CSV/i) as HTMLInputElement
      fireEvent.change(input, { target: { files: [file] } })

      expect(mockOnFileSelect).toHaveBeenCalledWith(file)
    })

    it('should show error for non-CSV file extension', () => {
      render(
        <CSVUploadZone
          onFileSelect={mockOnFileSelect}
          onFileRemove={mockOnFileRemove}
          selectedFile={null}
        />
      )

      const file = new File(['data'], 'test.xlsx', { type: 'application/vnd.ms-excel' })

      const input = screen.getByLabelText(/Archivo CSV/i) as HTMLInputElement
      fireEvent.change(input, { target: { files: [file] } })

      expect(screen.getByText(/debe ser formato CSV/i)).toBeInTheDocument()
      expect(mockOnFileSelect).not.toHaveBeenCalled()
    })

    it('should show error for oversized file (>10MB)', () => {
      render(
        <CSVUploadZone
          onFileSelect={mockOnFileSelect}
          onFileRemove={mockOnFileRemove}
          selectedFile={null}
        />
      )

      // Create 11MB file (10MB * 1024 * 1024 + 1)
      const largeContent = 'x'.repeat(11 * 1024 * 1024)
      const file = new File([largeContent], 'large.csv', { type: 'text/csv' })

      const input = screen.getByLabelText(/Archivo CSV/i) as HTMLInputElement
      fireEvent.change(input, { target: { files: [file] } })

      expect(screen.getByText(/demasiado grande/i)).toBeInTheDocument()
      expect(mockOnFileSelect).not.toHaveBeenCalled()
    })
  })

  describe('Drag-and-Drop (AC#1)', () => {
    it('should show visual feedback on drag-over state', () => {
      const { container } = render(
        <CSVUploadZone
          onFileSelect={mockOnFileSelect}
          onFileRemove={mockOnFileRemove}
          selectedFile={null}
        />
      )

      const dropZone = container.querySelector('[data-testid="upload-drop-zone"]')
      expect(dropZone).toBeInTheDocument()

      // Trigger drag enter
      fireEvent.dragEnter(dropZone!, {
        dataTransfer: { files: [] },
      })

      // Check that border highlight class is applied
      expect(dropZone).toHaveClass('border-sky-600')
    })

    it('should call onFileSelect when valid CSV is dropped', () => {
      const { container } = render(
        <CSVUploadZone
          onFileSelect={mockOnFileSelect}
          onFileRemove={mockOnFileRemove}
          selectedFile={null}
        />
      )

      const file = new File(['Fecha,Producto,Cantidad\n2024-01-01,Item,10'], 'drop.csv', {
        type: 'text/csv',
      })

      const dropZone = container.querySelector('[data-testid="upload-drop-zone"]')
      fireEvent.drop(dropZone!, {
        dataTransfer: { files: [file] },
      })

      expect(mockOnFileSelect).toHaveBeenCalledWith(file)
    })

    it('should NOT accept drop when disabled', () => {
      const { container } = render(
        <CSVUploadZone
          onFileSelect={mockOnFileSelect}
          onFileRemove={mockOnFileRemove}
          selectedFile={null}
          disabled={true}
        />
      )

      const file = new File(['data'], 'test.csv', { type: 'text/csv' })

      const dropZone = container.querySelector('[data-testid="upload-drop-zone"]')
      fireEvent.drop(dropZone!, {
        dataTransfer: { files: [file] },
      })

      expect(mockOnFileSelect).not.toHaveBeenCalled()
    })
  })

  describe('File Validation (AC#4)', () => {
    it('should accept valid CSV file with .csv extension', () => {
      render(
        <CSVUploadZone
          onFileSelect={mockOnFileSelect}
          onFileRemove={mockOnFileRemove}
          selectedFile={null}
        />
      )

      const file = new File(['valid data'], 'valid.csv', { type: 'text/csv' })

      const input = screen.getByLabelText(/Archivo CSV/i) as HTMLInputElement
      fireEvent.change(input, { target: { files: [file] } })

      expect(mockOnFileSelect).toHaveBeenCalledWith(file)
      expect(screen.queryByText(/debe ser formato CSV/i)).not.toBeInTheDocument()
    })

    it('should reject .txt file', () => {
      render(
        <CSVUploadZone
          onFileSelect={mockOnFileSelect}
          onFileRemove={mockOnFileRemove}
          selectedFile={null}
        />
      )

      const file = new File(['data'], 'test.txt', { type: 'text/plain' })

      const input = screen.getByLabelText(/Archivo CSV/i) as HTMLInputElement
      fireEvent.change(input, { target: { files: [file] } })

      expect(screen.getByText(/debe ser formato CSV/i)).toBeInTheDocument()
    })

    it('should show retry option when error occurs', () => {
      render(
        <CSVUploadZone
          onFileSelect={mockOnFileSelect}
          onFileRemove={mockOnFileRemove}
          selectedFile={null}
        />
      )

      const file = new File(['data'], 'test.xlsx', { type: 'application/vnd.ms-excel' })

      const input = screen.getByLabelText(/Archivo CSV/i) as HTMLInputElement
      fireEvent.change(input, { target: { files: [file] } })

      // Error message shown, user can retry by selecting another file
      expect(screen.getByText(/debe ser formato CSV/i)).toBeInTheDocument()
      expect(screen.getByText(/Seleccionar Archivo/i)).toBeInTheDocument()
    })
  })

  describe('Selected File Display', () => {
    it('should show file name when file is selected', () => {
      const file = new File(['data'], 'my-transactions.csv', { type: 'text/csv' })

      render(
        <CSVUploadZone
          onFileSelect={mockOnFileSelect}
          onFileRemove={mockOnFileRemove}
          selectedFile={file}
        />
      )

      expect(screen.getByText('my-transactions.csv')).toBeInTheDocument()
    })

    it('should call onFileRemove when remove button clicked', () => {
      const file = new File(['data'], 'test.csv', { type: 'text/csv' })

      render(
        <CSVUploadZone
          onFileSelect={mockOnFileSelect}
          onFileRemove={mockOnFileRemove}
          selectedFile={file}
        />
      )

      const removeButton = screen.getByText(/Quitar/i)
      fireEvent.click(removeButton)

      expect(mockOnFileRemove).toHaveBeenCalled()
    })
  })

  describe('Disabled State', () => {
    it('should disable file input when disabled prop is true', () => {
      render(
        <CSVUploadZone
          onFileSelect={mockOnFileSelect}
          onFileRemove={mockOnFileRemove}
          selectedFile={null}
          disabled={true}
        />
      )

      const input = screen.getByLabelText(/Archivo CSV/i) as HTMLInputElement
      expect(input).toBeDisabled()
    })

    it('should show tooltip when disabled', () => {
      render(
        <CSVUploadZone
          onFileSelect={mockOnFileSelect}
          onFileRemove={mockOnFileRemove}
          selectedFile={null}
          disabled={true}
          disabledTooltip="Demo companies cannot upload"
        />
      )

      expect(screen.getByText(/Demo companies cannot upload/i)).toBeInTheDocument()
    })
  })
})
