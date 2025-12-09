/**
 * LocationCard Component
 * Story 5.5: Location Breakdown Panel Multi-Location Support
 *
 * Enhanced location card with rank badge, revenue percentage, and selected state.
 * - AC#2: Growth % and alert coloring
 * - AC#3: Rank badge (1st, 2nd, 3rd, etc.)
 * - AC#4: Primary location badge
 * - AC#5: Selected/highlighted state
 */

import type { LocationMetrics } from '../../api/analytics'

interface LocationCardProps {
  /** Location metrics data */
  location: LocationMetrics
  /** Rank position by revenue (1 = highest) */
  rank?: number
  /** Percentage of total company revenue */
  revenuePct?: number
  /** Whether this card is currently selected */
  isSelected?: boolean
  /** Callback when card is clicked */
  onClick: (locationId: number) => void
}

export function LocationCard({
  location,
  rank,
  revenuePct,
  isSelected = false,
  onClick,
}: LocationCardProps) {
  // Format numbers for Chilean locale
  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('es-CL', {
      style: 'currency',
      currency: 'CLP',
      minimumFractionDigits: 0,
    }).format(value)
  }

  const formatNumber = (value: number) => {
    return new Intl.NumberFormat('es-CL').format(value)
  }

  const formatPercent = (value: number | null | undefined) => {
    if (value == null) return 'N/A'
    const sign = value >= 0 ? '+' : ''
    return `${sign}${value.toFixed(1)}%`
  }

  const isPositiveGrowth = (location.growth_pct ?? 0) >= 0

  // Get alert color based on growth percentage
  const getAlertColor = () => {
    if (location.growth_pct == null) return 'neutral'
    if (location.growth_pct >= 0) return 'success'
    if (location.growth_pct >= -10) return 'warning'
    return 'critical'
  }
  const alertLevel = getAlertColor()

  // Get rank badge color based on position
  const getRankBadgeClass = (position: number) => {
    switch (position) {
      case 1:
        return 'bg-yellow-100 text-yellow-800 border-yellow-300' // Gold
      case 2:
        return 'bg-gray-100 text-gray-700 border-gray-300' // Silver
      case 3:
        return 'bg-orange-100 text-orange-800 border-orange-300' // Bronze
      default:
        return 'bg-gray-50 text-gray-600 border-gray-200'
    }
  }

  return (
    <button
      onClick={() => onClick(location.id)}
      className={`rounded-lg shadow p-6 hover:shadow-md transition-all text-left w-full group ${
        isSelected
          ? 'bg-sky-50 border-2 border-sky-500 ring-2 ring-sky-200'
          : 'bg-white border-2 border-transparent hover:border-sky-200'
      }`}
      type="button"
      aria-pressed={isSelected}
      data-testid={`location-card-${location.id}`}
    >
      {/* Header: Rank Badge + Name + Primary Badge */}
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center space-x-2">
          {/* Rank Badge (AC#3) */}
          {rank && (
            <span
              className={`inline-flex items-center justify-center w-7 h-7 rounded-full text-xs font-bold border ${getRankBadgeClass(rank)}`}
              title={`#${rank} por ingresos`}
            >
              #{rank}
            </span>
          )}
          <h3 className={`text-lg font-semibold transition-colors ${
            isSelected ? 'text-sky-700' : 'text-gray-900 group-hover:text-sky-600'
          }`}>
            {location.name}
          </h3>
        </div>
        {/* Primary Badge (AC#4) */}
        {location.is_primary && (
          <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-sky-100 text-sky-800">
            Principal
          </span>
        )}
      </div>

      {/* Key Metrics */}
      <div className="space-y-3">
        {/* Revenue with Percentage Bar */}
        <div>
          <div className="flex items-center justify-between mb-1">
            <p className="text-xs text-gray-500">Ingresos</p>
            {revenuePct !== undefined && (
              <span className="text-xs font-medium text-gray-600">
                {revenuePct.toFixed(1)}% del total
              </span>
            )}
          </div>
          <p className="text-xl font-bold text-gray-900 mb-2">
            {formatCurrency(location.revenue)}
          </p>
          {/* Revenue percentage bar */}
          {revenuePct !== undefined && (
            <div className="w-full bg-gray-200 rounded-full h-1.5">
              <div
                className={`h-1.5 rounded-full transition-all ${
                  isSelected ? 'bg-sky-600' : 'bg-sky-500'
                }`}
                style={{ width: `${Math.min(revenuePct, 100)}%` }}
              />
            </div>
          )}
        </div>

        {/* Transaction Count and Average */}
        <div className="grid grid-cols-2 gap-4">
          <div>
            <p className="text-xs text-gray-500 mb-1">Transacciones</p>
            <p className="text-sm font-semibold text-gray-700">
              {formatNumber(location.transaction_count)}
            </p>
          </div>
          <div>
            <p className="text-xs text-gray-500 mb-1">Promedio</p>
            <p className="text-sm font-semibold text-gray-700">
              {formatCurrency(location.avg_transaction)}
            </p>
          </div>
        </div>

        {/* Growth Indicator with Alert Coloring (AC#2) */}
        <div className="flex items-center pt-2 border-t border-gray-200">
          <svg
            className={`w-4 h-4 mr-1 ${
              alertLevel === 'success'
                ? 'text-green-500'
                : alertLevel === 'warning'
                  ? 'text-amber-500'
                  : alertLevel === 'neutral'
                    ? 'text-gray-400'
                    : 'text-red-500'
            }`}
            fill="currentColor"
            viewBox="0 0 20 20"
          >
            {isPositiveGrowth ? (
              <path
                fillRule="evenodd"
                d="M12 7a1 1 0 011-1h4a1 1 0 011 1v4a1 1 0 11-2 0V8.414l-5.293 5.293a1 1 0 01-1.414 0L7 11.414l-4.293 4.293a1 1 0 01-1.414-1.414l5-5a1 1 0 011.414 0L10 11.586 14.586 7H13a1 1 0 01-1-1z"
                clipRule="evenodd"
              />
            ) : (
              <path
                fillRule="evenodd"
                d="M12 13a1 1 0 001 1h4a1 1 0 001-1v-4a1 1 0 10-2 0v2.586l-5.293-5.293a1 1 0 00-1.414 0L7 8.586 2.707 4.293a1 1 0 00-1.414 1.414l5 5a1 1 0 001.414 0L10 8.414 14.586 13H13a1 1 0 00-1 1z"
                clipRule="evenodd"
              />
            )}
          </svg>
          <span
            className={`text-sm font-medium ${
              alertLevel === 'success'
                ? 'text-green-600'
                : alertLevel === 'warning'
                  ? 'text-amber-600'
                  : alertLevel === 'neutral'
                    ? 'text-gray-500'
                    : 'text-red-600'
            }`}
          >
            {formatPercent(location.growth_pct)}
          </span>
          <span className="text-xs text-gray-500 ml-2">vs. período anterior</span>
        </div>
      </div>

      {/* Hover/Selected indicator */}
      <div className="mt-4 pt-4 border-t border-gray-200">
        <span className={`text-sm font-medium ${
          isSelected ? 'text-sky-700' : 'text-sky-600 group-hover:text-sky-700'
        }`}>
          {isSelected ? '✓ Seleccionado' : 'Ver detalles →'}
        </span>
      </div>
    </button>
  )
}
