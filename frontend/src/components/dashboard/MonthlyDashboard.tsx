/**
 * MonthlyDashboard Component
 * Story 5.4: Monthly Dashboard Frontend UI with Drill-Down (Task 2)
 * Story 5.8: Dashboard Performance Optimization (Task 4-5)
 *
 * Main monthly dashboard view with:
 * - Month header with Spanish name and navigation arrows
 * - Summary metrics (3 cards)
 * - Daily revenue chart
 * - Top products table
 * - Location comparison (if multi-location)
 * - Year-over-year comparison
 *
 * AC#1: Monthly Dashboard Page
 * AC#5: Year-over-Year Comparison
 * AC#6: Breadcrumb Navigation
 * AC#7: URL State Preservation
 * AC#8: Empty Month Handling
 * AC#9: Performance Requirements
 *
 * Story 5.8 Performance Optimizations:
 * - AC#5: Above-the-fold priority rendering (summary first, then chart)
 * - AC#6: Code splitting - DailyRevenueChart lazy loaded
 */

import { useMemo, lazy, Suspense } from 'react'
import { useSearchParams } from 'react-router-dom'
import { useMonthlyDashboard } from '../../hooks/useMonthlyDashboard'
import { DashboardSummaryCard } from './DashboardSummaryCard'
import { TopProductsTable } from './TopProductsTable'
import { ChartSkeleton } from './DashboardSkeleton'
import type { MonthlyDashboardData, LocationMonthlyData } from '../../api/analytics'

// Story 5.8 AC#6: Code splitting - Lazy load chart component (Recharts is heavy)
const DailyRevenueChart = lazy(() => import('./DailyRevenueChart'))

interface MonthlyDashboardProps {
  /** Company ID to load dashboard for */
  companyId: number
  /** Company name for display */
  companyName: string
  /** Year for dashboard data */
  year: number
  /** Month number (1-12) */
  month: number
  /** Optional location ID for filtered view */
  locationId?: number | null
  /** Callback when navigating to different month */
  onMonthChange?: (year: number, month: number) => void
  /** Callback when returning to annual view */
  onReturnToAnnual?: () => void
  /** Callback when clicking a location */
  onLocationClick?: (locationId: number) => void
}

/**
 * Spanish month names
 */
const SPANISH_MONTHS = [
  'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
  'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre',
]

/**
 * Get Spanish month name
 */
function getSpanishMonthName(month: number): string {
  return SPANISH_MONTHS[month - 1] || ''
}

/**
 * MonthlyDashboard displays the monthly view with daily data and analytics
 */
export function MonthlyDashboard(props: MonthlyDashboardProps) {
  const { companyId, year, month, locationId, onMonthChange, onReturnToAnnual, onLocationClick } = props
  // Note: companyName is available in props if needed for display
  const [searchParams, setSearchParams] = useSearchParams()

  // Fetch monthly dashboard data
  const { data, isLoading, error, refetch } = useMonthlyDashboard({
    companyId,
    year,
    month,
    locationId,
  })

  // Calculate navigation bounds
  const currentDate = useMemo(() => new Date(), [])
  const canNavigateNext = useMemo(() => {
    // Can't navigate past current month
    if (year > currentDate.getFullYear()) return false
    if (year === currentDate.getFullYear() && month >= currentDate.getMonth() + 1) return false
    return true
  }, [year, month, currentDate])

  // Can navigate back up to 2 years
  const canNavigatePrev = useMemo(() => {
    const minYear = currentDate.getFullYear() - 2
    if (year < minYear) return false
    if (year === minYear && month <= 1) return false
    return true
  }, [year, month, currentDate])

  // Handle month navigation (AC#6)
  const handlePrevMonth = () => {
    let newYear = year
    let newMonth = month - 1
    if (newMonth < 1) {
      newMonth = 12
      newYear = year - 1
    }
    navigateToMonth(newYear, newMonth)
  }

  const handleNextMonth = () => {
    let newYear = year
    let newMonth = month + 1
    if (newMonth > 12) {
      newMonth = 1
      newYear = year + 1
    }
    navigateToMonth(newYear, newMonth)
  }

  const navigateToMonth = (newYear: number, newMonth: number) => {
    if (onMonthChange) {
      onMonthChange(newYear, newMonth)
    } else {
      // Default: update URL params (AC#7)
      const params = new URLSearchParams(searchParams)
      params.set('year', newYear.toString())
      params.set('month', newMonth.toString())
      params.set('view', 'monthly')
      setSearchParams(params)
    }
  }

  // Loading state with skeleton (AC#1, AC#9)
  if (isLoading) {
    return <MonthlyDashboardSkeleton />
  }

  // Error state with retry option
  if (error) {
    return (
      <div className="bg-red-50 border border-red-200 rounded-lg p-6 text-center">
        <svg className="w-12 h-12 text-red-400 mx-auto mb-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
        </svg>
        <h3 className="text-lg font-semibold text-red-800 mb-2">
          Error al cargar el dashboard mensual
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

  // No data / Empty month state (AC#8)
  if (!data || data.daily_data.every(d => !d.has_data)) {
    return (
      <div className="space-y-6">
        {/* Header with navigation */}
        <MonthHeader
          year={year}
          month={month}
          canNavigatePrev={canNavigatePrev}
          canNavigateNext={canNavigateNext}
          onPrevMonth={handlePrevMonth}
          onNextMonth={handleNextMonth}
        />

        {/* Empty state (AC#8) */}
        <div className="bg-gray-50 border border-gray-200 rounded-lg p-12 text-center">
          <svg className="w-16 h-16 text-gray-400 mx-auto mb-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
          </svg>
          <h3 className="text-xl font-semibold text-gray-900 mb-2">
            Sin datos para este mes
          </h3>
          <p className="text-gray-600 mb-4">
            No hay transacciones registradas en {getSpanishMonthName(month)} {year}.
          </p>
          {onReturnToAnnual && (
            <button
              onClick={onReturnToAnnual}
              className="px-4 py-2 bg-sky-600 text-white rounded-md hover:bg-sky-700 transition-colors"
            >
              Volver al Dashboard Anual
            </button>
          )}
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Header with Month Name and Navigation Arrows (AC#1) */}
      <MonthHeader
        year={year}
        month={month}
        monthName={data.month_name}
        canNavigatePrev={canNavigatePrev}
        canNavigateNext={canNavigateNext}
        onPrevMonth={handlePrevMonth}
        onNextMonth={handleNextMonth}
      />

      {/* Last Updated Indicator */}
      <div className="text-sm text-gray-500 flex items-center">
        <svg className="w-4 h-4 mr-1" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
        </svg>
        Actualizado: {formatLastUpdated(data.last_updated)}
      </div>

      {/* Summary Metrics with YoY Comparison (AC#1, AC#5) */}
      <MonthlySummarySection
        summary={data.summary}
        vsLastYear={data.vs_last_year}
        monthName={data.month_name}
        year={year}
      />

      {/* Daily Revenue Chart (AC#2) - Story 5.8 AC#5/AC#6: Lazy loaded with Suspense */}
      <div className="bg-white rounded-lg shadow p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
          <svg className="w-5 h-5 mr-2 text-sky-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 12l3-3 3 3 4-4M8 21l4-4 4 4M3 4h18M4 4h16v12a1 1 0 01-1 1H5a1 1 0 01-1-1V4z" />
          </svg>
          Ingresos Diarios
        </h3>
        <Suspense fallback={<ChartSkeleton height={288} />}>
          <DailyRevenueChart data={data.daily_data} year={year} month={month} />
        </Suspense>
      </div>

      {/* Top Products Table (AC#3) */}
      <div className="bg-white rounded-lg shadow p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
          <svg className="w-5 h-5 mr-2 text-sky-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-3 7h3m-3 4h3m-6-4h.01M9 16h.01" />
          </svg>
          Productos Más Vendidos
        </h3>
        <TopProductsTable products={data.top_products} />
      </div>

      {/* Location Comparison (AC#4) - Only if multi-location */}
      {data.location_comparison && data.location_comparison.length > 1 && (
        <MonthlyLocationComparison
          locations={data.location_comparison}
          onLocationClick={onLocationClick}
        />
      )}
    </div>
  )
}

/**
 * Month header with navigation arrows (AC#1, AC#6)
 */
interface MonthHeaderProps {
  year: number
  month: number
  monthName?: string
  canNavigatePrev: boolean
  canNavigateNext: boolean
  onPrevMonth: () => void
  onNextMonth: () => void
}

function MonthHeader({
  year,
  month,
  monthName,
  canNavigatePrev,
  canNavigateNext,
  onPrevMonth,
  onNextMonth,
}: MonthHeaderProps) {
  const displayMonthName = monthName || getSpanishMonthName(month)

  return (
    <div className="flex items-center justify-between">
      <h2 className="text-2xl font-bold text-gray-900 flex items-center">
        <svg className="w-7 h-7 mr-2 text-sky-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
        </svg>
        {displayMonthName} {year}
      </h2>

      {/* Navigation Arrows (AC#6) */}
      <div className="flex items-center space-x-2">
        <button
          onClick={onPrevMonth}
          disabled={!canNavigatePrev}
          className={`p-2 rounded-md transition-colors ${
            canNavigatePrev
              ? 'text-gray-600 hover:bg-gray-100 hover:text-gray-900'
              : 'text-gray-300 cursor-not-allowed'
          }`}
          aria-label="Mes anterior"
          type="button"
        >
          <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
          </svg>
        </button>
        <button
          onClick={onNextMonth}
          disabled={!canNavigateNext}
          className={`p-2 rounded-md transition-colors ${
            canNavigateNext
              ? 'text-gray-600 hover:bg-gray-100 hover:text-gray-900'
              : 'text-gray-300 cursor-not-allowed'
          }`}
          aria-label="Mes siguiente"
          type="button"
        >
          <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
          </svg>
        </button>
      </div>
    </div>
  )
}

/**
 * Monthly summary section with YoY comparison (AC#1, AC#5)
 */
interface MonthlySummarySectionProps {
  summary: MonthlyDashboardData['summary']
  vsLastYear: MonthlyDashboardData['vs_last_year']
  monthName: string
  year: number
}

function MonthlySummarySection({ summary, vsLastYear, monthName, year }: MonthlySummarySectionProps) {
  return (
    <div className="space-y-4">
      {/* Summary Metrics */}
      <DashboardSummaryCard metrics={summary} />

      {/* Year-over-Year Comparison (AC#5) */}
      {vsLastYear && (
        <div className="bg-white rounded-lg shadow p-4">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-gray-700">
              vs {monthName} {year - 1}
            </span>
            <div className="flex items-center">
              {/* Change indicator */}
              {vsLastYear.change_direction === 'up' ? (
                <svg className="w-5 h-5 text-green-500 mr-1" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd" d="M5.293 9.707a1 1 0 010-1.414l4-4a1 1 0 011.414 0l4 4a1 1 0 01-1.414 1.414L11 7.414V15a1 1 0 11-2 0V7.414L6.707 9.707a1 1 0 01-1.414 0z" clipRule="evenodd" />
                </svg>
              ) : vsLastYear.change_direction === 'down' ? (
                <svg className="w-5 h-5 text-red-500 mr-1" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd" d="M14.707 10.293a1 1 0 010 1.414l-4 4a1 1 0 01-1.414 0l-4-4a1 1 0 111.414-1.414L9 12.586V5a1 1 0 012 0v7.586l2.293-2.293a1 1 0 011.414 0z" clipRule="evenodd" />
                </svg>
              ) : (
                <svg className="w-5 h-5 text-gray-400 mr-1" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd" d="M3 10a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1z" clipRule="evenodd" />
                </svg>
              )}
              <span
                className={`text-lg font-bold ${
                  vsLastYear.change_direction === 'up'
                    ? 'text-green-600'
                    : vsLastYear.change_direction === 'down'
                    ? 'text-red-600'
                    : 'text-gray-600'
                }`}
              >
                {vsLastYear.change_pct >= 0 ? '+' : ''}
                {vsLastYear.change_pct.toFixed(1).replace('.', ',')}%
              </span>
              <span className="text-sm text-gray-500 ml-2">
                ({vsLastYear.previous_year_formatted})
              </span>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

/**
 * Monthly location comparison panel (AC#4)
 */
interface MonthlyLocationComparisonProps {
  locations: LocationMonthlyData[]
  onLocationClick?: (locationId: number) => void
}

function MonthlyLocationComparison({ locations, onLocationClick }: MonthlyLocationComparisonProps) {
  // Sort by rank
  const sortedLocations = [...locations].sort((a, b) => a.rank - b.rank)

  // Find max revenue for percentage bar scaling
  const maxRevenue = Math.max(...locations.map(l => l.revenue))

  return (
    <div className="bg-white rounded-lg shadow p-6">
      <h3 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
        <svg className="w-5 h-5 mr-2 text-sky-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z" />
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 11a3 3 0 11-6 0 3 3 0 016 0z" />
        </svg>
        Comparación por Local
      </h3>

      <div className="space-y-3">
        {sortedLocations.map((location) => (
          <button
            key={location.location_id}
            onClick={() => onLocationClick?.(location.location_id)}
            className="w-full text-left p-3 bg-gray-50 hover:bg-gray-100 rounded-lg transition-colors"
            type="button"
          >
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center">
                <span className="inline-flex items-center justify-center w-6 h-6 rounded-full bg-sky-100 text-sky-800 text-xs font-bold mr-2">
                  #{location.rank}
                </span>
                <span className="font-medium text-gray-900">{location.name}</span>
              </div>
              <span className="font-bold text-gray-900">{location.revenue_formatted}</span>
            </div>

            {/* Revenue bar */}
            <div className="flex items-center">
              <div className="flex-1 bg-gray-200 rounded-full h-2 mr-3">
                <div
                  className="bg-sky-500 h-2 rounded-full transition-all"
                  style={{ width: `${(location.revenue / maxRevenue) * 100}%` }}
                />
              </div>
              {location.growth_pct !== null && (
                <span
                  className={`text-xs font-medium ${
                    location.growth_pct >= 0 ? 'text-green-600' : 'text-red-600'
                  }`}
                >
                  {location.growth_pct >= 0 ? '+' : ''}
                  {location.growth_pct.toFixed(1)}%
                </span>
              )}
            </div>
          </button>
        ))}
      </div>
    </div>
  )
}

/**
 * Skeleton loading state for monthly dashboard (AC#1, AC#9)
 */
function MonthlyDashboardSkeleton() {
  return (
    <div className="space-y-6 animate-pulse">
      {/* Header skeleton */}
      <div className="flex items-center justify-between">
        <div className="h-8 bg-gray-200 rounded w-48" />
        <div className="flex items-center space-x-2">
          <div className="w-10 h-10 bg-gray-200 rounded" />
          <div className="w-10 h-10 bg-gray-200 rounded" />
        </div>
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

      {/* Chart skeleton */}
      <div className="bg-white rounded-lg shadow p-6">
        <div className="h-6 bg-gray-200 rounded w-40 mb-4" />
        <div className="h-64 bg-gray-100 rounded" />
      </div>

      {/* Products table skeleton */}
      <div className="bg-white rounded-lg shadow p-6">
        <div className="h-6 bg-gray-200 rounded w-48 mb-4" />
        <div className="space-y-3">
          {[1, 2, 3, 4, 5].map((i) => (
            <div key={i} className="flex items-center justify-between py-2">
              <div className="flex items-center space-x-3">
                <div className="w-6 h-6 bg-gray-200 rounded" />
                <div className="h-4 bg-gray-200 rounded w-32" />
              </div>
              <div className="h-4 bg-gray-200 rounded w-20" />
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

export default MonthlyDashboard
