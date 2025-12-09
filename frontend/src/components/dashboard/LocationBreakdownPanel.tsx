/**
 * LocationBreakdownPanel Component
 * Story 5.5: Location Breakdown Panel Multi-Location Support
 * Story 5.8: Dashboard Performance Optimization (Task 4-5)
 *
 * Enhanced panel displaying location cards with metrics and comparison chart.
 * - AC#1: Only renders if location_count >= 2
 * - AC#6: Sorted by is_primary DESC, then revenue DESC
 * - AC#7: Conditional rendering for multi-location companies
 * - AC#8: Horizontal bar comparison chart
 *
 * Story 5.8 Performance Optimizations:
 * - AC#5: Location panel loads last (below fold)
 * - AC#6: LocationComparisonChart lazy loaded
 */

import { lazy, Suspense } from 'react'
import { LocationCard } from './LocationCard'
import { ChartSkeleton } from './DashboardSkeleton'
import type { LocationMetrics } from '../../api/analytics'

// Story 5.8 AC#6: Code splitting - Lazy load chart component (Recharts is heavy)
const LocationComparisonChart = lazy(() => import('./LocationComparisonChart'))

interface LocationBreakdownPanelProps {
  /** Array of location metrics for all company locations */
  locations: LocationMetrics[]
  /** Currently selected location ID (for highlighting) */
  selectedLocationId?: number | null
  /** Callback when a location card is clicked */
  onLocationClick: (locationId: number) => void
  /** Optional: Show comparison chart (default: true) */
  showChart?: boolean
}

export function LocationBreakdownPanel({
  locations,
  selectedLocationId,
  onLocationClick,
  showChart = true,
}: LocationBreakdownPanelProps) {
  // AC#1, AC#7: Don't render if less than 2 locations
  if (!locations || locations.length < 2) {
    return null
  }

  // AC#6: Sort locations: primary first, then by revenue descending
  const sortedLocations = [...locations].sort((a, b) => {
    // Primary locations come first
    if (a.is_primary && !b.is_primary) return -1
    if (!a.is_primary && b.is_primary) return 1

    // Then sort by revenue (descending)
    return b.revenue - a.revenue
  })

  // Calculate total revenue for percentage calculations
  const totalRevenue = sortedLocations.reduce((sum, loc) => sum + loc.revenue, 0)

  // Add rank and revenue percentage to each location
  const rankedLocations = sortedLocations.map((location, index) => ({
    ...location,
    rank: index + 1,
    revenue_pct: totalRevenue > 0 ? (location.revenue / totalRevenue) * 100 : 0,
  }))

  return (
    <div className="bg-gray-50 rounded-lg p-6 mb-8">
      <div className="flex items-center justify-between mb-2">
        <h2 className="text-xl font-bold text-gray-900 flex items-center">
          <svg
            className="w-5 h-5 mr-2 text-sky-500"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z"
            />
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M15 11a3 3 0 11-6 0 3 3 0 016 0z"
            />
          </svg>
          Rendimiento por Ubicación
        </h2>
        <span className="text-sm text-gray-500">
          {locations.length} ubicaciones
        </span>
      </div>
      <p className="text-sm text-gray-600 mb-6">
        Haz clic en una ubicación para ver sus métricas detalladas
      </p>

      {/* AC#8: Horizontal Bar Comparison Chart - Hidden on mobile (sm), shown on tablet+ */}
      {/* Story 5.8 AC#5/AC#6: Lazy loaded with Suspense (below fold) */}
      {showChart && (
        <div className="hidden sm:block mb-6">
          <Suspense fallback={<ChartSkeleton height={Math.max(200, rankedLocations.length * 50)} />}>
            <LocationComparisonChart
              locations={rankedLocations}
              selectedLocationId={selectedLocationId}
              onLocationClick={onLocationClick}
            />
          </Suspense>
        </div>
      )}

      {/* Location Cards Grid - Responsive */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {rankedLocations.map((location) => (
          <LocationCard
            key={location.id}
            location={location}
            rank={location.rank}
            revenuePct={location.revenue_pct}
            isSelected={selectedLocationId === location.id}
            onClick={onLocationClick}
          />
        ))}
      </div>
    </div>
  )
}
