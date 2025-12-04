/**
 * Upload History Page
 * Story 4.5 - Shows all uploads for the company with status and stats
 * Story 4.5.1 - Upload deletion (revert) feature
 * Story 4.8 - Upload History with filters, detail view, and data lineage
 */

import { useState, useEffect, useCallback } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import {
  FileSpreadsheet,
  CheckCircle,
  XCircle,
  Clock,
  Loader2,
  RefreshCw,
  ArrowLeft,
  Upload,
  ChevronLeft,
  ChevronRight,
  Trash2,
  AlertTriangle,
  X,
  Download,
  FileX,
  User,
} from 'lucide-react'
import {
  listUploads,
  previewUploadDeletion,
  deleteUpload,
  downloadUploadCSV,
  type UploadListItem,
  type UploadListResponse,
  type UploadListFilters,
  type UploadDeletionPreviewResponse,
} from '../api/data'
import { getMyCompany } from '../api/companies'
import UploadHistoryFilters from '../components/upload/UploadHistoryFilters'
import UploadDetailModal from '../components/upload/UploadDetailModal'
import { POSBadge } from '../components/upload/POSBadge'

// Quality score colors (keys match API uppercase values)
const QUALITY_COLORS: Record<string, string> = {
  EXCELLENT: 'bg-green-100 text-green-800',
  GOOD: 'bg-blue-100 text-blue-800',
  FAIR: 'bg-yellow-100 text-yellow-800',
  POOR: 'bg-red-100 text-red-800',
}

// Quality score labels in Spanish
const QUALITY_LABELS: Record<string, string> = {
  EXCELLENT: 'Excelente',
  GOOD: 'Bueno',
  FAIR: 'Regular',
  POOR: 'Pobre',
}

// Status icons and colors (keys match API uppercase values)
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

// Mode labels in Spanish (keys match API uppercase values)
const MODE_LABELS: Record<string, string> = {
  REPLACE: 'Reemplazar todo',
  APPEND: 'Agregar a existentes',
}

interface Location {
  id: number
  name: string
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

function formatDuration(ms: number | null): string {
  if (!ms) return '-'
  if (ms < 1000) return `${ms}ms`
  return `${(ms / 1000).toFixed(1)}s`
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

export default function UploadHistory() {
  const navigate = useNavigate()
  const [searchParams, setSearchParams] = useSearchParams()

  const [data, setData] = useState<UploadListResponse | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [page, setPage] = useState(1)
  const pageSize = 10

  // Filters state (Story 4.8 - AC#2, Story 4-10 - AC#7)
  const [filters, setFilters] = useState<UploadListFilters>(() => {
    // Initialize from URL params
    const locationId = searchParams.get('location_id')
    const status = searchParams.get('status')
    const dateFrom = searchParams.get('date_from')
    const dateTo = searchParams.get('date_to')
    const posSystem = searchParams.get('pos_system')  // Story 4-10: AC#7
    return {
      location_id: locationId ? parseInt(locationId, 10) : undefined,
      status: status || undefined,
      date_from: dateFrom || undefined,
      date_to: dateTo || undefined,
      pos_system: posSystem || undefined,  // Story 4-10: AC#7
    }
  })

  // Locations for filter dropdown
  const [locations, setLocations] = useState<Location[]>([])

  // Detail modal state (Story 4.8 - AC#3)
  const [selectedUploadId, setSelectedUploadId] = useState<number | null>(null)

  // Deletion modal state
  const [deleteModalOpen, setDeleteModalOpen] = useState(false)
  const [deletePreview, setDeletePreview] = useState<UploadDeletionPreviewResponse | null>(null)
  const [deleteLoading, setDeleteLoading] = useState(false)
  const [confirmText, setConfirmText] = useState('')
  const [deleteError, setDeleteError] = useState<string | null>(null)
  const [successMessage, setSuccessMessage] = useState<string | null>(null)

  // Load locations for filter (from company data)
  useEffect(() => {
    const loadLocations = async () => {
      try {
        const company = await getMyCompany()
        if (company?.locations) {
          setLocations(company.locations.map(loc => ({ id: loc.id, name: loc.name })))
        }
      } catch (err) {
        console.error('Error loading locations:', err)
      }
    }
    loadLocations()
  }, [])

  const loadUploads = useCallback(async () => {
    setIsLoading(true)
    setError(null)
    try {
      const response = await listUploads(page, pageSize, filters)
      setData(response)
    } catch (err) {
      console.error('Error loading uploads:', err)
      setError('Error al cargar el historial de cargas')
    } finally {
      setIsLoading(false)
    }
  }, [page, pageSize, filters])

  // Update URL params when filters change (Story 4.8 - AC#2, Story 4-10 - AC#7)
  const handleFiltersChange = (newFilters: UploadListFilters) => {
    setFilters(newFilters)
    setPage(1) // Reset to first page when filters change

    // Update URL params for shareable links
    const params = new URLSearchParams()
    if (newFilters.location_id) {
      params.set('location_id', newFilters.location_id.toString())
    }
    if (newFilters.status) {
      params.set('status', newFilters.status)
    }
    if (newFilters.date_from) {
      params.set('date_from', newFilters.date_from)
    }
    if (newFilters.date_to) {
      params.set('date_to', newFilters.date_to)
    }
    // Story 4-10: AC#7 - POS system filter URL param
    if (newFilters.pos_system) {
      params.set('pos_system', newFilters.pos_system)
    }
    setSearchParams(params)
  }

  // Open delete modal and fetch preview
  const handleDeleteClick = async (e: React.MouseEvent, upload: UploadListItem) => {
    e.stopPropagation() // Prevent row click
    setDeleteLoading(true)
    setDeleteError(null)
    setConfirmText('')
    setDeleteModalOpen(true)

    try {
      const preview = await previewUploadDeletion(upload.id)
      setDeletePreview(preview)
    } catch (err) {
      console.error('Error loading deletion preview:', err)
      setDeleteError('Error al cargar la vista previa de eliminacion')
    } finally {
      setDeleteLoading(false)
    }
  }

  // Close delete modal
  const handleCloseDeleteModal = () => {
    setDeleteModalOpen(false)
    setDeletePreview(null)
    setConfirmText('')
    setDeleteError(null)
  }

  // Confirm deletion
  const handleConfirmDelete = async () => {
    if (!deletePreview || confirmText !== 'ELIMINAR') return

    setDeleteLoading(true)
    setDeleteError(null)

    try {
      const result = await deleteUpload(deletePreview.upload_id, confirmText)
      handleCloseDeleteModal()
      setSuccessMessage(
        `Se eliminaron ${result.rows_deleted} transacciones del archivo "${result.filename}"`
      )
      // Refresh the uploads list
      loadUploads()
      // Clear success message after 5 seconds
      setTimeout(() => setSuccessMessage(null), 5000)
    } catch (err: unknown) {
      console.error('Error deleting upload:', err)
      const errorMessage =
        err instanceof Error ? err.message : 'Error al eliminar la carga'
      setDeleteError(errorMessage)
    } finally {
      setDeleteLoading(false)
    }
  }

  // Handle CSV download (Story 4.7 - AC#5)
  const handleDownloadCSV = async (e: React.MouseEvent, upload: UploadListItem) => {
    e.stopPropagation() // Prevent row click
    try {
      const blob = await downloadUploadCSV(upload.id)

      // Create a download link and trigger it
      const url = window.URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = upload.filename
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      window.URL.revokeObjectURL(url)
    } catch (err) {
      console.error('Error downloading CSV:', err)
      setError('Error al descargar el archivo CSV')
    }
  }

  // Handle row click to open detail modal (Story 4.8 - AC#3)
  const handleRowClick = (upload: UploadListItem) => {
    setSelectedUploadId(upload.id)
  }

  useEffect(() => {
    loadUploads()
  }, [loadUploads])

  // Auto-refresh if any uploads are processing
  useEffect(() => {
    if (!data) return
    const hasProcessing = data.uploads.some(
      (u) => u.status === 'PROCESSING' || u.status === 'PENDING' || u.status === 'VALIDATING' || u.status === 'AGGREGATING'
    )
    if (hasProcessing) {
      const interval = setInterval(loadUploads, 3000)
      return () => clearInterval(interval)
    }
  }, [data, loadUploads])

  const totalPages = data ? Math.ceil(data.total / pageSize) : 0

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center gap-4">
              <button
                onClick={() => navigate('/dashboard')}
                className="text-gray-500 hover:text-gray-700"
              >
                <ArrowLeft className="w-5 h-5" />
              </button>
              <h1 className="text-xl font-semibold text-gray-900">
                Historial de Cargas
              </h1>
            </div>
            <div className="flex items-center gap-3">
              <button
                onClick={loadUploads}
                disabled={isLoading}
                className="flex items-center gap-2 px-3 py-2 text-sm text-gray-600 hover:text-gray-900 hover:bg-gray-100 rounded-md"
              >
                <RefreshCw className={`w-4 h-4 ${isLoading ? 'animate-spin' : ''}`} />
                Actualizar
              </button>
              <button
                onClick={() => navigate('/upload')}
                className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700"
              >
                <Upload className="w-4 h-4" />
                Nueva Carga
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {error && (
          <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-lg text-red-700">
            {error}
          </div>
        )}

        {successMessage && (
          <div className="mb-6 p-4 bg-green-50 border border-green-200 rounded-lg text-green-700 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <CheckCircle className="w-5 h-5" />
              <span>{successMessage}</span>
            </div>
            <button
              onClick={() => setSuccessMessage(null)}
              className="text-green-500 hover:text-green-700"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        )}

        {/* Filters (Story 4.8 - AC#2) */}
        <UploadHistoryFilters
          filters={filters}
          onFiltersChange={handleFiltersChange}
          locations={locations}
          isLoading={isLoading}
        />

        {isLoading && !data ? (
          <div className="flex items-center justify-center h-64">
            <div className="flex flex-col items-center gap-3">
              <Loader2 className="w-8 h-8 animate-spin text-blue-500" />
              <p className="text-gray-500">Cargando historial...</p>
            </div>
          </div>
        ) : data && data.uploads.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-64 bg-white rounded-lg border border-gray-200">
            <FileSpreadsheet className="w-12 h-12 text-gray-300 mb-4" />
            <h3 className="text-lg font-medium text-gray-900 mb-2">
              {Object.keys(filters).some((k) => filters[k as keyof UploadListFilters])
                ? 'No se encontraron cargas con estos filtros'
                : 'Aun no has subido datos'}
            </h3>
            <p className="text-gray-500 mb-4">
              {Object.keys(filters).some((k) => filters[k as keyof UploadListFilters])
                ? 'Intenta ajustar los filtros'
                : 'Comienza subiendo tu primer archivo CSV'}
            </p>
            <button
              onClick={() => navigate('/upload')}
              className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700"
            >
              <Upload className="w-4 h-4" />
              Subir Archivo
            </button>
          </div>
        ) : data ? (
          <>
            {/* Stats Summary */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
              <div className="bg-white rounded-lg border border-gray-200 p-4">
                <p className="text-sm text-gray-500">Total de Cargas</p>
                <p className="text-2xl font-semibold text-gray-900">{data.total}</p>
              </div>
              <div className="bg-white rounded-lg border border-gray-200 p-4">
                <p className="text-sm text-gray-500">Completadas</p>
                <p className="text-2xl font-semibold text-green-600">
                  {data.uploads.filter((u) => u.status === 'COMPLETED').length}
                </p>
              </div>
              <div className="bg-white rounded-lg border border-gray-200 p-4">
                <p className="text-sm text-gray-500">En Proceso</p>
                <p className="text-2xl font-semibold text-blue-600">
                  {data.uploads.filter((u) => u.status === 'PROCESSING' || u.status === 'PENDING' || u.status === 'VALIDATING' || u.status === 'AGGREGATING').length}
                </p>
              </div>
              <div className="bg-white rounded-lg border border-gray-200 p-4">
                <p className="text-sm text-gray-500">Fallidas</p>
                <p className="text-2xl font-semibold text-red-600">
                  {data.uploads.filter((u) => u.status === 'FAILED').length}
                </p>
              </div>
            </div>

            {/* Upload Table */}
            <div className="bg-white rounded-lg border border-gray-200 overflow-x-auto">
              <table className="min-w-full divide-y divide-gray-200">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Archivo
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Estado
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Sistema POS
                    </th>
                    <th className="px-6 py-3 text-center text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Acciones
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Ubicacion
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Filas
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Calidad
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Rango de Datos
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Subido por
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Duracion
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Fecha
                    </th>
                  </tr>
                </thead>
                <tbody className="bg-white divide-y divide-gray-200">
                  {data.uploads.map((upload) => {
                    const statusConfig = STATUS_CONFIG[upload.status]
                    const StatusIcon = statusConfig.icon

                    return (
                      <tr
                        key={upload.id}
                        onClick={() => handleRowClick(upload)}
                        className="hover:bg-gray-50 cursor-pointer transition-colors"
                      >
                        <td className="px-6 py-4 whitespace-nowrap">
                          <div className="flex items-center gap-3">
                            <FileSpreadsheet className="w-5 h-5 text-gray-400" />
                            <div>
                              <p className="text-sm font-medium text-gray-900 truncate max-w-[200px]">
                                {upload.filename}
                              </p>
                              <p className="text-xs text-gray-500">
                                {MODE_LABELS[upload.mode]}
                              </p>
                            </div>
                          </div>
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap">
                          <div className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium ${statusConfig.bgColor}`}>
                            <StatusIcon className={`w-3.5 h-3.5 ${statusConfig.color} ${['PROCESSING', 'VALIDATING', 'AGGREGATING'].includes(upload.status) ? 'animate-spin' : ''}`} />
                            <span className={statusConfig.color}>{statusConfig.label}</span>
                          </div>
                        </td>
                        {/* Story 4-10: POS System Badge (AC#3) */}
                        <td className="px-6 py-4 whitespace-nowrap">
                          {upload.detected_pos_system ? (
                            <POSBadge
                              posSystem={upload.detected_pos_system}
                              variant="inline"
                              size="sm"
                            />
                          ) : (
                            <span className="text-gray-400 text-sm">-</span>
                          )}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap">
                          <div className="flex items-center justify-center gap-2">
                            {/* Story 4.7 - AC#5: Download button or "Archivo eliminado" badge */}
                            {upload.can_download ? (
                              <button
                                onClick={(e) => handleDownloadCSV(e, upload)}
                                className="inline-flex items-center gap-1.5 px-2.5 py-1.5 text-sm text-blue-600 hover:text-blue-800 hover:bg-blue-50 rounded-md transition-colors"
                                title="Descargar archivo CSV original"
                              >
                                <Download className="w-4 h-4" />
                                <span className="hidden sm:inline">CSV</span>
                              </button>
                            ) : (
                              <span
                                className="inline-flex items-center gap-1.5 px-2.5 py-1.5 text-xs text-gray-500 bg-gray-100 rounded-md cursor-help"
                                title="Por cumplimiento con Ley 19.628, los archivos CSV se eliminan despues de 15 dias"
                              >
                                <FileX className="w-4 h-4" />
                                <span className="hidden sm:inline">Eliminado</span>
                              </span>
                            )}
                            {/* Delete button */}
                            {upload.status === 'COMPLETED' && (upload.rows_processed ?? 0) > 0 && (
                              <button
                                onClick={(e) => handleDeleteClick(e, upload)}
                                className="inline-flex items-center gap-1.5 px-2.5 py-1.5 text-sm text-red-600 hover:text-red-800 hover:bg-red-50 rounded-md transition-colors"
                                title="Eliminar transacciones de esta carga"
                              >
                                <Trash2 className="w-4 h-4" />
                                <span className="hidden sm:inline">Eliminar</span>
                              </button>
                            )}
                          </div>
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                          {upload.location_name || '-'}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap">
                          <div className="text-sm">
                            <span className="text-green-600">{upload.rows_processed ?? 0}</span>
                            {upload.rows_rejected ? (
                              <span className="text-red-500"> / {upload.rows_rejected} err</span>
                            ) : null}
                            <span className="text-gray-400"> / {upload.rows_total ?? '-'}</span>
                          </div>
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap">
                          {upload.quality_score ? (
                            <span className={`px-2 py-1 rounded-full text-xs font-medium ${QUALITY_COLORS[upload.quality_score]}`}>
                              {QUALITY_LABELS[upload.quality_score]}
                            </span>
                          ) : (
                            <span className="text-gray-400 text-sm">-</span>
                          )}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                          {formatDateRange(upload.data_date_min, upload.data_date_max)}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap">
                          <div className="flex items-center gap-1.5 text-sm text-gray-500">
                            <User className="w-3.5 h-3.5" />
                            <span className="truncate max-w-[100px]">
                              {upload.uploaded_by || '-'}
                            </span>
                          </div>
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                          {formatDuration(upload.processing_time_ms)}
                        </td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                          {formatDate(upload.created_at)}
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>

            {/* Pagination */}
            {totalPages > 1 && (
              <div className="flex items-center justify-between mt-4">
                <p className="text-sm text-gray-500">
                  Mostrando {(page - 1) * pageSize + 1} - {Math.min(page * pageSize, data.total)} de {data.total} cargas
                </p>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => setPage((p) => Math.max(1, p - 1))}
                    disabled={page === 1}
                    className="p-2 rounded-md border border-gray-300 disabled:opacity-50 disabled:cursor-not-allowed hover:bg-gray-50"
                  >
                    <ChevronLeft className="w-4 h-4" />
                  </button>
                  <span className="text-sm text-gray-600">
                    Pagina {page} de {totalPages}
                  </span>
                  <button
                    onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                    disabled={page === totalPages}
                    className="p-2 rounded-md border border-gray-300 disabled:opacity-50 disabled:cursor-not-allowed hover:bg-gray-50"
                  >
                    <ChevronRight className="w-4 h-4" />
                  </button>
                </div>
              </div>
            )}
          </>
        ) : null}
      </main>

      {/* Delete Confirmation Modal */}
      {deleteModalOpen && (
        <div className="fixed inset-0 z-50 overflow-y-auto">
          <div className="flex min-h-screen items-center justify-center p-4">
            {/* Backdrop */}
            <div
              className="fixed inset-0 bg-black/50 transition-opacity"
              onClick={handleCloseDeleteModal}
            />

            {/* Modal */}
            <div className="relative bg-white rounded-lg shadow-xl max-w-md w-full p-6 z-10">
              {/* Header */}
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-3">
                  <div className="p-2 bg-red-100 rounded-full">
                    <AlertTriangle className="w-5 h-5 text-red-600" />
                  </div>
                  <h3 className="text-lg font-semibold text-gray-900">
                    Eliminar Carga
                  </h3>
                </div>
                <button
                  onClick={handleCloseDeleteModal}
                  className="text-gray-400 hover:text-gray-600"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>

              {/* Content */}
              {deleteLoading && !deletePreview ? (
                <div className="flex items-center justify-center py-8">
                  <Loader2 className="w-8 h-8 animate-spin text-blue-500" />
                </div>
              ) : deletePreview ? (
                <div className="space-y-4">
                  {/* File info */}
                  <div className="bg-gray-50 rounded-lg p-4">
                    <p className="text-sm text-gray-500 mb-1">Archivo</p>
                    <p className="font-medium text-gray-900 truncate">
                      {deletePreview.filename}
                    </p>
                    {deletePreview.location_name && (
                      <p className="text-sm text-gray-500 mt-1">
                        Ubicacion: {deletePreview.location_name}
                      </p>
                    )}
                  </div>

                  {/* Impact summary */}
                  <div className="bg-red-50 border border-red-200 rounded-lg p-4">
                    <p className="text-sm font-medium text-red-800 mb-2">
                      Impacto de la eliminacion:
                    </p>
                    <ul className="space-y-1 text-sm text-red-700">
                      <li>
                        <strong>{deletePreview.transaction_count.toLocaleString('es-CL')}</strong> transacciones seran eliminadas
                      </li>
                      <li>
                        Ingresos totales: <strong>${deletePreview.revenue_total.toLocaleString('es-CL', { minimumFractionDigits: 0, maximumFractionDigits: 0 })}</strong>
                      </li>
                      {deletePreview.data_date_range && (
                        <li>
                          Periodo: {deletePreview.data_date_range}
                        </li>
                      )}
                    </ul>
                  </div>

                  {/* Warning */}
                  <p className="text-sm text-gray-600">
                    {deletePreview.warning_message}
                  </p>

                  {/* Confirmation input */}
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      Escribe <span className="font-bold text-red-600">ELIMINAR</span> para confirmar:
                    </label>
                    <input
                      type="text"
                      value={confirmText}
                      onChange={(e) => setConfirmText(e.target.value)}
                      className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-red-500 focus:border-red-500"
                      placeholder="ELIMINAR"
                      autoComplete="off"
                    />
                  </div>

                  {/* Error message */}
                  {deleteError && (
                    <div className="p-3 bg-red-50 border border-red-200 rounded-md text-sm text-red-700">
                      {deleteError}
                    </div>
                  )}

                  {/* Actions */}
                  <div className="flex gap-3 pt-2">
                    <button
                      onClick={handleCloseDeleteModal}
                      className="flex-1 px-4 py-2 text-gray-700 bg-gray-100 hover:bg-gray-200 rounded-md transition-colors"
                    >
                      Cancelar
                    </button>
                    <button
                      onClick={handleConfirmDelete}
                      disabled={confirmText !== 'ELIMINAR' || deleteLoading}
                      className="flex-1 px-4 py-2 bg-red-600 text-white rounded-md hover:bg-red-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors flex items-center justify-center gap-2"
                    >
                      {deleteLoading ? (
                        <>
                          <Loader2 className="w-4 h-4 animate-spin" />
                          Eliminando...
                        </>
                      ) : (
                        <>
                          <Trash2 className="w-4 h-4" />
                          Eliminar
                        </>
                      )}
                    </button>
                  </div>
                </div>
              ) : deleteError ? (
                <div className="py-4">
                  <p className="text-red-600">{deleteError}</p>
                  <button
                    onClick={handleCloseDeleteModal}
                    className="mt-4 w-full px-4 py-2 bg-gray-100 hover:bg-gray-200 rounded-md"
                  >
                    Cerrar
                  </button>
                </div>
              ) : null}
            </div>
          </div>
        </div>
      )}

      {/* Upload Detail Modal (Story 4.8 - AC#3) */}
      {selectedUploadId && (
        <UploadDetailModal
          uploadId={selectedUploadId}
          onClose={() => setSelectedUploadId(null)}
          onRetry={(uploadId) => {
            // Navigate to upload page with retry params
            navigate(`/upload?retry=${uploadId}`)
          }}
        />
      )}
    </div>
  )
}
