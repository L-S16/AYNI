/**
 * LocationCard Component
 * Story 3.6: Multi-Location Dashboard View Toggle (Task 3 - AC#6)
 *
 * Displays a single location card with metrics and primary badge.
 * Clickable card triggers location drill-down navigation.
 */

import type { LocationMetrics } from '../../api/analytics'

interface LocationCardProps {
  location: LocationMetrics
  onClick: (locationId: number) => void
}

export function LocationCard({ location, onClick }: LocationCardProps) {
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

  const formatPercent = (value: number) => {
    const sign = value >= 0 ? '+' : ''
    return `${sign}${value.toFixed(1)}%`
  }

  const isPositiveGrowth = location.growth_pct >= 0

  return (
    <button
      onClick={() => onClick(location.id)}
      className="bg-white rounded-lg shadow p-6 hover:shadow-md transition-shadow text-left w-full group"
      type="button"
    >
      {/* Location Name with Primary Badge */}
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold text-gray-900 group-hover:text-sky-600 transition-colors">
          {location.name}
        </h3>
        {location.is_primary && (
          <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-sky-100 text-sky-800">
            Principal
          </span>
        )}
      </div>

      {/* Key Metrics */}
      <div className="space-y-3">
        {/* Revenue */}
        <div>
          <p className="text-xs text-gray-500 mb-1">Ingresos</p>
          <p className="text-xl font-bold text-gray-900">
            {formatCurrency(location.revenue)}
          </p>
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

        {/* Growth Indicator */}
        <div className="flex items-center pt-2 border-t border-gray-200">
          <svg
            className={`w-4 h-4 mr-1 ${
              isPositiveGrowth ? 'text-green-500' : 'text-red-500'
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
              isPositiveGrowth ? 'text-green-600' : 'text-red-600'
            }`}
          >
            {formatPercent(location.growth_pct)}
          </span>
          <span className="text-xs text-gray-500 ml-2">vs. período anterior</span>
        </div>
      </div>

      {/* Hover indicator */}
      <div className="mt-4 pt-4 border-t border-gray-200">
        <span className="text-sm text-sky-600 group-hover:text-sky-700 font-medium">
          Ver detalles →
        </span>
      </div>
    </button>
  )
}
