/**
 * AnnualDashboard Component
 * Story 5.2: Annual Dashboard Frontend UI (Task 2)
 *
 * Main annual dashboard view with 12 monthly cards in responsive grid.
 * Displays summary metrics, year selector, and location breakdown.
 *
 * AC#1: Annual Dashboard Page
 * AC#2: Monthly Card Display
 * AC#3: Summary Metrics
 * AC#5: Location Breakdown Panel
 * AC#6: Performance Requirements
 * AC#7: Year Selection
 */

import { useState, useMemo } from 'react'
import { useSearchParams } from 'react-router-dom'
import { MonthlyCard } from './MonthlyCard'
import { DashboardSummaryCard } from './DashboardSummaryCard'
import { useAnnualDashboard } from '../../hooks/useAnnualDashboard'
import type { LocationSummary } from '../../api/analytics'

interface AnnualDashboardProps {
  /** Company ID to load dashboard for */
  companyId: number
  /** Company name for display */
  companyName: string
  /** Initial year (defaults to current year) */
  initialYear?: number
  /** Optional location ID for filtered view */
  locationId?: number | null
  /** Callback when navigating to monthly view */
  onMonthClick?: (year: number, month: number) => void
  /** Callback when clicking a location */
  onLocationClick?: (locationId: number) => void
}

/**
 * Get current month (1-12) for highlighting
 */
function getCurrentMonth(): number {
  return new Date().getMonth() + 1
}

/**
 * Get current year
 */
function getCurrentYear(): number {
  return new Date().getFullYear()
}

/**
 * AnnualDashboard displays the full annual view with 12 monthly cards
 */
export function AnnualDashboard(props: AnnualDashboardProps) {
  const { companyId, initialYear, locationId, onMonthClick, onLocationClick } = props
  // Note: companyName is available in props if needed for display
  const [searchParams, setSearchParams] = useSearchParams()

  // Year state - from URL or props or current year
  const yearParam = searchParams.get('year')
  const [selectedYear, setSelectedYear] = useState<number>(
    yearParam ? parseInt(yearParam, 10) : (initialYear ?? getCurrentYear())
  )

  // Available years for selector (AC#7)
  const availableYears = useMemo(() => {
    const currentYear = getCurrentYear()
    return [currentYear, currentYear - 1, currentYear - 2]
  }, [])

  // Fetch annual dashboard data
  const { data, isLoading, error, refetch } = useAnnualDashboard({
    companyId,
    year: selectedYear,
    locationId,
  })

  // Current month for highlighting
  const currentMonth = getCurrentMonth()
  const isCurrentYear = selectedYear === getCurrentYear()

  // Handle year change (AC#7)
  const handleYearChange = (year: number) => {
    setSelectedYear(year)
    const params = new URLSearchParams(searchParams)
    params.set('year', year.toString())
    setSearchParams(params)
  }

  // Handle month click for navigation (AC#4)
  const handleMonthClick = (month: number) => {
    if (onMonthClick) {
      onMonthClick(selectedYear, month)
    } else {
      // Default behavior: update URL params
      const params = new URLSearchParams(searchParams)
      params.set('year', selectedYear.toString())
      params.set('month', month.toString())
      params.set('view', 'monthly')
      setSearchParams(params)
    }
  }

  // Loading state with skeleton (AC#1, AC#6)
  if (isLoading) {
    return <AnnualDashboardSkeleton />
  }

  // Error state with retry option (Task 2.5)
  if (error) {
    return (
      <div className="bg-red-50 border border-red-200 rounded-lg p-6 text-center">
        <svg className="w-12 h-12 text-red-400 mx-auto mb-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
        </svg>
        <h3 className="text-lg font-semibold text-red-800 mb-2">
          Error al cargar el dashboard
        </h3>
        <p className="text-red-600 mb-4">
          {error.message || 'No se pudieron cargar los datos'}
        </p>
        <button
          onClick={() => refetch()}
          className="px-4 py-2 bg-red-600 text-white rounded-md hover:bg-red-700 transition-colors"
        >
          Reintentar
        </button>
      </div>
    )
  }

  // No data state
  if (!data) {
    return (
      <div className="bg-gray-50 border border-gray-200 rounded-lg p-12 text-center">
        <svg className="w-16 h-16 text-gray-400 mx-auto mb-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
        </svg>
        <h3 className="text-xl font-semibold text-gray-900 mb-2">
          Sin datos para {selectedYear}
        </h3>
        <p className="text-gray-600">
          No hay datos disponibles para el año seleccionado.
        </p>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Header with Year Selector (AC#1, AC#7) */}
      <div className="flex items-center justify-between">
        <h2 className="text-xl font-bold text-gray-900 flex items-center">
          <svg className="w-6 h-6 mr-2 text-sky-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
          </svg>
          Dashboard Anual
        </h2>

        {/* Year Selector (AC#7) */}
        <div className="flex items-center space-x-2">
          <label htmlFor="year-select" className="text-sm font-medium text-gray-700">
            Año:
          </label>
          <select
            id="year-select"
            value={selectedYear}
            onChange={(e) => handleYearChange(parseInt(e.target.value, 10))}
            className="block w-28 px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-sky-500 focus:border-sky-500 text-sm"
          >
            {availableYears.map((year) => (
              <option key={year} value={year}>
                {year}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Last Updated Indicator */}
      <div className="text-sm text-gray-500 flex items-center">
        <svg className="w-4 h-4 mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
        </svg>
        Actualizado: {formatLastUpdated(data.last_updated)}
      </div>

      {/* Summary Metrics (AC#3) */}
      <DashboardSummaryCard metrics={data.summary} />

      {/* Monthly Cards Grid (AC#1, AC#2) */}
      <div className="bg-white rounded-lg shadow p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-4">
          Rendimiento Mensual
        </h3>

        {/* Responsive Grid: 4x3 (desktop) / 3x4 (tablet) / 2x6 (small tablet) / 1x12 (mobile) */}
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
          {data.months.map((monthData) => (
            <MonthlyCard
              key={monthData.month}
              monthData={monthData}
              isCurrentMonth={isCurrentYear && monthData.month === currentMonth}
              onClick={handleMonthClick}
              companyId={companyId}
              year={selectedYear}
              locationId={locationId}
            />
          ))}
        </div>
      </div>

      {/* Location Breakdown (AC#5) */}
      {data.locations && data.locations.length > 1 && (
        <LocationBreakdownSection
          locations={data.locations}
          onLocationClick={onLocationClick}
        />
      )}
    </div>
  )
}

/**
 * Location breakdown section for multi-location companies (AC#5)
 */
function LocationBreakdownSection({
  locations,
  onLocationClick,
}: {
  locations: LocationSummary[]
  onLocationClick?: (locationId: number) => void
}) {
  // Sort by primary first, then by revenue
  const sortedLocations = [...locations].sort((a, b) => {
    if (a.is_primary && !b.is_primary) return -1
    if (!a.is_primary && b.is_primary) return 1
    return b.revenue - a.revenue
  })

  return (
    <div className="bg-gray-50 rounded-lg p-6">
      <h3 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
        <svg className="w-5 h-5 mr-2 text-sky-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z" />
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 11a3 3 0 11-6 0 3 3 0 016 0z" />
        </svg>
        Mis Locales ({locations.length})
      </h3>
      <p className="text-sm text-gray-600 mb-4">
        Haz clic en un local para ver sus métricas detalladas
      </p>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {sortedLocations.map((location, index) => (
          <LocationSummaryCard
            key={location.id}
            location={location}
            rank={index + 1}
            onClick={onLocationClick}
          />
        ))}
      </div>
    </div>
  )
}

/**
 * Location summary card for annual dashboard
 */
function LocationSummaryCard({
  location,
  rank,
  onClick,
}: {
  location: LocationSummary
  rank: number
  onClick?: (locationId: number) => void
}) {
  const handleClick = () => {
    if (onClick) {
      onClick(location.id)
    }
  }

  // Format currency
  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('es-CL', {
      style: 'currency',
      currency: 'CLP',
      minimumFractionDigits: 0,
    }).format(value)
  }

  return (
    <button
      onClick={handleClick}
      className="bg-white rounded-lg shadow p-4 hover:shadow-md transition-shadow text-left w-full group"
      type="button"
    >
      {/* Header with rank and name */}
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center">
          <span className="inline-flex items-center justify-center w-6 h-6 rounded-full bg-sky-100 text-sky-800 text-xs font-bold mr-2">
            #{rank}
          </span>
          <h4 className="font-semibold text-gray-900 group-hover:text-sky-600 transition-colors">
            {location.name}
          </h4>
        </div>
        {location.is_primary && (
          <span className="text-xs px-2 py-0.5 bg-sky-100 text-sky-800 rounded-full">
            Principal
          </span>
        )}
      </div>

      {/* Revenue */}
      <p className="text-lg font-bold text-gray-900 mb-1">
        {formatCurrency(location.revenue)}
      </p>

      {/* Percentage of total */}
      <div className="flex items-center">
        <div className="flex-1 bg-gray-200 rounded-full h-2 mr-2">
          <div
            className="bg-sky-500 h-2 rounded-full"
            style={{ width: `${Math.min(location.revenue_pct, 100)}%` }}
          />
        </div>
        <span className="text-sm text-gray-600">
          {location.revenue_pct.toFixed(1)}%
        </span>
      </div>
    </button>
  )
}

/**
 * Skeleton loading state (AC#1, AC#6)
 */
function AnnualDashboardSkeleton() {
  return (
    <div className="space-y-6 animate-pulse">
      {/* Header skeleton */}
      <div className="flex items-center justify-between">
        <div className="h-8 bg-gray-200 rounded w-48" />
        <div className="h-10 bg-gray-200 rounded w-28" />
      </div>

      {/* Summary skeleton */}
      <div className="bg-white rounded-lg shadow p-6">
        <div className="h-6 bg-gray-200 rounded w-32 mb-4" />
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {[1, 2, 3].map((i) => (
            <div key={i} className="bg-gray-100 rounded-lg p-4">
              <div className="h-4 bg-gray-200 rounded w-24 mb-2" />
              <div className="h-8 bg-gray-200 rounded w-32 mb-2" />
              <div className="h-4 bg-gray-200 rounded w-20" />
            </div>
          ))}
        </div>
      </div>

      {/* Monthly cards skeleton */}
      <div className="bg-white rounded-lg shadow p-6">
        <div className="h-6 bg-gray-200 rounded w-40 mb-4" />
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
          {Array.from({ length: 12 }).map((_, i) => (
            <div key={i} className="bg-gray-100 rounded-lg p-4">
              <div className="h-4 bg-gray-200 rounded w-16 mb-3" />
              <div className="h-6 bg-gray-200 rounded w-24 mb-2" />
              <div className="h-4 bg-gray-200 rounded w-12" />
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

/**
 * Format last updated timestamp
 */
function formatLastUpdated(isoString: string): string {
  try {
    const date = new Date(isoString)
    const now = new Date()
    const diffMs = now.getTime() - date.getTime()
    const diffMins = Math.floor(diffMs / 60000)
    const diffHours = Math.floor(diffMins / 60)
    const diffDays = Math.floor(diffHours / 24)

    if (diffMins < 1) return 'hace un momento'
    if (diffMins < 60) return `hace ${diffMins} minuto${diffMins > 1 ? 's' : ''}`
    if (diffHours < 24) return `hace ${diffHours} hora${diffHours > 1 ? 's' : ''}`
    if (diffDays < 7) return `hace ${diffDays} día${diffDays > 1 ? 's' : ''}`

    return date.toLocaleDateString('es-CL', {
      day: 'numeric',
      month: 'short',
      year: 'numeric',
    })
  } catch {
    return 'Desconocido'
  }
}

export default AnnualDashboard
