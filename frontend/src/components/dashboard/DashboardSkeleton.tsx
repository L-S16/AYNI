/**
 * DashboardSkeleton Component
 * Story 5.7: Dashboard Empty States & Error Handling (Task 7)
 *
 * Skeleton loading states for dashboard components.
 * Matches final component dimensions to prevent layout shift.
 *
 * AC#5: Loading Skeleton States
 * AC#10: Accessibility
 */

export interface DashboardSkeletonProps {
  /** Type of skeleton to display */
  type?: 'annual' | 'monthly' | 'summary' | 'chart'
  /** Custom class name for container */
  className?: string
}

/**
 * Main DashboardSkeleton displays full-page loading state
 */
export function DashboardSkeleton({
  type = 'annual',
  className = '',
}: DashboardSkeletonProps) {
  return (
    <div
      className={`space-y-6 animate-pulse ${className}`}
      role="status"
      aria-label="Cargando dashboard..."
      aria-busy="true"
    >
      {/* Screen reader announcement */}
      <span className="sr-only">Cargando datos del dashboard, por favor espera...</span>

      {/* Header skeleton */}
      <div className="flex items-center justify-between">
        <div className="h-8 bg-gray-200 rounded w-48" />
        <div className="h-10 bg-gray-200 rounded w-28" />
      </div>

      {/* Last updated skeleton */}
      <div className="h-4 bg-gray-200 rounded w-40" />

      {/* Summary skeleton */}
      <SummaryCardSkeleton />

      {/* Content skeleton based on type */}
      {type === 'annual' && <MonthlyGridSkeleton />}
      {type === 'monthly' && <DailyChartSkeleton />}

      {/* Location breakdown skeleton */}
      <LocationBreakdownSkeleton />
    </div>
  )
}

/**
 * Summary cards skeleton (AC#5)
 * Matches DashboardSummaryCard dimensions
 */
export function SummaryCardSkeleton({ className = '' }: { className?: string }) {
  return (
    <div className={`bg-white rounded-lg shadow p-6 ${className}`}>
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
  )
}

/**
 * Monthly cards grid skeleton (AC#5)
 * Matches 4x3 grid of MonthlyCard components
 */
export function MonthlyGridSkeleton({ className = '' }: { className?: string }) {
  return (
    <div className={`bg-white rounded-lg shadow p-6 ${className}`}>
      <div className="h-6 bg-gray-200 rounded w-40 mb-4" />
      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
        {Array.from({ length: 12 }).map((_, i) => (
          <MonthlyCardSkeleton key={i} />
        ))}
      </div>
    </div>
  )
}

/**
 * Single monthly card skeleton (AC#5)
 * Matches MonthlyCard dimensions
 */
export function MonthlyCardSkeleton({ className = '' }: { className?: string }) {
  return (
    <div className={`bg-gray-100 rounded-lg p-4 ${className}`}>
      {/* Month name + badge */}
      <div className="flex items-center justify-between mb-3">
        <div className="h-4 bg-gray-200 rounded w-16" />
        <div className="h-6 w-6 bg-gray-200 rounded-full" />
      </div>
      {/* Revenue */}
      <div className="h-6 bg-gray-200 rounded w-24 mb-2" />
      {/* Growth */}
      <div className="h-4 bg-gray-200 rounded w-12" />
    </div>
  )
}

/**
 * Daily chart skeleton for monthly dashboard (AC#5)
 */
export function DailyChartSkeleton({ className = '' }: { className?: string }) {
  // Pre-computed heights to avoid Math.random() during render
  const barHeights = [45, 72, 58, 30, 85, 65, 40, 90, 55, 35, 75, 50, 80, 60, 25]

  return (
    <div className={`bg-white rounded-lg shadow p-6 ${className}`}>
      <div className="h-6 bg-gray-200 rounded w-48 mb-4" />
      {/* Chart area */}
      <div className="h-64 bg-gray-100 rounded-lg flex items-end justify-around p-4">
        {barHeights.map((height, i) => (
          <div
            key={i}
            className="bg-gray-200 rounded-t w-4"
            style={{ height: `${height}%` }}
          />
        ))}
      </div>
    </div>
  )
}

/**
 * Chart skeleton generic (AC#5)
 * For any chart component
 */
export function ChartSkeleton({
  height = 256,
  className = '',
}: {
  height?: number
  className?: string
}) {
  return (
    <div
      className={`bg-gray-100 rounded-lg flex items-center justify-center ${className}`}
      style={{ height }}
    >
      <div className="text-center">
        <svg
          className="w-12 h-12 mx-auto text-gray-300 animate-pulse"
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
          aria-hidden="true"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={1.5}
            d="M7 12l3-3 3 3 4-4M8 21l4-4 4 4M3 4h18M4 4h16v12a1 1 0 01-1 1H5a1 1 0 01-1-1V4z"
          />
        </svg>
        <p className="mt-2 text-sm text-gray-400">Cargando gráfico...</p>
      </div>
    </div>
  )
}

/**
 * Location breakdown skeleton (AC#5)
 */
export function LocationBreakdownSkeleton({ className = '' }: { className?: string }) {
  return (
    <div className={`bg-gray-50 rounded-lg p-6 ${className}`}>
      <div className="h-6 bg-gray-200 rounded w-32 mb-4" />
      <div className="h-4 bg-gray-200 rounded w-64 mb-4" />
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {[1, 2, 3].map((i) => (
          <div key={i} className="bg-white rounded-lg shadow p-4">
            {/* Header */}
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center">
                <div className="h-6 w-6 bg-gray-200 rounded-full mr-2" />
                <div className="h-4 bg-gray-200 rounded w-24" />
              </div>
              <div className="h-5 w-16 bg-gray-200 rounded-full" />
            </div>
            {/* Revenue */}
            <div className="h-6 bg-gray-200 rounded w-28 mb-2" />
            {/* Progress bar */}
            <div className="h-2 bg-gray-200 rounded-full" />
          </div>
        ))}
      </div>
    </div>
  )
}

/**
 * Top products table skeleton (AC#5)
 */
export function TopProductsSkeleton({ className = '' }: { className?: string }) {
  return (
    <div className={`bg-white rounded-lg shadow p-6 ${className}`}>
      <div className="h-6 bg-gray-200 rounded w-40 mb-4" />
      <div className="space-y-3">
        {Array.from({ length: 5 }).map((_, i) => (
          <div key={i} className="flex items-center justify-between py-2 border-b border-gray-100">
            <div className="flex items-center">
              <div className="h-6 w-6 bg-gray-200 rounded-full mr-3" />
              <div className="h-4 bg-gray-200 rounded w-32" />
            </div>
            <div className="h-4 bg-gray-200 rounded w-20" />
          </div>
        ))}
      </div>
    </div>
  )
}

export default DashboardSkeleton
