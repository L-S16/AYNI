/**
 * Upload History Filters Component
 * Story 4.8 - AC#2: History Filtering
 * Story 4-10 - AC#7: POS System Filtering
 *
 * Provides filter controls for the Upload History page:
 * - Date range picker (from/to)
 * - Location dropdown
 * - Status dropdown
 * - POS System dropdown (Story 4-10)
 * - Clear filters button
 */

import { useState, useEffect, useRef } from 'react'
import { Filter, X, Calendar, MapPin, Activity, BadgeCheck } from 'lucide-react'
import type { UploadListFilters } from '../../api/data'

interface Location {
  id: number
  name: string
}

interface UploadHistoryFiltersProps {
  filters: UploadListFilters
  onFiltersChange: (filters: UploadListFilters) => void
  locations: Location[]
  isLoading?: boolean
}

// Status options with Spanish labels
const STATUS_OPTIONS = [
  { value: '', label: 'Todos los estados' },
  { value: 'PENDING', label: 'Pendiente' },
  { value: 'VALIDATING', label: 'Validando' },
  { value: 'PROCESSING', label: 'Procesando' },
  { value: 'AGGREGATING', label: 'Agregando' },
  { value: 'COMPLETED', label: 'Completado' },
  { value: 'FAILED', label: 'Fallido' },
]

// Story 4-10: POS System options (AC#7) - Retail sales focused
const POS_SYSTEM_OPTIONS = [
  { value: '', label: 'Todos los sistemas' },
  { value: 'defontana', label: 'Defontana' },
  { value: 'softland', label: 'Softland' },
  { value: 'nubox', label: 'Nubox' },
  { value: 'siigo', label: 'Siigo' },
  { value: 'generic_chilean', label: 'Formato Chileno' },
]

export default function UploadHistoryFilters({
  filters,
  onFiltersChange,
  locations,
  isLoading = false,
}: UploadHistoryFiltersProps) {
  const [isExpanded, setIsExpanded] = useState(false)

  // Check if any filters are active
  const hasActiveFilters = !!(
    filters.location_id ||
    filters.status ||
    filters.date_from ||
    filters.date_to ||
    filters.pos_system  // Story 4-10: AC#7
  )

  // Track previous filter state to auto-expand only on change
  const prevHasActiveFiltersRef = useRef(hasActiveFilters)

  // Auto-expand if filters become active
  useEffect(() => {
    if (hasActiveFilters && !prevHasActiveFiltersRef.current) {
      // Use setTimeout to avoid synchronous setState in effect
      const timer = setTimeout(() => setIsExpanded(true), 0)
      return () => clearTimeout(timer)
    }
    prevHasActiveFiltersRef.current = hasActiveFilters
  }, [hasActiveFilters])

  const handleClearFilters = () => {
    onFiltersChange({})
  }

  const handleLocationChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const value = e.target.value
    onFiltersChange({
      ...filters,
      location_id: value ? parseInt(value, 10) : undefined,
    })
  }

  const handleStatusChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const value = e.target.value
    onFiltersChange({
      ...filters,
      status: value || undefined,
    })
  }

  const handleDateFromChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const value = e.target.value
    onFiltersChange({
      ...filters,
      date_from: value || undefined,
    })
  }

  const handleDateToChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const value = e.target.value
    onFiltersChange({
      ...filters,
      date_to: value || undefined,
    })
  }

  // Story 4-10: POS System filter handler (AC#7)
  const handlePosSystemChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const value = e.target.value
    onFiltersChange({
      ...filters,
      pos_system: value || undefined,
    })
  }

  return (
    <div className="bg-white rounded-lg border border-gray-200 mb-4">
      {/* Header */}
      <button
        onClick={() => setIsExpanded(!isExpanded)}
        className="w-full flex items-center justify-between px-4 py-3 hover:bg-gray-50 transition-colors"
      >
        <div className="flex items-center gap-2">
          <Filter className="w-4 h-4 text-gray-500" />
          <span className="text-sm font-medium text-gray-700">Filtros</span>
          {hasActiveFilters && (
            <span className="px-2 py-0.5 bg-blue-100 text-blue-700 text-xs rounded-full">
              Activos
            </span>
          )}
        </div>
        <span className="text-xs text-gray-400">
          {isExpanded ? 'Ocultar' : 'Mostrar'}
        </span>
      </button>

      {/* Filter Controls */}
      {isExpanded && (
        <div className="px-4 pb-4 pt-2 border-t border-gray-100">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
            {/* Location Filter */}
            <div>
              <label className="flex items-center gap-1.5 text-xs font-medium text-gray-600 mb-1.5">
                <MapPin className="w-3.5 h-3.5" />
                Ubicacion
              </label>
              <select
                value={filters.location_id || ''}
                onChange={handleLocationChange}
                disabled={isLoading}
                className="w-full px-3 py-2 text-sm border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 disabled:opacity-50"
              >
                <option value="">Todas las ubicaciones</option>
                {locations.map((location) => (
                  <option key={location.id} value={location.id}>
                    {location.name}
                  </option>
                ))}
              </select>
            </div>

            {/* Status Filter */}
            <div>
              <label className="flex items-center gap-1.5 text-xs font-medium text-gray-600 mb-1.5">
                <Activity className="w-3.5 h-3.5" />
                Estado
              </label>
              <select
                value={filters.status || ''}
                onChange={handleStatusChange}
                disabled={isLoading}
                className="w-full px-3 py-2 text-sm border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 disabled:opacity-50"
              >
                {STATUS_OPTIONS.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </div>

            {/* Story 4-10: POS System Filter (AC#7) */}
            <div>
              <label className="flex items-center gap-1.5 text-xs font-medium text-gray-600 mb-1.5">
                <BadgeCheck className="w-3.5 h-3.5" />
                Sistema POS
              </label>
              <select
                value={filters.pos_system || ''}
                onChange={handlePosSystemChange}
                disabled={isLoading}
                className="w-full px-3 py-2 text-sm border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 disabled:opacity-50"
              >
                {POS_SYSTEM_OPTIONS.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </div>

            {/* Date From Filter */}
            <div>
              <label className="flex items-center gap-1.5 text-xs font-medium text-gray-600 mb-1.5">
                <Calendar className="w-3.5 h-3.5" />
                Desde
              </label>
              <input
                type="date"
                value={filters.date_from || ''}
                onChange={handleDateFromChange}
                disabled={isLoading}
                className="w-full px-3 py-2 text-sm border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 disabled:opacity-50"
              />
            </div>

            {/* Date To Filter */}
            <div>
              <label className="flex items-center gap-1.5 text-xs font-medium text-gray-600 mb-1.5">
                <Calendar className="w-3.5 h-3.5" />
                Hasta
              </label>
              <input
                type="date"
                value={filters.date_to || ''}
                onChange={handleDateToChange}
                disabled={isLoading}
                className="w-full px-3 py-2 text-sm border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 disabled:opacity-50"
              />
            </div>
          </div>

          {/* Clear Filters Button */}
          {hasActiveFilters && (
            <div className="mt-3 flex justify-end">
              <button
                onClick={handleClearFilters}
                disabled={isLoading}
                className="flex items-center gap-1.5 px-3 py-1.5 text-sm text-gray-600 hover:text-gray-900 hover:bg-gray-100 rounded-md transition-colors disabled:opacity-50"
              >
                <X className="w-4 h-4" />
                Limpiar filtros
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
