/**
 * MonthlyCard Component
 * Story 5.2: Annual Dashboard Frontend UI (Task 3)
 * Story 5.8: Dashboard Performance Optimization (Task 3 - Hover Prefetch)
 *
 * Displays a single month's performance in the annual dashboard grid.
 * Shows revenue, growth percentage, alert level badge, and navigation.
 *
 * AC#2: Monthly Card Display
 * AC#4: Navigation to Monthly View
 * Story 5.8 AC#4: Prefetch on Hover (300ms debounce)
 */

import { useRef, useCallback } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import type { MonthlyCardData, AlertLevel } from '../../api/analytics'
import { getMonthlyDashboardData } from '../../api/analytics'
import { getMonthlyDashboardQueryKey } from '../../hooks/useMonthlyDashboard'

interface MonthlyCardProps {
  /** Monthly card data from API */
  monthData: MonthlyCardData
  /** Whether this is the current month (highlighted) */
  isCurrentMonth: boolean
  /** Click handler for navigation to monthly view */
  onClick: (month: number) => void
  /** Company ID for prefetch - Story 5.8 AC#4 */
  companyId?: number
  /** Year for prefetch - Story 5.8 AC#4 */
  year?: number
  /** Location ID for prefetch - Story 5.8 AC#4 */
  locationId?: number | null
}

/**
 * Alert level styles and icons (AC#2)
 */
const alertStyles: Record<AlertLevel, { bg: string; text: string; icon: string }> = {
  success: {
    bg: 'bg-green-100',
    text: 'text-green-800',
    icon: '✅',
  },
  warning: {
    bg: 'bg-yellow-100',
    text: 'text-yellow-800',
    icon: '⚠️',
  },
  critical: {
    bg: 'bg-red-100',
    text: 'text-red-800',
    icon: '❌',
  },
}

/**
 * MonthlyCard displays a single month's performance metrics
 * Story 5.8 AC#4: Prefetch on Hover (300ms debounce)
 */
export function MonthlyCard({
  monthData,
  isCurrentMonth,
  onClick,
  companyId,
  year,
  locationId,
}: MonthlyCardProps) {
  const {
    month,
    month_name,
    revenue_formatted,
    growth_pct,
    growth_direction,
    alert_level,
    has_data,
  } = monthData

  const alertStyle = alertStyles[alert_level]

  // Story 5.8 AC#4: Prefetch on Hover with 300ms debounce
  const queryClient = useQueryClient()
  const prefetchTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null)

  const handleMouseEnter = useCallback(() => {
    // Only prefetch if we have the required data and the card has data
    if (!companyId || !year || !has_data) return

    // Clear any existing timeout
    if (prefetchTimeoutRef.current) {
      clearTimeout(prefetchTimeoutRef.current)
    }

    // Debounce prefetch by 300ms to avoid unnecessary requests on quick mouse movements
    prefetchTimeoutRef.current = setTimeout(() => {
      queryClient.prefetchQuery({
        queryKey: getMonthlyDashboardQueryKey(companyId, year, month, locationId),
        queryFn: async () => {
          const response = await getMonthlyDashboardData(companyId, year, month, locationId)
          return response.data
        },
        staleTime: 5 * 60 * 1000, // 5 minutes
      })
    }, 300)
  }, [companyId, year, month, locationId, has_data, queryClient])

  const handleMouseLeave = useCallback(() => {
    // Cancel pending prefetch on mouse leave
    if (prefetchTimeoutRef.current) {
      clearTimeout(prefetchTimeoutRef.current)
      prefetchTimeoutRef.current = null
    }
  }, [])

  // Handle "no data" state (AC#2)
  if (!has_data) {
    return (
      <div
        className={`
          bg-gray-50 rounded-lg p-4 border-2 border-dashed border-gray-200
          ${isCurrentMonth ? 'ring-2 ring-sky-500 ring-offset-2' : ''}
        `}
      >
        <div className="text-center">
          <h3 className="text-sm font-semibold text-gray-500 mb-2">
            {month_name}
          </h3>
          <p className="text-gray-400 text-sm">Sin datos</p>
        </div>
      </div>
    )
  }

  return (
    <button
      onClick={() => onClick(month)}
      onMouseEnter={handleMouseEnter}
      onMouseLeave={handleMouseLeave}
      className={`
        bg-white rounded-lg shadow p-4 hover:shadow-md transition-all
        text-left w-full group cursor-pointer
        ${isCurrentMonth ? 'ring-2 ring-sky-500 ring-offset-2' : ''}
      `}
      type="button"
    >
      {/* Month Name and Alert Badge */}
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-sm font-semibold text-gray-900 group-hover:text-sky-600 transition-colors">
          {month_name}
        </h3>
        <span
          className={`
            inline-flex items-center justify-center w-6 h-6 rounded-full text-xs
            ${alertStyle.bg} ${alertStyle.text}
          `}
          title={`Estado: ${alert_level}`}
        >
          {alertStyle.icon}
        </span>
      </div>

      {/* Revenue - Main Metric */}
      <div className="mb-2">
        <p className="text-lg font-bold text-gray-900">
          {revenue_formatted}
        </p>
      </div>

      {/* Growth Indicator (AC#2) */}
      <div className="flex items-center">
        {growth_pct !== null && growth_direction !== null ? (
          <>
            <GrowthArrow direction={growth_direction} />
            <span
              className={`text-sm font-medium ml-1 ${
                growth_direction === 'up'
                  ? 'text-green-600'
                  : growth_direction === 'down'
                  ? 'text-red-600'
                  : 'text-gray-500'
              }`}
            >
              {formatGrowthPercent(growth_pct)}
            </span>
          </>
        ) : (
          <span className="text-xs text-gray-400">--</span>
        )}
      </div>

      {/* Current Month Indicator */}
      {isCurrentMonth && (
        <div className="mt-2 pt-2 border-t border-gray-100">
          <span className="text-xs text-sky-600 font-medium">
            Mes actual
          </span>
        </div>
      )}
    </button>
  )
}

/**
 * Growth arrow component with direction
 */
function GrowthArrow({ direction }: { direction: 'up' | 'down' | 'flat' }) {
  if (direction === 'flat') {
    return (
      <svg className="w-4 h-4 text-gray-400" fill="currentColor" viewBox="0 0 20 20">
        <path
          fillRule="evenodd"
          d="M3 10a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1z"
          clipRule="evenodd"
        />
      </svg>
    )
  }

  const isUp = direction === 'up'
  return (
    <svg
      className={`w-4 h-4 ${isUp ? 'text-green-500' : 'text-red-500'}`}
      fill="currentColor"
      viewBox="0 0 20 20"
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
  )
}

/**
 * Format growth percentage with sign and decimal (AC#2)
 * Chilean format: +12,5% or -8,2%
 */
function formatGrowthPercent(value: number): string {
  const sign = value >= 0 ? '+' : ''
  return `${sign}${value.toFixed(1).replace('.', ',')}%`
}

export default MonthlyCard
