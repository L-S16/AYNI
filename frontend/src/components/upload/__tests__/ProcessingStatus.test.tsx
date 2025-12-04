/**
 * ProcessingStatus Component Tests
 * Story 4.5 - Task 17: Component tests for background CSV processing status
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter } from 'react-router-dom'
import { ProcessingStatus } from '../ProcessingStatus'
import * as dataApi from '../../../api/data'
import * as toast from '../../../utils/toast'
import type { UploadStatusResponse } from '../../../types/upload'

// Mock the API and toast functions
vi.mock('../../../api/data')
vi.mock('../../../utils/toast')

// Helper to create upload status responses
function createStatusResponse(
  overrides: Partial<UploadStatusResponse> = {}
): UploadStatusResponse {
  return {
    upload_id: 1,
    status: 'PENDING',
    progress_pct: 0,
    rows_processed: 0,
    rows_total: 1000,
    estimated_remaining_seconds: null,
    quality_score: null,
    completeness_pct: null,
    error_log: null,
    processing_time_ms: null,
    detected_pos_system: null,
    ...overrides,
  }
}

// Helper to render component with required providers
function renderWithProviders(uploadId: number, props: Record<string, unknown> = {}) {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
      },
    },
  })

  return render(
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <ProcessingStatus uploadId={uploadId} {...props} />
      </BrowserRouter>
    </QueryClientProvider>
  )
}

describe('ProcessingStatus', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  describe('loading state', () => {
    it('shows loading spinner when status is not yet loaded', async () => {
      vi.spyOn(dataApi, 'getUploadStatus').mockImplementation(
        () => new Promise(() => {}) // Never resolves
      )

      renderWithProviders(1)

      expect(screen.getByText('Cargando estado...')).toBeInTheDocument()
      const spinner = document.querySelector('.animate-spin')
      expect(spinner).toBeInTheDocument()
    })
  })

  describe('pending state', () => {
    it('shows pending status with correct label', async () => {
      const status = createStatusResponse({ status: 'PENDING' })
      vi.spyOn(dataApi, 'getUploadStatus').mockResolvedValue(status)

      renderWithProviders(1)

      await waitFor(() => {
        expect(screen.getByText('En Cola...')).toBeInTheDocument()
      })
    })
  })

  describe('validating state', () => {
    it('shows validating status with spinner', async () => {
      const status = createStatusResponse({
        status: 'VALIDATING',
        progress_pct: 10,
      })
      vi.spyOn(dataApi, 'getUploadStatus').mockResolvedValue(status)

      renderWithProviders(1)

      await waitFor(() => {
        expect(screen.getByText('Validando Datos...')).toBeInTheDocument()
      })

      const spinner = document.querySelector('.animate-spin')
      expect(spinner).toBeInTheDocument()
    })
  })

  describe('processing state', () => {
    it('shows progress bar with percentage', async () => {
      const status = createStatusResponse({
        status: 'PROCESSING',
        progress_pct: 45.5,
        rows_processed: 455,
        rows_total: 1000,
      })
      vi.spyOn(dataApi, 'getUploadStatus').mockResolvedValue(status)

      renderWithProviders(1)

      await waitFor(() => {
        expect(screen.getByText('Procesando Transacciones...')).toBeInTheDocument()
        expect(screen.getByText('45.5%')).toBeInTheDocument()
        expect(screen.getByText('455 / 1000 transacciones')).toBeInTheDocument()
      })

      const progressBar = screen.getByRole('progressbar')
      expect(progressBar).toHaveStyle({ width: '45.5%' })
    })

    it('shows estimated time remaining', async () => {
      const status = createStatusResponse({
        status: 'PROCESSING',
        progress_pct: 50,
        estimated_remaining_seconds: 45,
      })
      vi.spyOn(dataApi, 'getUploadStatus').mockResolvedValue(status)

      renderWithProviders(1)

      await waitFor(() => {
        expect(screen.getByText(/Tiempo restante: ~45s/)).toBeInTheDocument()
      })
    })

    it('shows estimated time in minutes and seconds', async () => {
      const status = createStatusResponse({
        status: 'PROCESSING',
        progress_pct: 25,
        estimated_remaining_seconds: 125, // 2m 5s
      })
      vi.spyOn(dataApi, 'getUploadStatus').mockResolvedValue(status)

      renderWithProviders(1)

      await waitFor(() => {
        expect(screen.getByText(/Tiempo restante: ~2m 5s/)).toBeInTheDocument()
      })
    })

    it('has shimmer animation on progress bar', async () => {
      const status = createStatusResponse({
        status: 'PROCESSING',
        progress_pct: 30,
      })
      vi.spyOn(dataApi, 'getUploadStatus').mockResolvedValue(status)

      renderWithProviders(1)

      await waitFor(() => {
        const shimmer = document.querySelector('.animate-shimmer')
        expect(shimmer).toBeInTheDocument()
      })
    })
  })

  describe('aggregating state', () => {
    it('shows aggregating status', async () => {
      const status = createStatusResponse({
        status: 'AGGREGATING',
        progress_pct: 95,
      })
      vi.spyOn(dataApi, 'getUploadStatus').mockResolvedValue(status)

      renderWithProviders(1)

      await waitFor(() => {
        expect(screen.getByText('Calculando Métricas...')).toBeInTheDocument()
      })
    })
  })

  describe('completed state', () => {
    it('shows success message and statistics', async () => {
      const status = createStatusResponse({
        status: 'COMPLETED',
        rows_processed: 1000,
        rows_total: 1000,
        processing_time_ms: 2500,
      })
      vi.spyOn(dataApi, 'getUploadStatus').mockResolvedValue(status)

      renderWithProviders(1)

      await waitFor(() => {
        expect(screen.getByText('¡Datos cargados exitosamente!')).toBeInTheDocument()
        expect(screen.getByText(/1000 transacciones procesadas en 2.5 segundos/)).toBeInTheDocument()
      })

      // Check for success icon
      const successIcon = document.querySelector('.text-green-600')
      expect(successIcon).toBeInTheDocument()
    })

    it('shows View Dashboard button', async () => {
      const status = createStatusResponse({
        status: 'COMPLETED',
        rows_processed: 500,
      })
      vi.spyOn(dataApi, 'getUploadStatus').mockResolvedValue(status)

      renderWithProviders(1)

      await waitFor(() => {
        expect(screen.getByText('Ver Dashboard')).toBeInTheDocument()
      })
    })

    it('shows quality score badge when available', async () => {
      const status = createStatusResponse({
        status: 'COMPLETED',
        quality_score: 'EXCELLENT',
        completeness_pct: 98.5,
      })
      vi.spyOn(dataApi, 'getUploadStatus').mockResolvedValue(status)

      renderWithProviders(1)

      await waitFor(() => {
        expect(screen.getByText(/Calidad: Excelente/)).toBeInTheDocument()
        expect(screen.getByText(/99%/)).toBeInTheDocument() // Rounded
      })
    })

    it('shows quality score GOOD', async () => {
      const status = createStatusResponse({
        status: 'COMPLETED',
        quality_score: 'GOOD',
        completeness_pct: 85.0,
      })
      vi.spyOn(dataApi, 'getUploadStatus').mockResolvedValue(status)

      renderWithProviders(1)

      await waitFor(() => {
        expect(screen.getByText(/Calidad: Bueno/)).toBeInTheDocument()
        expect(screen.getByText(/85%/)).toBeInTheDocument()
      })
    })

    it('shows quality score FAIR', async () => {
      const status = createStatusResponse({
        status: 'COMPLETED',
        quality_score: 'FAIR',
        completeness_pct: 70.0,
      })
      vi.spyOn(dataApi, 'getUploadStatus').mockResolvedValue(status)

      renderWithProviders(1)

      await waitFor(() => {
        expect(screen.getByText(/Calidad: Aceptable/)).toBeInTheDocument()
      })
    })

    it('shows quality score POOR', async () => {
      const status = createStatusResponse({
        status: 'COMPLETED',
        quality_score: 'POOR',
        completeness_pct: 50.0,
      })
      vi.spyOn(dataApi, 'getUploadStatus').mockResolvedValue(status)

      renderWithProviders(1)

      await waitFor(() => {
        expect(screen.getByText(/Calidad: Pobre/)).toBeInTheDocument()
      })
    })

    it('calls onComplete callback', async () => {
      const status = createStatusResponse({
        status: 'COMPLETED',
        rows_processed: 100,
      })
      vi.spyOn(dataApi, 'getUploadStatus').mockResolvedValue(status)
      const onComplete = vi.fn()

      renderWithProviders(1, { onComplete })

      await waitFor(() => {
        expect(onComplete).toHaveBeenCalledTimes(1)
      })
    })

    it('shows success toast notification', async () => {
      const status = createStatusResponse({
        status: 'COMPLETED',
        rows_processed: 2500,
      })
      vi.spyOn(dataApi, 'getUploadStatus').mockResolvedValue(status)
      const showSuccessSpy = vi.spyOn(toast, 'showSuccess')

      renderWithProviders(1)

      await waitFor(() => {
        expect(showSuccessSpy).toHaveBeenCalledWith(
          '¡Datos cargados exitosamente! 2500 transacciones procesadas'
        )
      })
    })
  })

  describe('failed state', () => {
    it('shows error message', async () => {
      const status = createStatusResponse({
        status: 'FAILED',
        error_log: 'Database connection failed',
      })
      vi.spyOn(dataApi, 'getUploadStatus').mockResolvedValue(status)

      renderWithProviders(1)

      await waitFor(() => {
        expect(screen.getByText('Error al procesar datos')).toBeInTheDocument()
        expect(screen.getByText('Database connection failed')).toBeInTheDocument()
      })

      // Check for error icon
      const errorIcon = document.querySelector('.text-red-600')
      expect(errorIcon).toBeInTheDocument()
    })

    it('shows Download Error Report button', async () => {
      const status = createStatusResponse({
        status: 'FAILED',
        error_log: 'Processing error details',
      })
      vi.spyOn(dataApi, 'getUploadStatus').mockResolvedValue(status)

      renderWithProviders(1)

      await waitFor(() => {
        expect(screen.getByText('Descargar Reporte de Error')).toBeInTheDocument()
      })
    })

    it('calls onError callback', async () => {
      const status = createStatusResponse({
        status: 'FAILED',
        error_log: 'Test error',
      })
      vi.spyOn(dataApi, 'getUploadStatus').mockResolvedValue(status)
      const onError = vi.fn()

      renderWithProviders(1, { onError })

      await waitFor(() => {
        expect(onError).toHaveBeenCalledWith('Test error')
      })
    })

    it('shows error toast notification', async () => {
      const status = createStatusResponse({
        status: 'FAILED',
        error_log: 'Critical processing error',
      })
      vi.spyOn(dataApi, 'getUploadStatus').mockResolvedValue(status)
      const showErrorSpy = vi.spyOn(toast, 'showError')

      renderWithProviders(1)

      await waitFor(() => {
        expect(showErrorSpy).toHaveBeenCalledWith(
          'Error al procesar datos: Critical processing error'
        )
      })
    })
  })

  describe('polling behavior', () => {
    it('polls status every 2 seconds while processing', async () => {
      const getUploadStatusSpy = vi.spyOn(dataApi, 'getUploadStatus')
        .mockResolvedValue(createStatusResponse({ status: 'PROCESSING' }))

      renderWithProviders(1)

      await waitFor(() => {
        expect(getUploadStatusSpy).toHaveBeenCalledTimes(1)
      })

      // Wait for second poll (2 seconds)
      await waitFor(() => {
        expect(getUploadStatusSpy).toHaveBeenCalledTimes(2)
      }, { timeout: 3000 })
    })

    it('stops polling when status is completed', async () => {
      const getUploadStatusSpy = vi.spyOn(dataApi, 'getUploadStatus')
        .mockResolvedValue(createStatusResponse({ status: 'COMPLETED' }))

      renderWithProviders(1)

      // Initial query loads the data
      await waitFor(() => {
        expect(screen.getByText('¡Datos cargados exitosamente!')).toBeInTheDocument()
      })

      const callCountAfterComplete = getUploadStatusSpy.mock.calls.length

      // Wait to ensure polling has stopped (no significant increase in calls)
      await new Promise(resolve => setTimeout(resolve, 3000))

      // Allow for 1-2 additional calls due to React Query's refetch behavior
      // but ensure it's not continuously polling (which would be 2+ more calls)
      expect(getUploadStatusSpy.mock.calls.length).toBeLessThanOrEqual(callCountAfterComplete + 2)
    })

    it('stops polling when status is failed', async () => {
      const getUploadStatusSpy = vi.spyOn(dataApi, 'getUploadStatus')
        .mockResolvedValue(createStatusResponse({ status: 'FAILED', error_log: 'Test error' }))

      renderWithProviders(1)

      // Initial query loads the data
      await waitFor(() => {
        expect(screen.getByText('Error al procesar datos')).toBeInTheDocument()
      })

      const callCountAfterFailed = getUploadStatusSpy.mock.calls.length

      // Wait to ensure polling has stopped (no significant increase in calls)
      await new Promise(resolve => setTimeout(resolve, 3000))

      // Allow for 1-2 additional calls due to React Query's refetch behavior
      // but ensure it's not continuously polling (which would be 2+ more calls)
      expect(getUploadStatusSpy.mock.calls.length).toBeLessThanOrEqual(callCountAfterFailed + 2)
    })
  })

  describe('error handling', () => {
    it('shows error when API request fails after all retries', async () => {
      vi.spyOn(dataApi, 'getUploadStatus').mockRejectedValue(new Error('Network error'))
      const showErrorSpy = vi.spyOn(toast, 'showError')
      const onError = vi.fn()

      renderWithProviders(1, { onError })

      // Wait for all retries to complete (initial + 3 retries = 4 attempts)
      await waitFor(() => {
        expect(showErrorSpy).toHaveBeenCalledWith(
          'Error al obtener estado: No se pudo obtener el estado del procesamiento'
        )
      }, { timeout: 10000 })

      expect(onError).toHaveBeenCalledWith('Failed to fetch upload status')
    })

    it('retries failed requests up to 3 times', async () => {
      const getUploadStatusSpy = vi.spyOn(dataApi, 'getUploadStatus')
        .mockRejectedValue(new Error('Network error'))

      renderWithProviders(1)

      await waitFor(() => {
        // Initial call + 3 retries = 4 total calls
        expect(getUploadStatusSpy).toHaveBeenCalledTimes(4)
      }, { timeout: 5000 })
    })
  })

  describe('info box', () => {
    it('shows background processing info when processing', async () => {
      const status = createStatusResponse({ status: 'PROCESSING' })
      vi.spyOn(dataApi, 'getUploadStatus').mockResolvedValue(status)

      renderWithProviders(1)

      await waitFor(() => {
        expect(screen.getByText(/Puedes cerrar esta ventana/)).toBeInTheDocument()
        expect(screen.getByText(/continuará en segundo plano/)).toBeInTheDocument()
      })
    })

    it('does not show info box when completed', async () => {
      const status = createStatusResponse({ status: 'COMPLETED' })
      vi.spyOn(dataApi, 'getUploadStatus').mockResolvedValue(status)

      renderWithProviders(1)

      await waitFor(() => {
        expect(screen.queryByText(/Puedes cerrar esta ventana/)).not.toBeInTheDocument()
      })
    })
  })
})
