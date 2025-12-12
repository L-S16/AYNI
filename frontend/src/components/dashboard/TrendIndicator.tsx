/**
 * TrendIndicator Component
 * Story 6-4: Performance Index Historical Trends (AC#4)
 *
 * Displays trend direction with arrow icon and percentage change.
 * Features:
 * - Color-coded: green (up), red (down), gray (flat)
 * - Arrow icons for visual indication
 * - Percentage display with sign
 * - Spanish localization
 * - Accessible (aria-label)
 *
 * Originally from PerformanceIndexCard, extracted for reuse across dashboard.
 */

import type { TrendDirection } from '../../types/performance'

interface TrendIndicatorProps {
  /** Trend direction: 'up', 'down', or 'flat' */
  trend: TrendDirection
  /** Percentage change (can be null if no comparison available) */
  change: number | null
  /** Size variant */
  size?: 'sm' | 'md' | 'lg'
  /** Show label text (e.g., "vs. mes anterior") */
  showLabel?: boolean
  /** Custom label text */
  label?: string
  /** Additional CSS classes */
  className?: string
  /** For testing */
  'data-testid'?: string
}

const SIZE_CLASSES = {
  sm: {
    container: 'text-xs',
    icon: 'w-3 h-3',
  },
  md: {
    container: 'text-sm',
    icon: 'w-4 h-4',
  },
  lg: {
    container: 'text-base',
    icon: 'w-5 h-5',
  },
}

/**
 * TrendIndicator shows direction and magnitude of score changes
 */
export function TrendIndicator({
  trend,
  change,
  size = 'md',
  showLabel = true,
  label = 'vs. mes anterior',
  className = '',
  'data-testid': testId = 'trend-indicator',
}: TrendIndicatorProps) {
  const sizeClasses = SIZE_CLASSES[size]

  // Flat or no change state
  if (trend === 'flat' || change === null) {
    const ariaLabel = 'Sin cambio respecto al mes anterior'
    return (
      <span
        className={`inline-flex items-center text-gray-500 ${sizeClasses.container} ${className}`}
        role="status"
        aria-label={ariaLabel}
        data-testid={testId}
      >
        <svg
          className={`${sizeClasses.icon} mr-1`}
          fill="currentColor"
          viewBox="0 0 20 20"
          aria-hidden="true"
        >
          <path
            fillRule="evenodd"
            d="M3 10a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1z"
            clipRule="evenodd"
          />
        </svg>
        <span>Sin cambio</span>
      </span>
    )
  }

  const isUp = trend === 'up'
  const colorClass = isUp ? 'text-green-600' : 'text-red-600'
  const sign = isUp ? '+' : ''
  const directionText = isUp ? 'subió' : 'bajó'
  const ariaLabel = `Puntaje ${directionText} ${Math.abs(change).toFixed(1)}% ${label}`

  return (
    <span
      className={`inline-flex items-center ${colorClass} ${sizeClasses.container} font-medium ${className}`}
      role="status"
      aria-label={ariaLabel}
      data-testid={testId}
    >
      <svg
        className={`${sizeClasses.icon} mr-1`}
        fill="currentColor"
        viewBox="0 0 20 20"
        aria-hidden="true"
      >
        {isUp ? (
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
      <span>
        {sign}
        {change?.toFixed(1)}%
        {showLabel && <span className="ml-1">{label}</span>}
      </span>
    </span>
  )
}

export default TrendIndicator
export type { TrendIndicatorProps }
