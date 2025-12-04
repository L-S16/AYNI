/**
 * LocationBreakdownPanel Component
 * Story 3.6: Multi-Location Dashboard View Toggle (Task 3 - AC#1, AC#6)
 *
 * Displays a grid of location cards with metrics.
 * Only renders if location_count >= 2.
 * Sorted by is_primary DESC, then revenue DESC.
 */

import { LocationCard } from './LocationCard'
import type { LocationMetrics } from '../../api/analytics'

interface LocationBreakdownPanelProps {
  locations: LocationMetrics[]
  onLocationClick: (locationId: number) => void
}

export function LocationBreakdownPanel({
  locations,
  onLocationClick,
}: LocationBreakdownPanelProps) {
  // Don't render if less than 2 locations (AC#3)
  if (!locations || locations.length < 2) {
    return null
  }

  // Sort locations: primary first, then by revenue descending
  const sortedLocations = [...locations].sort((a, b) => {
    // Primary locations come first
    if (a.is_primary && !b.is_primary) return -1
    if (!a.is_primary && b.is_primary) return 1

    // Then sort by revenue (descending)
    return b.revenue - a.revenue
  })

  return (
    <div className="bg-gray-50 rounded-lg p-6 mb-8">
      <h2 className="text-xl font-bold text-gray-900 mb-4">
        Rendimiento por Ubicación
      </h2>
      <p className="text-sm text-gray-600 mb-6">
        Haz clic en una ubicación para ver sus métricas detalladas
      </p>

      {/* Location Cards Grid - Responsive */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {sortedLocations.map((location) => (
          <LocationCard
            key={location.id}
            location={location}
            onClick={onLocationClick}
          />
        ))}
      </div>
    </div>
  )
}
