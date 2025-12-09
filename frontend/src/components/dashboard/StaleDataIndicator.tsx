/**
 * StaleDataIndicator Component
 * Story 5.7: Dashboard Empty States & Error Handling (Task 9)
 *
 * Displays indicator when cached data is older than threshold.
 * Shows timestamp and provides refresh button.
 *
 * AC#8: Stale Data Indicator
 * AC#10: Accessibility
 */

import { useState, useEffect } from 'react'

export interface StaleDataIndicatorProps {
  /** Last updated timestamp (ISO string or Date) */
  lastUpdated: string | Date | null
  /** Threshold in minutes after which data is considered stale (default: 60) */
  staleThresholdMinutes?: number
  /** Callback when user clicks refresh */
  onRefresh?: () => void
  /** Whether refresh is in progress */
  isRefreshing?: boolean
  /** Custom class name */
  className?: string
}

/**
 * Format time difference in Spanish
 */
function formatTimeDifference(minutes: number): string {
  if (minutes < 1) return 'hace un momento'
  if (minutes < 60) return `hace ${Math.floor(minutes)} minuto${minutes >= 2 ? 's' : ''}`

  const hours = Math.floor(minutes / 60)
  if (hours < 24) return `hace ${hours} hora${hours >= 2 ? 's' : ''}`

  const days = Math.floor(hours / 24)
  return `hace ${days} día${days >= 2 ? 's' : ''}`
}

/**
 * Calculate minutes since last update
 */
function getMinutesSince(lastUpdated: string | Date | null): number {
  if (!lastUpdated) return 0

  const updateTime = lastUpdated instanceof Date ? lastUpdated : new Date(lastUpdated)
  const now = new Date()
  const diffMs = now.getTime() - updateTime.getTime()
  return diffMs / (1000 * 60)
}

/**
 * StaleDataIndicator shows when data is outdated and allows refresh.
 */
export function StaleDataIndicator({
  lastUpdated,
  staleThresholdMinutes = 60,
  onRefresh,
  isRefreshing = false,
  className = '',
}: StaleDataIndicatorProps) {
  const [minutesSince, setMinutesSince] = useState<number>(0)

  // Update time difference every minute
  useEffect(() => {
    const updateDifference = () => {
      setMinutesSince(getMinutesSince(lastUpdated))
    }

    updateDifference()
    const interval = setInterval(updateDifference, 60000) // Update every minute

    return () => clearInterval(interval)
  }, [lastUpdated])

  // Don't show if no lastUpdated or data is fresh
  if (!lastUpdated || minutesSince < staleThresholdMinutes) {
    return null
  }

  const timeLabel = formatTimeDifference(minutesSince)
  const isVeryStale = minutesSince > staleThresholdMinutes * 2 // Double threshold = very stale

  return (
    <div
      className={`flex items-center justify-between px-4 py-2 rounded-md ${
        isVeryStale
          ? 'bg-yellow-100 border border-yellow-300'
          : 'bg-yellow-50 border border-yellow-200'
      } ${className}`}
      role="status"
      aria-live="polite"
    >
      <div className="flex items-center">
        {/* Clock Icon */}
        <svg
          className="w-4 h-4 text-yellow-600 mr-2 flex-shrink-0"
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
          aria-hidden="true"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"
          />
        </svg>

        {/* Message (AC#8) */}
        <span className="text-sm text-yellow-800">
          Datos de <span className="font-medium">{timeLabel}</span>
          {isVeryStale && ' - Los datos pueden estar desactualizados'}
        </span>
      </div>

      {/* Refresh Button (AC#8) */}
      {onRefresh && (
        <button
          onClick={onRefresh}
          disabled={isRefreshing}
          className={`
            inline-flex items-center px-3 py-1 text-sm font-medium rounded-md
            transition-colors focus:outline-none focus:ring-2 focus:ring-yellow-500 focus:ring-offset-2
            ${
              isRefreshing
                ? 'bg-yellow-100 text-yellow-400 cursor-not-allowed'
                : 'bg-yellow-200 text-yellow-800 hover:bg-yellow-300'
            }
          `}
          aria-label="Actualizar datos"
        >
          <svg
            className={`w-4 h-4 mr-1 ${isRefreshing ? 'animate-spin' : ''}`}
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            aria-hidden="true"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
            />
          </svg>
          {isRefreshing ? 'Actualizando...' : 'Actualizar'}
        </button>
      )}
    </div>
  )
}

/**
 * Compact inline variant for headers
 */
export function StaleDataBadge({
  lastUpdated,
  staleThresholdMinutes = 60,
  className = '',
}: Pick<StaleDataIndicatorProps, 'lastUpdated' | 'staleThresholdMinutes' | 'className'>) {
  const minutesSince = getMinutesSince(lastUpdated)

  if (!lastUpdated || minutesSince < staleThresholdMinutes) {
    return null
  }

  const timeLabel = formatTimeDifference(minutesSince)

  return (
    <span
      className={`inline-flex items-center px-2 py-0.5 text-xs font-medium rounded-full bg-yellow-100 text-yellow-800 ${className}`}
      title={`Última actualización: ${timeLabel}`}
    >
      <svg
        className="w-3 h-3 mr-1"
        fill="none"
        viewBox="0 0 24 24"
        stroke="currentColor"
        aria-hidden="true"
      >
        <path
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth={2}
          d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"
        />
      </svg>
      {timeLabel}
    </span>
  )
}

export default StaleDataIndicator
