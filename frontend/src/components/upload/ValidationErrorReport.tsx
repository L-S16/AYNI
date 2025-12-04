/**
 * ValidationErrorReport Component
 * Story 4.4 - AC#9, AC#12: Error and warning display with download capability
 *
 * Displays validation errors in a paginated table with:
 * - Error type icons and color coding
 * - Spanish error messages
 * - Suggested fixes
 * - Download rejected rows functionality
 */

import { useState, useMemo } from 'react'
import {
  AlertCircle,
  AlertTriangle,
  Calendar,
  Hash,
  FileX,
  Copy,
  ArrowUpDown,
  Download,
  ChevronLeft,
  ChevronRight,
  ChevronsLeft,
  ChevronsRight,
} from 'lucide-react'
import type { ValidationError, ValidationResult } from '../../types/column-mapping'

interface ValidationErrorReportProps {
  result: ValidationResult
  onDownloadRejected?: () => void
  isDownloading?: boolean
}

// Error type to icon mapping
const ERROR_TYPE_CONFIG: Record<string, { icon: typeof AlertCircle; label: string; color: string }> = {
  invalid_date: {
    icon: Calendar,
    label: 'Fecha inválida',
    color: 'text-red-600',
  },
  invalid_number: {
    icon: Hash,
    label: 'Número inválido',
    color: 'text-red-600',
  },
  missing_required: {
    icon: FileX,
    label: 'Campo requerido',
    color: 'text-red-600',
  },
  duplicate: {
    icon: Copy,
    label: 'Duplicado',
    color: 'text-orange-600',
  },
  range_error: {
    icon: ArrowUpDown,
    label: 'Valor fuera de rango',
    color: 'text-red-600',
  },
  format_error: {
    icon: AlertCircle,
    label: 'Error de formato',
    color: 'text-red-600',
  },
}

// Items per page options
const PAGE_SIZE_OPTIONS = [10, 25, 50, 100]

export function ValidationErrorReport({
  result,
  onDownloadRejected,
  isDownloading = false,
}: ValidationErrorReportProps) {
  const [activeTab, setActiveTab] = useState<'errors' | 'warnings'>(
    result.error_count > 0 ? 'errors' : 'warnings'
  )
  const [pageSize, setPageSize] = useState(25)
  const [currentPage, setCurrentPage] = useState(1)
  const [sortColumn, setSortColumn] = useState<keyof ValidationError>('row_number')
  const [sortDirection, setSortDirection] = useState<'asc' | 'desc'>('asc')

  // Get current items (errors or warnings)
  const items = activeTab === 'errors' ? result.errors : result.warnings

  // Sort items
  const sortedItems = useMemo(() => {
    return [...items].sort((a, b) => {
      const aVal = a[sortColumn]
      const bVal = b[sortColumn]

      if (typeof aVal === 'number' && typeof bVal === 'number') {
        return sortDirection === 'asc' ? aVal - bVal : bVal - aVal
      }

      const aStr = String(aVal || '')
      const bStr = String(bVal || '')
      return sortDirection === 'asc'
        ? aStr.localeCompare(bStr, 'es')
        : bStr.localeCompare(aStr, 'es')
    })
  }, [items, sortColumn, sortDirection])

  // Paginate
  const totalPages = Math.ceil(sortedItems.length / pageSize)
  const startIndex = (currentPage - 1) * pageSize
  const paginatedItems = sortedItems.slice(startIndex, startIndex + pageSize)

  // Handle sort
  const handleSort = (column: keyof ValidationError) => {
    if (column === sortColumn) {
      setSortDirection(sortDirection === 'asc' ? 'desc' : 'asc')
    } else {
      setSortColumn(column)
      setSortDirection('asc')
    }
    setCurrentPage(1)
  }

  // Get error type config
  const getErrorConfig = (errorType: string) => {
    return ERROR_TYPE_CONFIG[errorType] || {
      icon: AlertCircle,
      label: errorType,
      color: 'text-gray-600',
    }
  }

  // No errors or warnings
  if (result.error_count === 0 && result.warning_count === 0) {
    return null
  }

  return (
    <div className="rounded-lg border border-gray-200 bg-white" data-testid="validation-error-report">
      {/* Header with tabs and download button */}
      <div className="border-b border-gray-200 px-4 py-3 flex items-center justify-between">
        <div className="flex gap-4">
          {/* Errors tab */}
          <button
            onClick={() => {
              setActiveTab('errors')
              setCurrentPage(1)
            }}
            className={`flex items-center gap-2 px-3 py-1.5 rounded-md text-sm font-medium transition-colors ${
              activeTab === 'errors'
                ? 'bg-red-100 text-red-800'
                : 'text-gray-600 hover:bg-gray-100'
            }`}
            disabled={result.error_count === 0}
          >
            <AlertCircle className="h-4 w-4" />
            Errores ({result.error_count.toLocaleString('es-CL')})
          </button>

          {/* Warnings tab */}
          <button
            onClick={() => {
              setActiveTab('warnings')
              setCurrentPage(1)
            }}
            className={`flex items-center gap-2 px-3 py-1.5 rounded-md text-sm font-medium transition-colors ${
              activeTab === 'warnings'
                ? 'bg-yellow-100 text-yellow-800'
                : 'text-gray-600 hover:bg-gray-100'
            }`}
            disabled={result.warning_count === 0}
          >
            <AlertTriangle className="h-4 w-4" />
            Advertencias ({result.warning_count.toLocaleString('es-CL')})
          </button>
        </div>

        {/* Download button */}
        {onDownloadRejected && result.error_count > 0 && (
          <button
            onClick={onDownloadRejected}
            disabled={isDownloading}
            className="flex items-center gap-2 px-3 py-1.5 rounded-md text-sm font-medium bg-gray-100 text-gray-700 hover:bg-gray-200 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            {isDownloading ? (
              <span className="h-4 w-4 border-2 border-gray-400 border-t-transparent rounded-full animate-spin" />
            ) : (
              <Download className="h-4 w-4" />
            )}
            Descargar filas rechazadas
          </button>
        )}
      </div>

      {/* Table */}
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 border-b border-gray-200">
            <tr>
              <th
                className="px-4 py-3 text-left font-medium text-gray-600 cursor-pointer hover:bg-gray-100"
                onClick={() => handleSort('row_number')}
              >
                <span className="flex items-center gap-1">
                  Fila
                  {sortColumn === 'row_number' && (
                    <span className="text-xs">{sortDirection === 'asc' ? '↑' : '↓'}</span>
                  )}
                </span>
              </th>
              <th
                className="px-4 py-3 text-left font-medium text-gray-600 cursor-pointer hover:bg-gray-100"
                onClick={() => handleSort('column')}
              >
                <span className="flex items-center gap-1">
                  Columna
                  {sortColumn === 'column' && (
                    <span className="text-xs">{sortDirection === 'asc' ? '↑' : '↓'}</span>
                  )}
                </span>
              </th>
              <th
                className="px-4 py-3 text-left font-medium text-gray-600 cursor-pointer hover:bg-gray-100"
                onClick={() => handleSort('error_type')}
              >
                <span className="flex items-center gap-1">
                  Tipo
                  {sortColumn === 'error_type' && (
                    <span className="text-xs">{sortDirection === 'asc' ? '↑' : '↓'}</span>
                  )}
                </span>
              </th>
              <th className="px-4 py-3 text-left font-medium text-gray-600">Valor</th>
              <th className="px-4 py-3 text-left font-medium text-gray-600">Mensaje</th>
              <th className="px-4 py-3 text-left font-medium text-gray-600">Sugerencia</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {paginatedItems.map((item, index) => {
              const config = getErrorConfig(item.error_type)
              const Icon = config.icon

              return (
                <tr
                  key={`${item.row_number}-${item.column}-${index}`}
                  className="hover:bg-gray-50"
                >
                  <td className="px-4 py-3 font-mono text-gray-900">
                    {item.row_number.toLocaleString('es-CL')}
                  </td>
                  <td className="px-4 py-3 font-medium text-gray-900">{item.column}</td>
                  <td className="px-4 py-3">
                    <span className={`flex items-center gap-1.5 ${config.color}`}>
                      <Icon className="h-4 w-4" />
                      <span className="text-xs">{config.label}</span>
                    </span>
                  </td>
                  <td className="px-4 py-3 font-mono text-gray-600 max-w-xs truncate" title={item.value}>
                    {item.value || <span className="text-gray-400 italic">(vacío)</span>}
                  </td>
                  <td className="px-4 py-3 text-gray-700">{item.message}</td>
                  <td className="px-4 py-3 text-gray-500 text-xs">
                    {item.suggested_fix || '-'}
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="border-t border-gray-200 px-4 py-3 flex items-center justify-between bg-gray-50">
          {/* Items per page */}
          <div className="flex items-center gap-2 text-sm text-gray-600">
            <span>Mostrar</span>
            <select
              value={pageSize}
              onChange={(e) => {
                setPageSize(Number(e.target.value))
                setCurrentPage(1)
              }}
              className="border border-gray-300 rounded px-2 py-1 text-sm"
            >
              {PAGE_SIZE_OPTIONS.map((size) => (
                <option key={size} value={size}>
                  {size}
                </option>
              ))}
            </select>
            <span>por página</span>
          </div>

          {/* Page info */}
          <div className="text-sm text-gray-600">
            Mostrando {startIndex + 1}-{Math.min(startIndex + pageSize, sortedItems.length)} de{' '}
            {sortedItems.length.toLocaleString('es-CL')}
          </div>

          {/* Page navigation */}
          <div className="flex items-center gap-1">
            <button
              onClick={() => setCurrentPage(1)}
              disabled={currentPage === 1}
              className="p-1.5 rounded hover:bg-gray-200 disabled:opacity-50 disabled:cursor-not-allowed"
              title="Primera página"
            >
              <ChevronsLeft className="h-4 w-4" />
            </button>
            <button
              onClick={() => setCurrentPage(currentPage - 1)}
              disabled={currentPage === 1}
              className="p-1.5 rounded hover:bg-gray-200 disabled:opacity-50 disabled:cursor-not-allowed"
              title="Página anterior"
            >
              <ChevronLeft className="h-4 w-4" />
            </button>
            <span className="px-3 py-1 text-sm">
              {currentPage} / {totalPages}
            </span>
            <button
              onClick={() => setCurrentPage(currentPage + 1)}
              disabled={currentPage === totalPages}
              className="p-1.5 rounded hover:bg-gray-200 disabled:opacity-50 disabled:cursor-not-allowed"
              title="Página siguiente"
            >
              <ChevronRight className="h-4 w-4" />
            </button>
            <button
              onClick={() => setCurrentPage(totalPages)}
              disabled={currentPage === totalPages}
              className="p-1.5 rounded hover:bg-gray-200 disabled:opacity-50 disabled:cursor-not-allowed"
              title="Última página"
            >
              <ChevronsRight className="h-4 w-4" />
            </button>
          </div>
        </div>
      )}
    </div>
  )
}

/**
 * ValidationErrorSummary - Compact error summary cards
 * Shows error types with counts for quick overview
 */
interface ValidationErrorSummaryProps {
  result: ValidationResult
}

export function ValidationErrorSummary({ result }: ValidationErrorSummaryProps) {
  // Group errors by type
  const errorsByType = useMemo(() => {
    const groups: Record<string, number> = {}
    for (const error of result.errors) {
      groups[error.error_type] = (groups[error.error_type] || 0) + 1
    }
    return groups
  }, [result.errors])

  if (result.error_count === 0) {
    return null
  }

  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-3" data-testid="validation-error-summary">
      {Object.entries(errorsByType).map(([type, count]) => {
        const config = ERROR_TYPE_CONFIG[type] || {
          icon: AlertCircle,
          label: type,
          color: 'text-gray-600',
        }
        const Icon = config.icon

        return (
          <div
            key={type}
            className="flex items-center gap-3 p-3 rounded-lg bg-gray-50 border border-gray-200"
          >
            <Icon className={`h-5 w-5 ${config.color}`} />
            <div>
              <p className="text-sm font-medium text-gray-900">
                {count.toLocaleString('es-CL')}
              </p>
              <p className="text-xs text-gray-500">{config.label}</p>
            </div>
          </div>
        )
      })}
    </div>
  )
}
