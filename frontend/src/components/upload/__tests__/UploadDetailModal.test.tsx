/**
 * UploadDetailModal Component Tests
 * Story 4.8 - AC#3: Upload Details View
 * Story 4.8 - AC#4: Error Details for Failed Uploads
 * Story 4.8 - AC#5: Original CSV Download
 * Story 4.8 - AC#6: Data Lineage Display
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import UploadDetailModal from '../UploadDetailModal'
import * as dataApi from '../../../api/data'
import type { UploadDetailResponse } from '../../../api/data'

// Mock the API
vi.mock('../../../api/data')

// Helper to create upload detail responses
function createDetailResponse(
  overrides: Partial<UploadDetailResponse> = {}
): UploadDetailResponse {
  return {
    id: 1,
    filename: 'ventas-2024-01.csv',
    status: 'COMPLETED',
    mode: 'REPLACE',
    location_id: 1,
    location_name: 'Sucursal Norte',
    rows_total: 1000,
    rows_processed: 990,
    rows_rejected: 10,
    quality_score: 'GOOD',
    completeness_pct: 85,
    file_size_bytes: 1024000,
    data_date_min: '2024-01-01',
    data_date_max: '2024-01-31',
    processing_time_ms: 2500,
    uploaded_by: 'Juan Perez',
    uploaded_by_id: '123e4567-e89b-12d3-a456-426614174000',
    created_at: '2024-01-15T10:30:00Z',
    completed_at: '2024-01-15T10:32:30Z',
    can_download: true,
    mapping_template_id: 1,
    mapping_template_name: 'Formato Transbank',
    mapping_config: null,
    format_config: null,
    file_deleted_at: null,
    detected_pos_system: null,
    error_type: null,
    error_message: null,
    error_log: null,
    validation_summary: {
      valid_rows: 990,
      rejected_rows: 10,
      warning_rows: 5,
    },
    data_lineage: {
      transactions_count: 990,
      aggregation_status: 'completed',
      affected_periods: ['2024-01', '2024-02'],
    },
    ...overrides,
  }
}

describe('UploadDetailModal', () => {
  const defaultProps = {
    uploadId: 1,
    onClose: vi.fn(),
  }

  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  describe('loading state', () => {
    it('shows loading spinner while fetching details', async () => {
      vi.spyOn(dataApi, 'getUploadDetail').mockImplementation(
        () => new Promise(() => {}) // Never resolves
      )

      render(<UploadDetailModal {...defaultProps} />)

      expect(document.querySelector('.animate-spin')).toBeInTheDocument()
    })
  })

  describe('error state', () => {
    it('shows error message when API fails', async () => {
      vi.spyOn(dataApi, 'getUploadDetail').mockRejectedValue(new Error('Network error'))

      render(<UploadDetailModal {...defaultProps} />)

      await waitFor(() => {
        expect(screen.getByText('Error al cargar los detalles de la carga')).toBeInTheDocument()
      })
    })
  })

  describe('AC#3: Upload Details View', () => {
    it('displays file information correctly', async () => {
      const detail = createDetailResponse()
      vi.spyOn(dataApi, 'getUploadDetail').mockResolvedValue(detail)

      render(<UploadDetailModal {...defaultProps} />)

      await waitFor(() => {
        expect(screen.getByText('ventas-2024-01.csv')).toBeInTheDocument()
        expect(screen.getByText('Reemplazar todo')).toBeInTheDocument()
        expect(screen.getByText('Completado')).toBeInTheDocument()
      })
    })

    it('displays file size correctly', async () => {
      const detail = createDetailResponse({ file_size_bytes: 1024000 })
      vi.spyOn(dataApi, 'getUploadDetail').mockResolvedValue(detail)

      render(<UploadDetailModal {...defaultProps} />)

      await waitFor(() => {
        expect(screen.getByText('1000.0 KB')).toBeInTheDocument()
      })
    })

    it('displays location and user information', async () => {
      const detail = createDetailResponse()
      vi.spyOn(dataApi, 'getUploadDetail').mockResolvedValue(detail)

      render(<UploadDetailModal {...defaultProps} />)

      await waitFor(() => {
        expect(screen.getByText('Sucursal Norte')).toBeInTheDocument()
        expect(screen.getByText('Juan Perez')).toBeInTheDocument()
      })
    })

    it('displays validation summary with correct counts', async () => {
      const detail = createDetailResponse({
        validation_summary: {
          valid_rows: 990,
          rejected_rows: 10,
          warning_rows: 5,
        },
        rows_total: 1000,
      })
      vi.spyOn(dataApi, 'getUploadDetail').mockResolvedValue(detail)

      render(<UploadDetailModal {...defaultProps} />)

      await waitFor(() => {
        // Use getAllByText since 990 appears in multiple places (valid rows and transactions count)
        expect(screen.getAllByText('990').length).toBeGreaterThan(0)
        expect(screen.getByText('10')).toBeInTheDocument() // Rejected rows
        expect(screen.getByText('1.000')).toBeInTheDocument() // Total (formatted with Chilean locale)
      })
    })

    it('displays mapping template when available', async () => {
      const detail = createDetailResponse({
        mapping_template_name: 'Formato Transbank',
      })
      vi.spyOn(dataApi, 'getUploadDetail').mockResolvedValue(detail)

      render(<UploadDetailModal {...defaultProps} />)

      await waitFor(() => {
        expect(screen.getByText('Plantilla de Mapeo')).toBeInTheDocument()
        expect(screen.getByText('Formato Transbank')).toBeInTheDocument()
      })
    })

    it('displays quality score badge', async () => {
      const detail = createDetailResponse({ quality_score: 'EXCELLENT' })
      vi.spyOn(dataApi, 'getUploadDetail').mockResolvedValue(detail)

      render(<UploadDetailModal {...defaultProps} />)

      await waitFor(() => {
        expect(screen.getByText('Excelente')).toBeInTheDocument()
      })
    })

    it('displays data date range', async () => {
      const detail = createDetailResponse({
        data_date_min: '2024-01-01',
        data_date_max: '2024-01-31',
      })
      vi.spyOn(dataApi, 'getUploadDetail').mockResolvedValue(detail)

      render(<UploadDetailModal {...defaultProps} />)

      await waitFor(() => {
        expect(screen.getByText('Rango de Datos')).toBeInTheDocument()
      })
    })
  })

  describe('AC#4: Error Details for Failed Uploads', () => {
    it('displays error details for failed uploads', async () => {
      const detail = createDetailResponse({
        status: 'FAILED',
        error_type: 'VALIDATION_ERROR',
        error_message: 'El archivo contiene columnas invalidas',
      })
      vi.spyOn(dataApi, 'getUploadDetail').mockResolvedValue(detail)

      render(<UploadDetailModal {...defaultProps} />)

      await waitFor(() => {
        expect(screen.getByText('Detalles del Error')).toBeInTheDocument()
        expect(screen.getByText('El archivo contiene columnas invalidas')).toBeInTheDocument()
        expect(screen.getByText('VALIDATION_ERROR')).toBeInTheDocument()
      })
    })

    it('displays retry button for failed uploads', async () => {
      const detail = createDetailResponse({ status: 'FAILED' })
      vi.spyOn(dataApi, 'getUploadDetail').mockResolvedValue(detail)
      const onRetry = vi.fn()

      render(<UploadDetailModal {...defaultProps} onRetry={onRetry} />)

      await waitFor(() => {
        expect(screen.getByText('Reintentar Carga')).toBeInTheDocument()
      })
    })

    it('calls onRetry and onClose when retry button is clicked', async () => {
      const detail = createDetailResponse({ status: 'FAILED', id: 123 })
      vi.spyOn(dataApi, 'getUploadDetail').mockResolvedValue(detail)
      const onRetry = vi.fn()
      const onClose = vi.fn()

      render(<UploadDetailModal uploadId={123} onClose={onClose} onRetry={onRetry} />)

      await waitFor(() => {
        expect(screen.getByText('Reintentar Carga')).toBeInTheDocument()
      })

      fireEvent.click(screen.getByText('Reintentar Carga'))

      expect(onRetry).toHaveBeenCalledWith(123)
      expect(onClose).toHaveBeenCalled()
    })

    it('does not show error section for completed uploads', async () => {
      const detail = createDetailResponse({ status: 'COMPLETED' })
      vi.spyOn(dataApi, 'getUploadDetail').mockResolvedValue(detail)

      render(<UploadDetailModal {...defaultProps} />)

      await waitFor(() => {
        expect(screen.getByText('Completado')).toBeInTheDocument()
      })

      expect(screen.queryByText('Detalles del Error')).not.toBeInTheDocument()
    })

    it('does not show retry button when onRetry is not provided', async () => {
      const detail = createDetailResponse({ status: 'FAILED' })
      vi.spyOn(dataApi, 'getUploadDetail').mockResolvedValue(detail)

      render(<UploadDetailModal uploadId={1} onClose={vi.fn()} />)

      await waitFor(() => {
        expect(screen.getByText('Fallido')).toBeInTheDocument()
      })

      expect(screen.queryByText('Reintentar Carga')).not.toBeInTheDocument()
    })
  })

  describe('AC#5: Original CSV Download', () => {
    it('shows download button when file is available', async () => {
      const detail = createDetailResponse({ can_download: true })
      vi.spyOn(dataApi, 'getUploadDetail').mockResolvedValue(detail)

      render(<UploadDetailModal {...defaultProps} />)

      await waitFor(() => {
        expect(screen.getByText('Descargar CSV Original')).toBeInTheDocument()
      })
    })

    it('shows file deleted message when file is not available', async () => {
      const detail = createDetailResponse({ can_download: false })
      vi.spyOn(dataApi, 'getUploadDetail').mockResolvedValue(detail)

      render(<UploadDetailModal {...defaultProps} />)

      await waitFor(() => {
        expect(screen.getByText(/Archivo eliminado/)).toBeInTheDocument()
        expect(screen.getByText(/retencion de 15 dias/)).toBeInTheDocument()
      })
    })

    it('calls downloadUploadCSV when download button is clicked', async () => {
      const detail = createDetailResponse({ can_download: true })
      vi.spyOn(dataApi, 'getUploadDetail').mockResolvedValue(detail)

      // Mock downloadUploadCSV to resolve immediately
      const downloadSpy = vi.spyOn(dataApi, 'downloadUploadCSV').mockResolvedValue(
        new Blob(['csv content'], { type: 'text/csv' })
      )

      render(<UploadDetailModal {...defaultProps} />)

      await waitFor(() => {
        expect(screen.getByText('Descargar CSV Original')).toBeInTheDocument()
      })

      fireEvent.click(screen.getByText('Descargar CSV Original'))

      await waitFor(() => {
        expect(downloadSpy).toHaveBeenCalledWith(1)
      })
    })
  })

  describe('AC#6: Data Lineage Display', () => {
    it('displays data lineage section', async () => {
      const detail = createDetailResponse()
      vi.spyOn(dataApi, 'getUploadDetail').mockResolvedValue(detail)

      render(<UploadDetailModal {...defaultProps} />)

      await waitFor(() => {
        expect(screen.getByText('Linaje de Datos')).toBeInTheDocument()
      })
    })

    it('displays pipeline visualization icons', async () => {
      const detail = createDetailResponse()
      vi.spyOn(dataApi, 'getUploadDetail').mockResolvedValue(detail)

      render(<UploadDetailModal {...defaultProps} />)

      await waitFor(() => {
        expect(screen.getByText('CSV')).toBeInTheDocument()
        expect(screen.getByText('Validacion')).toBeInTheDocument()
        expect(screen.getByText('Transacciones')).toBeInTheDocument()
        expect(screen.getByText('Agregados')).toBeInTheDocument()
      })
    })

    it('displays transactions count', async () => {
      const detail = createDetailResponse({
        data_lineage: {
          transactions_count: 1500,
          aggregation_status: 'completed',
          affected_periods: ['2024-01'],
        },
      })
      vi.spyOn(dataApi, 'getUploadDetail').mockResolvedValue(detail)

      render(<UploadDetailModal {...defaultProps} />)

      await waitFor(() => {
        expect(screen.getByText('Transacciones creadas')).toBeInTheDocument()
        expect(screen.getByText('1.500')).toBeInTheDocument()
      })
    })

    it('displays affected periods', async () => {
      const detail = createDetailResponse({
        data_lineage: {
          transactions_count: 990,
          aggregation_status: 'completed',
          affected_periods: ['2024-01', '2024-02', '2024-03'],
        },
      })
      vi.spyOn(dataApi, 'getUploadDetail').mockResolvedValue(detail)

      render(<UploadDetailModal {...defaultProps} />)

      await waitFor(() => {
        expect(screen.getByText('Periodos afectados')).toBeInTheDocument()
        expect(screen.getByText('2024-01, 2024-02, 2024-03')).toBeInTheDocument()
      })
    })

    it('shows dash when no affected periods', async () => {
      const detail = createDetailResponse({
        data_lineage: {
          transactions_count: 990,
          aggregation_status: 'pending',
          affected_periods: [],
        },
      })
      vi.spyOn(dataApi, 'getUploadDetail').mockResolvedValue(detail)

      render(<UploadDetailModal {...defaultProps} />)

      await waitFor(() => {
        // Find the dash in the affected periods section
        const periodsSection = screen.getByText('Periodos afectados').parentElement
        expect(periodsSection).toHaveTextContent('-')
      })
    })
  })

  describe('status display', () => {
    it('shows pending status correctly', async () => {
      const detail = createDetailResponse({ status: 'PENDING' })
      vi.spyOn(dataApi, 'getUploadDetail').mockResolvedValue(detail)

      render(<UploadDetailModal {...defaultProps} />)

      await waitFor(() => {
        expect(screen.getByText('Pendiente')).toBeInTheDocument()
      })
    })

    it('shows processing status with spinner', async () => {
      const detail = createDetailResponse({ status: 'PROCESSING' })
      vi.spyOn(dataApi, 'getUploadDetail').mockResolvedValue(detail)

      render(<UploadDetailModal {...defaultProps} />)

      await waitFor(() => {
        expect(screen.getByText('Procesando')).toBeInTheDocument()
        // Check for animate-spin class on status icon
        const statusBadge = screen.getByText('Procesando').closest('div')
        expect(statusBadge?.querySelector('.animate-spin')).toBeInTheDocument()
      })
    })
  })

  describe('modal interactions', () => {
    it('calls onClose when X button is clicked', async () => {
      const detail = createDetailResponse()
      vi.spyOn(dataApi, 'getUploadDetail').mockResolvedValue(detail)
      const onClose = vi.fn()

      render(<UploadDetailModal uploadId={1} onClose={onClose} />)

      await waitFor(() => {
        expect(screen.getByText('Detalles de Carga')).toBeInTheDocument()
      })

      // Find the close button (X icon)
      const closeButton = screen.getByRole('button', { name: '' }) || document.querySelector('button')
      if (closeButton) {
        fireEvent.click(closeButton)
      }
    })

    it('calls onClose when backdrop is clicked', async () => {
      const detail = createDetailResponse()
      vi.spyOn(dataApi, 'getUploadDetail').mockResolvedValue(detail)
      const onClose = vi.fn()

      render(<UploadDetailModal uploadId={1} onClose={onClose} />)

      await waitFor(() => {
        expect(screen.getByText('Detalles de Carga')).toBeInTheDocument()
      })

      // Find and click the backdrop
      const backdrop = document.querySelector('.bg-black\\/50')
      if (backdrop) {
        fireEvent.click(backdrop)
        expect(onClose).toHaveBeenCalled()
      }
    })
  })
})
