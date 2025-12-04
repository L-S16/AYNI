/**
 * Upload Detail Modal Component
 * Story 4.8 - AC#3: Upload Details View
 * Story 4.8 - AC#4: Error Details for Failed Uploads
 * Story 4.8 - AC#5: Original CSV Download
 * Story 4.8 - AC#6: Data Lineage Display
 */

import { useState, useEffect } from 'react'
import {
  X,
  FileSpreadsheet,
  Clock,
  MapPin,
  User,
  Calendar,
  CheckCircle,
  XCircle,
  AlertTriangle,
  Download,
  RefreshCw,
  FileX,
  ArrowRight,
  Loader2,
  Database,
  BarChart3,
  Info,
} from 'lucide-react'
import {
  getUploadDetail,
  downloadUploadCSV,
  type UploadDetailResponse,
} from '../../api/data'
import { POSBadge } from './POSBadge'

interface UploadDetailModalProps {
  uploadId: number
  onClose: () => void
  onRetry?: (uploadId: number) => void
}

// Quality score colors
const QUALITY_COLORS: Record<string, string> = {
  EXCELLENT: 'bg-green-100 text-green-800',
  GOOD: 'bg-blue-100 text-blue-800',
  FAIR: 'bg-yellow-100 text-yellow-800',
  POOR: 'bg-red-100 text-red-800',
}

const QUALITY_LABELS: Record<string, string> = {
  EXCELLENT: 'Excelente',
  GOOD: 'Bueno',
  FAIR: 'Regular',
  POOR: 'Pobre',
}

// Status configuration
const STATUS_CONFIG: Record<string, { icon: typeof Clock; color: string; label: string; bgColor: string }> = {
  PENDING: {
    icon: Clock,
    color: 'text-yellow-500',
    label: 'Pendiente',
    bgColor: 'bg-yellow-50',
  },
  VALIDATING: {
    icon: Loader2,
    color: 'text-blue-500',
    label: 'Validando',
    bgColor: 'bg-blue-50',
  },
  PROCESSING: {
    icon: Loader2,
    color: 'text-blue-500',
    label: 'Procesando',
    bgColor: 'bg-blue-50',
  },
  AGGREGATING: {
    icon: Loader2,
    color: 'text-purple-500',
    label: 'Agregando',
    bgColor: 'bg-purple-50',
  },
  COMPLETED: {
    icon: CheckCircle,
    color: 'text-green-500',
    label: 'Completado',
    bgColor: 'bg-green-50',
  },
  FAILED: {
    icon: XCircle,
    color: 'text-red-500',
    label: 'Fallido',
    bgColor: 'bg-red-50',
  },
}

const MODE_LABELS: Record<string, string> = {
  REPLACE: 'Reemplazar todo',
  APPEND: 'Agregar a existentes',
}

function formatDate(dateString: string): string {
  const date = new Date(dateString)
  return date.toLocaleString('es-CL', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

function formatDateRange(dateMin: string | null, dateMax: string | null): string {
  if (!dateMin || !dateMax) return '-'
  const minDate = new Date(dateMin)
  const maxDate = new Date(dateMax)
  const formatOptions: Intl.DateTimeFormatOptions = {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  }
  const minStr = minDate.toLocaleDateString('es-CL', formatOptions)
  const maxStr = maxDate.toLocaleDateString('es-CL', formatOptions)
  if (minStr === maxStr) return minStr
  return `${minStr} - ${maxStr}`
}

function formatBytes(bytes: number | null): string {
  if (!bytes) return '-'
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

function formatDuration(ms: number | null): string {
  if (!ms) return '-'
  if (ms < 1000) return `${ms}ms`
  return `${(ms / 1000).toFixed(1)}s`
}

export default function UploadDetailModal({
  uploadId,
  onClose,
  onRetry,
}: UploadDetailModalProps) {
  const [detail, setDetail] = useState<UploadDetailResponse | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [downloadLoading, setDownloadLoading] = useState(false)

  useEffect(() => {
    const loadDetail = async () => {
      setIsLoading(true)
      setError(null)
      try {
        const data = await getUploadDetail(uploadId)
        setDetail(data)
      } catch (err) {
        console.error('Error loading upload detail:', err)
        setError('Error al cargar los detalles de la carga')
      } finally {
        setIsLoading(false)
      }
    }

    loadDetail()
  }, [uploadId])

  const handleDownload = async () => {
    if (!detail) return
    setDownloadLoading(true)
    try {
      const blob = await downloadUploadCSV(detail.id)
      const url = window.URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = detail.filename
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      window.URL.revokeObjectURL(url)
    } catch (err) {
      console.error('Error downloading CSV:', err)
      setError('Error al descargar el archivo CSV')
    } finally {
      setDownloadLoading(false)
    }
  }

  const handleRetry = () => {
    if (onRetry && detail) {
      onRetry(detail.id)
      onClose()
    }
  }

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      <div className="flex min-h-screen items-center justify-center p-4">
        {/* Backdrop */}
        <div
          className="fixed inset-0 bg-black/50 transition-opacity"
          onClick={onClose}
        />

        {/* Modal */}
        <div className="relative bg-white rounded-lg shadow-xl max-w-2xl w-full max-h-[90vh] overflow-y-auto z-10">
          {/* Header */}
          <div className="sticky top-0 bg-white border-b border-gray-200 px-6 py-4 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <FileSpreadsheet className="w-5 h-5 text-gray-400" />
              <h2 className="text-lg font-semibold text-gray-900">
                Detalles de Carga
              </h2>
            </div>
            <button
              onClick={onClose}
              className="text-gray-400 hover:text-gray-600"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {/* Content */}
          <div className="px-6 py-4">
            {isLoading ? (
              <div className="flex items-center justify-center py-12">
                <Loader2 className="w-8 h-8 animate-spin text-blue-500" />
              </div>
            ) : error ? (
              <div className="text-center py-12">
                <AlertTriangle className="w-12 h-12 text-red-400 mx-auto mb-4" />
                <p className="text-red-600">{error}</p>
              </div>
            ) : detail ? (
              <div className="space-y-6">
                {/* File Info Section */}
                <section>
                  <h3 className="text-sm font-medium text-gray-500 uppercase tracking-wider mb-3">
                    Informacion del Archivo
                  </h3>
                  <div className="bg-gray-50 rounded-lg p-4 space-y-3">
                    <div className="flex justify-between">
                      <span className="text-gray-600">Nombre</span>
                      <span className="font-medium text-gray-900 truncate max-w-[300px]">
                        {detail.filename}
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-600">Tamano</span>
                      <span className="text-gray-900">{formatBytes(detail.file_size_bytes)}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-600">Modo</span>
                      <span className="text-gray-900">{MODE_LABELS[detail.mode]}</span>
                    </div>
                    <div className="flex justify-between items-center">
                      <span className="text-gray-600">Estado</span>
                      {(() => {
                        const statusConfig = STATUS_CONFIG[detail.status]
                        const StatusIcon = statusConfig.icon
                        return (
                          <div className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium ${statusConfig.bgColor}`}>
                            <StatusIcon className={`w-3.5 h-3.5 ${statusConfig.color} ${['PROCESSING', 'VALIDATING', 'AGGREGATING'].includes(detail.status) ? 'animate-spin' : ''}`} />
                            <span className={statusConfig.color}>{statusConfig.label}</span>
                          </div>
                        )
                      })()}
                    </div>
                    {detail.quality_score && (
                      <div className="flex justify-between items-center">
                        <span className="text-gray-600">Calidad</span>
                        <span className={`px-2 py-1 rounded-full text-xs font-medium ${QUALITY_COLORS[detail.quality_score]}`}>
                          {QUALITY_LABELS[detail.quality_score]}
                        </span>
                      </div>
                    )}
                  </div>
                </section>

                {/* Story 4-10: POS System Badge (AC#3) */}
                {detail.detected_pos_system && (
                  <section>
                    <h3 className="text-sm font-medium text-gray-500 uppercase tracking-wider mb-3">
                      Sistema POS Detectado
                    </h3>
                    <POSBadge
                      posSystem={detail.detected_pos_system}
                      isVerified={detail.detected_pos_system !== 'generic_chilean'}
                      size="md"
                      variant="full"
                      showDescription={true}
                    />
                  </section>
                )}

                {/* Location & User Section */}
                <section>
                  <h3 className="text-sm font-medium text-gray-500 uppercase tracking-wider mb-3">
                    Ubicacion y Usuario
                  </h3>
                  <div className="grid grid-cols-2 gap-4">
                    <div className="flex items-center gap-2 text-gray-600">
                      <MapPin className="w-4 h-4" />
                      <span>{detail.location_name || '-'}</span>
                    </div>
                    <div className="flex items-center gap-2 text-gray-600">
                      <User className="w-4 h-4" />
                      <span>{detail.uploaded_by || '-'}</span>
                    </div>
                    <div className="flex items-center gap-2 text-gray-600">
                      <Calendar className="w-4 h-4" />
                      <span>{formatDate(detail.created_at)}</span>
                    </div>
                    <div className="flex items-center gap-2 text-gray-600">
                      <Clock className="w-4 h-4" />
                      <span>Duracion: {formatDuration(detail.processing_time_ms)}</span>
                    </div>
                  </div>
                </section>

                {/* Validation Summary Section (AC#3) */}
                <section>
                  <h3 className="text-sm font-medium text-gray-500 uppercase tracking-wider mb-3">
                    Resumen de Validacion
                  </h3>
                  <div className="grid grid-cols-3 gap-4">
                    <div className="bg-green-50 rounded-lg p-3 text-center">
                      <p className="text-2xl font-bold text-green-600">
                        {detail.validation_summary.valid_rows.toLocaleString('es-CL')}
                      </p>
                      <p className="text-xs text-green-700">Filas validas</p>
                    </div>
                    <div className="bg-red-50 rounded-lg p-3 text-center">
                      <p className="text-2xl font-bold text-red-600">
                        {detail.validation_summary.rejected_rows.toLocaleString('es-CL')}
                      </p>
                      <p className="text-xs text-red-700">Rechazadas</p>
                    </div>
                    <div className="bg-gray-50 rounded-lg p-3 text-center">
                      <p className="text-2xl font-bold text-gray-600">
                        {(detail.rows_total || 0).toLocaleString('es-CL')}
                      </p>
                      <p className="text-xs text-gray-500">Total</p>
                    </div>
                  </div>
                </section>

                {/* Data Date Range */}
                {(detail.data_date_min || detail.data_date_max) && (
                  <section>
                    <h3 className="text-sm font-medium text-gray-500 uppercase tracking-wider mb-3">
                      Rango de Datos
                    </h3>
                    <div className="bg-blue-50 rounded-lg p-3 flex items-center justify-center gap-2">
                      <Calendar className="w-4 h-4 text-blue-600" />
                      <span className="text-blue-800 font-medium">
                        {formatDateRange(detail.data_date_min, detail.data_date_max)}
                      </span>
                    </div>
                  </section>
                )}

                {/* Mapping Template (AC#3) */}
                {detail.mapping_template_name && (
                  <section>
                    <h3 className="text-sm font-medium text-gray-500 uppercase tracking-wider mb-3">
                      Plantilla de Mapeo
                    </h3>
                    <div className="bg-gray-50 rounded-lg p-3">
                      <span className="text-gray-900 font-medium">
                        {detail.mapping_template_name}
                      </span>
                    </div>
                  </section>
                )}

                {/* Error Details (AC#4) */}
                {detail.status === 'FAILED' && (detail.error_message || detail.error_log) && (
                  <section>
                    <h3 className="text-sm font-medium text-red-600 uppercase tracking-wider mb-3">
                      Detalles del Error
                    </h3>
                    <div className="bg-red-50 border border-red-200 rounded-lg p-4 space-y-2">
                      {detail.error_type && (
                        <p className="text-sm">
                          <span className="font-medium text-red-800">Tipo:</span>{' '}
                          <span className="text-red-700">{detail.error_type}</span>
                        </p>
                      )}
                      {detail.error_message && (
                        <p className="text-sm text-red-700">{detail.error_message}</p>
                      )}
                    </div>
                  </section>
                )}

                {/* Data Lineage (AC#6) */}
                <section>
                  <h3 className="text-sm font-medium text-gray-500 uppercase tracking-wider mb-3">
                    Linaje de Datos
                  </h3>
                  <div className="bg-gray-50 rounded-lg p-4">
                    {/* Pipeline visualization */}
                    <div className="flex items-center justify-between text-sm mb-4">
                      <div className="flex flex-col items-center">
                        <div className="w-10 h-10 bg-blue-100 rounded-full flex items-center justify-center mb-1">
                          <FileSpreadsheet className="w-5 h-5 text-blue-600" />
                        </div>
                        <span className="text-xs text-gray-500">CSV</span>
                      </div>
                      <ArrowRight className="w-4 h-4 text-gray-400" />
                      <div className="flex flex-col items-center">
                        <div className="w-10 h-10 bg-green-100 rounded-full flex items-center justify-center mb-1">
                          <CheckCircle className="w-5 h-5 text-green-600" />
                        </div>
                        <span className="text-xs text-gray-500">Validacion</span>
                      </div>
                      <ArrowRight className="w-4 h-4 text-gray-400" />
                      <div className="flex flex-col items-center">
                        <div className="w-10 h-10 bg-purple-100 rounded-full flex items-center justify-center mb-1">
                          <Database className="w-5 h-5 text-purple-600" />
                        </div>
                        <span className="text-xs text-gray-500">Transacciones</span>
                      </div>
                      <ArrowRight className="w-4 h-4 text-gray-400" />
                      <div className="flex flex-col items-center">
                        <div className={`w-10 h-10 rounded-full flex items-center justify-center mb-1 ${
                          detail.data_lineage.aggregation_status === 'completed'
                            ? 'bg-green-100'
                            : detail.data_lineage.aggregation_status === 'failed'
                            ? 'bg-red-100'
                            : 'bg-yellow-100'
                        }`}>
                          <BarChart3 className={`w-5 h-5 ${
                            detail.data_lineage.aggregation_status === 'completed'
                              ? 'text-green-600'
                              : detail.data_lineage.aggregation_status === 'failed'
                              ? 'text-red-600'
                              : 'text-yellow-600'
                          }`} />
                        </div>
                        <span className="text-xs text-gray-500">Agregados</span>
                      </div>
                    </div>

                    {/* Stats */}
                    <div className="grid grid-cols-2 gap-4 pt-3 border-t border-gray-200">
                      <div>
                        <p className="text-xs text-gray-500">Transacciones creadas</p>
                        <p className="text-lg font-semibold text-gray-900">
                          {detail.data_lineage.transactions_count.toLocaleString('es-CL')}
                        </p>
                      </div>
                      <div>
                        <p className="text-xs text-gray-500">Periodos afectados</p>
                        <p className="text-sm text-gray-900">
                          {detail.data_lineage.affected_periods.length > 0
                            ? detail.data_lineage.affected_periods.join(', ')
                            : '-'}
                        </p>
                      </div>
                    </div>
                  </div>
                </section>

                {/* File Download Section (AC#5) */}
                <section className="pt-2 border-t border-gray-200">
                  {detail.can_download ? (
                    <button
                      onClick={handleDownload}
                      disabled={downloadLoading}
                      className="w-full flex items-center justify-center gap-2 px-4 py-2.5 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:opacity-50 transition-colors"
                    >
                      {downloadLoading ? (
                        <>
                          <Loader2 className="w-4 h-4 animate-spin" />
                          Descargando...
                        </>
                      ) : (
                        <>
                          <Download className="w-4 h-4" />
                          Descargar CSV Original
                        </>
                      )}
                    </button>
                  ) : (
                    <div className="flex items-center justify-center gap-2 px-4 py-2.5 bg-gray-100 text-gray-500 rounded-md">
                      <FileX className="w-4 h-4" />
                      <span>Archivo eliminado (retencion de 15 dias)</span>
                      <div className="relative group">
                        <Info className="w-4 h-4 text-gray-400 cursor-help" />
                        <div className="absolute bottom-full left-1/2 -translate-x-1/2 mb-2 hidden group-hover:block w-64 p-2 bg-gray-800 text-white text-xs rounded shadow-lg z-10">
                          Por cumplimiento con Ley 19.628, los archivos CSV se eliminan automaticamente despues de 15 dias de procesamiento.
                        </div>
                      </div>
                    </div>
                  )}

                  {/* Retry button for failed uploads (AC#4) */}
                  {detail.status === 'FAILED' && onRetry && (
                    <button
                      onClick={handleRetry}
                      className="w-full mt-2 flex items-center justify-center gap-2 px-4 py-2.5 border border-gray-300 text-gray-700 rounded-md hover:bg-gray-50 transition-colors"
                    >
                      <RefreshCw className="w-4 h-4" />
                      Reintentar Carga
                    </button>
                  )}
                </section>
              </div>
            ) : null}
          </div>
        </div>
      </div>
    </div>
  )
}
