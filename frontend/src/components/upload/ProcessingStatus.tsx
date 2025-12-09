/**
 * ProcessingStatus Component - Real-time CSV processing progress
 * Story 4.5 - Task 14 (AC#3, AC#4, AC#5)
 * Story 5.8 - Task 7: Cache invalidation flow (AC#8)
 *
 * Features:
 * - Polling status endpoint every 2 seconds
 * - Progress bar with percentage (0-100%)
 * - Processing states: pending, validating, processing, aggregating, completed, failed
 * - Rows processed / total display
 * - Estimated time remaining
 * - Success animation on completion
 * - Error details with download button
 * - Quality score badge
 * - Toast notification on completion
 * - "View Dashboard" button on success
 * - Story 5.8: Cache invalidation and "Nuevos datos disponibles" toast
 */

import { useEffect } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { CheckCircle, AlertCircle, Download, ArrowRight, Loader2, History } from 'lucide-react'
import { getUploadStatus } from '../../api/data'
import type { UploadStatus, QualityScore } from '../../types/upload'
import { showSuccess, showError, showInfo } from '../../utils/toast'
import { POSBadge } from './POSBadge'
import { useDashboardPrefetch } from '../../hooks/useDashboardPrefetch'
import { useCompanyStore } from '../../store/companyStore'

interface ProcessingStatusProps {
  uploadId: number
  onComplete?: () => void
  onError?: (error: string) => void
}

// Status display configuration (uppercase keys to match API)
// Story 4.5-6: Added enrichment and aggregation statuses
const STATUS_CONFIG: Record<UploadStatus, {
  label: string
  color: string
  icon: typeof Loader2
}> = {
  PENDING: { label: 'En Cola...', color: 'text-gray-600', icon: Loader2 },
  VALIDATING: { label: 'Validando Datos...', color: 'text-blue-600', icon: Loader2 },
  PROCESSING: { label: 'Procesando Transacciones...', color: 'text-blue-600', icon: Loader2 },
  // Story 4.5-5: Enrichment statuses
  ENRICHING: { label: 'Enriqueciendo Datos...', color: 'text-purple-600', icon: Loader2 },
  ENRICHED: { label: 'Datos Enriquecidos', color: 'text-purple-600', icon: Loader2 },
  ENRICHMENT_FAILED: { label: 'Error de Enriquecimiento', color: 'text-red-600', icon: AlertCircle },
  // Story 4.6: Aggregation status
  AGGREGATING: { label: 'Calculando Métricas...', color: 'text-blue-600', icon: Loader2 },
  COMPLETED: { label: 'Completado', color: 'text-green-600', icon: CheckCircle },
  FAILED: { label: 'Error', color: 'text-red-600', icon: AlertCircle },
}

// Quality score badge configuration
const QUALITY_CONFIG: Record<QualityScore, {
  label: string
  bgColor: string
  textColor: string
}> = {
  EXCELLENT: { label: 'Excelente', bgColor: 'bg-green-100', textColor: 'text-green-800' },
  GOOD: { label: 'Bueno', bgColor: 'bg-blue-100', textColor: 'text-blue-800' },
  FAIR: { label: 'Aceptable', bgColor: 'bg-yellow-100', textColor: 'text-yellow-800' },
  POOR: { label: 'Pobre', bgColor: 'bg-red-100', textColor: 'text-red-800' },
}

export function ProcessingStatus({ uploadId, onComplete, onError }: ProcessingStatusProps) {
  const navigate = useNavigate()
  const { invalidateDashboardCaches } = useDashboardPrefetch()
  const { selectedCompanyId } = useCompanyStore()

  // Poll status every 2 seconds while processing
  const { data: status, error, isError } = useQuery({
    queryKey: ['upload-status', uploadId],
    queryFn: () => getUploadStatus(uploadId),
    refetchInterval: (query) => {
      // Stop polling when completed or failed (including enrichment failure)
      // Note: react-query v5 passes Query object, data is in query.state.data
      const terminalStates: UploadStatus[] = ['COMPLETED', 'FAILED', 'ENRICHMENT_FAILED']
      const currentStatus = query.state.data?.status
      if (currentStatus && terminalStates.includes(currentStatus)) {
        return false
      }
      return 2000 // Poll every 2 seconds
    },
    retry: 3,
    retryDelay: 1000,
  })

  // Handle completion
  useEffect(() => {
    if (status?.status === 'COMPLETED') {
      showSuccess(
        `¡Datos cargados exitosamente! ${status.rows_processed} transacciones procesadas`
      )

      // Story 5.8 AC#8: Invalidate dashboard caches and show "Nuevos datos disponibles" toast
      if (selectedCompanyId) {
        invalidateDashboardCaches(selectedCompanyId)
        // Show toast notification about fresh data available
        showInfo('Nuevos datos disponibles - El dashboard se actualizará automáticamente')
      }

      onComplete?.()
    }
  }, [status?.status, status?.rows_processed, onComplete, selectedCompanyId, invalidateDashboardCaches])

  // Handle error (including enrichment failure)
  useEffect(() => {
    if (status?.status === 'FAILED' || status?.status === 'ENRICHMENT_FAILED') {
      const errorType = status.status === 'ENRICHMENT_FAILED' ? 'enriquecer' : 'procesar'
      showError(
        `Error al ${errorType} datos: ${status.error_log || 'Ocurrió un error desconocido'}`
      )
      onError?.(status.error_log || 'Processing failed')
    }
  }, [status?.status, status?.error_log, onError])

  // Handle query error
  useEffect(() => {
    if (isError && error) {
      showError('Error al obtener estado: No se pudo obtener el estado del procesamiento')
      onError?.('Failed to fetch upload status')
    }
  }, [isError, error, onError])

  if (!status) {
    return (
      <div className="flex flex-col items-center justify-center py-12">
        <Loader2 className="h-8 w-8 animate-spin text-blue-600" />
        <p className="mt-4 text-sm text-gray-600">Cargando estado...</p>
      </div>
    )
  }

  const config = STATUS_CONFIG[status.status]
  const StatusIcon = config.icon
  const progressPct = status.progress_pct ?? 0

  // Format processing time
  const formatTime = (seconds: number | null) => {
    if (seconds === null) return null
    if (seconds < 60) return `~${Math.ceil(seconds)}s`
    const minutes = Math.floor(seconds / 60)
    const remainingSeconds = Math.ceil(seconds % 60)
    return `~${minutes}m ${remainingSeconds}s`
  }

  // Download error report
  const downloadErrorReport = () => {
    if (!status.error_log) return

    const blob = new Blob([status.error_log], { type: 'text/plain' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `error-report-upload-${uploadId}.txt`
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    URL.revokeObjectURL(url)
  }

  // Navigate to dashboard
  const viewDashboard = () => {
    navigate('/dashboard')
  }

  return (
    <div className="w-full max-w-2xl mx-auto">
      {/* Status Header */}
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <StatusIcon
            className={`h-6 w-6 ${config.color} ${status.status !== 'COMPLETED' && status.status !== 'FAILED' ? 'animate-spin' : ''}`}
          />
          <div>
            <h3 className="text-lg font-semibold">{config.label}</h3>
            {status.status !== 'FAILED' && status.rows_total && (
              <p className="text-sm text-gray-600">
                {status.rows_processed ?? 0} / {status.rows_total} transacciones
              </p>
            )}
          </div>
        </div>

        {/* Quality Score Badge + POS Badge (Story 4-10: AC#6) */}
        <div className="flex items-center gap-2">
          {status.detected_pos_system && (
            <POSBadge
              posSystem={status.detected_pos_system}
              variant="inline"
              size="sm"
            />
          )}
          {status.quality_score && (
            <div className={`px-3 py-1 rounded-full text-sm font-medium ${QUALITY_CONFIG[status.quality_score].bgColor} ${QUALITY_CONFIG[status.quality_score].textColor}`}>
              Calidad: {QUALITY_CONFIG[status.quality_score].label} ({status.completeness_pct?.toFixed(0)}%)
            </div>
          )}
        </div>
      </div>

      {/* Progress Bar (only show when processing) */}
      {status.status !== 'COMPLETED' && status.status !== 'FAILED' && (
        <div className="mb-6">
          <div className="relative h-4 bg-gray-200 rounded-full overflow-hidden">
            <div
              role="progressbar"
              aria-valuenow={progressPct}
              aria-valuemin={0}
              aria-valuemax={100}
              className="absolute top-0 left-0 h-full bg-blue-600 transition-all duration-500 ease-out"
              style={{ width: `${progressPct}%` }}
            >
              <div className="h-full w-full bg-gradient-to-r from-transparent via-white/30 to-transparent animate-shimmer" />
            </div>
          </div>
          <div className="flex items-center justify-between mt-2">
            <span className="text-sm font-medium text-gray-700">{progressPct.toFixed(1)}%</span>
            {status.estimated_remaining_seconds !== null && (
              <span className="text-sm text-gray-600">
                Tiempo restante: {formatTime(status.estimated_remaining_seconds)}
              </span>
            )}
          </div>
        </div>
      )}

      {/* Success State */}
      {status.status === 'COMPLETED' && (
        <div className="bg-green-50 border border-green-200 rounded-lg p-6 mb-4 animate-in fade-in duration-500">
          <div className="flex items-start gap-4">
            <CheckCircle className="h-12 w-12 text-green-600 flex-shrink-0" />
            <div className="flex-1">
              <h4 className="text-lg font-semibold text-green-900 mb-2">
                ¡Datos cargados exitosamente!
              </h4>
              <p className="text-sm text-green-800 mb-2">
                {status.rows_processed} transacciones procesadas en {status.processing_time_ms ? (status.processing_time_ms / 1000).toFixed(1) : '?'} segundos
              </p>
              {/* Story 4-10: Show POS badge on completion (AC#6) */}
              {status.detected_pos_system && (
                <div className="mb-4">
                  <POSBadge
                    posSystem={status.detected_pos_system}
                    variant="compact"
                    size="sm"
                    showDescription={false}
                  />
                </div>
              )}
              <div className="flex gap-3">
                <button
                  onClick={viewDashboard}
                  className="flex items-center gap-2 px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 transition-colors"
                >
                  Ver Dashboard
                  <ArrowRight className="h-4 w-4" />
                </button>
                <button
                  onClick={() => navigate('/uploads')}
                  className="flex items-center gap-2 px-4 py-2 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 transition-colors"
                >
                  <History className="h-4 w-4" />
                  Ver Historial
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Error State (FAILED or ENRICHMENT_FAILED) */}
      {(status.status === 'FAILED' || status.status === 'ENRICHMENT_FAILED') && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-6 mb-4">
          <div className="flex items-start gap-4">
            <AlertCircle className="h-12 w-12 text-red-600 flex-shrink-0" />
            <div className="flex-1">
              <h4 className="text-lg font-semibold text-red-900 mb-2">
                {status.status === 'ENRICHMENT_FAILED'
                  ? 'Error al enriquecer datos'
                  : 'Error al procesar datos'}
              </h4>
              {status.error_log && (
                <>
                  <p className="text-sm text-red-800 mb-4 font-mono bg-red-100 p-3 rounded">
                    {status.error_log.split('\n')[0]}
                  </p>
                  <button
                    onClick={downloadErrorReport}
                    className="flex items-center gap-2 px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 transition-colors"
                  >
                    <Download className="h-4 w-4" />
                    Descargar Reporte de Error
                  </button>
                </>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Processing Info */}
      {status.status !== 'COMPLETED' && status.status !== 'FAILED' && status.status !== 'ENRICHMENT_FAILED' && (
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
          <p className="text-sm text-blue-800">
            <strong>Nota:</strong> Puedes cerrar esta ventana. El procesamiento continuará en segundo plano y podrás ver los datos en el dashboard cuando termine.
          </p>
        </div>
      )}
    </div>
  )
}
