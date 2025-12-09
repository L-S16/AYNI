/**
 * DashboardSummaryCard Component
 * Story 5.2: Annual Dashboard Frontend UI (Task 4)
 *
 * Displays 3 key summary metrics at the top of the dashboard.
 * Shows: Total annual revenue, Annual growth %, Average monthly revenue
 *
 * AC#3: Summary Metrics
 */

import type { ReactNode } from 'react'
import type { DashboardSummaryMetric, AlertLevel } from '../../api/analytics'

interface DashboardSummaryCardProps {
  /** Array of 3 summary metrics */
  metrics: DashboardSummaryMetric[]
}

/**
 * Alert level styles for summary metrics
 */
const alertStyles: Record<AlertLevel, { bg: string; text: string; border: string }> = {
  success: {
    bg: 'bg-green-50',
    text: 'text-green-700',
    border: 'border-green-200',
  },
  warning: {
    bg: 'bg-yellow-50',
    text: 'text-yellow-700',
    border: 'border-yellow-200',
  },
  critical: {
    bg: 'bg-red-50',
    text: 'text-red-700',
    border: 'border-red-200',
  },
}

/**
 * Icons for each metric type
 */
const metricIcons: Record<string, ReactNode> = {
  total_annual_revenue: (
    <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
    </svg>
  ),
  annual_growth: (
    <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" />
    </svg>
  ),
  avg_monthly_revenue: (
    <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 7h6m0 10v-3m-3 3h.01M9 17h.01M9 14h.01M12 14h.01M15 11h.01M12 11h.01M9 11h.01M7 21h10a2 2 0 002-2V5a2 2 0 00-2-2H7a2 2 0 00-2 2v14a2 2 0 002 2z" />
    </svg>
  ),
}

/**
 * Default icon for unknown metric types
 */
const defaultIcon = (
  <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
  </svg>
)

/**
 * Tooltip content for each metric type
 */
const tooltipContent: Record<string, string> = {
  tooltip_annual_revenue: 'Suma total de ingresos del año seleccionado',
  tooltip_annual_growth: 'Cambio porcentual comparado con el año anterior',
  tooltip_avg_monthly: 'Promedio de ingresos mensuales del año',
}

/**
 * DashboardSummaryCard displays 3 key metrics at the top of the dashboard
 */
export function DashboardSummaryCard({ metrics }: DashboardSummaryCardProps) {
  return (
    <div className="bg-white rounded-lg shadow p-6 mb-6">
      <h2 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
        <svg className="w-5 h-5 mr-2 text-sky-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
        </svg>
        Resumen Anual
      </h2>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {metrics.map((metric) => (
          <SummaryMetricItem key={metric.key} metric={metric} />
        ))}
      </div>
    </div>
  )
}

/**
 * Individual summary metric item
 */
function SummaryMetricItem({ metric }: { metric: DashboardSummaryMetric }) {
  const {
    key,
    label,
    formatted,
    change_pct,
    change_direction,
    alert_level,
    tooltip_key,
  } = metric

  const style = alertStyles[alert_level]
  const icon = metricIcons[key] || defaultIcon
  const tooltip = tooltip_key ? tooltipContent[tooltip_key] : null

  return (
    <div
      className={`
        rounded-lg p-4 border
        ${style.bg} ${style.border}
      `}
    >
      {/* Icon and Label */}
      <div className="flex items-center justify-between mb-2">
        <div className="flex items-center">
          <span className={`${style.text} mr-2`}>{icon}</span>
          <span className="text-sm font-medium text-gray-700">{label}</span>
        </div>
        {tooltip && (
          <InfoTooltip content={tooltip} />
        )}
      </div>

      {/* Value */}
      <p className="text-2xl font-bold text-gray-900 mb-1">
        {formatted}
      </p>

      {/* Change Indicator */}
      {change_pct !== null && change_direction !== null && (
        <div className="flex items-center">
          <ChangeIndicator direction={change_direction} />
          <span
            className={`text-sm font-medium ml-1 ${
              change_direction === 'up'
                ? 'text-green-600'
                : change_direction === 'down'
                ? 'text-red-600'
                : 'text-gray-500'
            }`}
          >
            {formatChangePercent(change_pct)}
          </span>
          <span className="text-xs text-gray-500 ml-2">vs. año anterior</span>
        </div>
      )}
    </div>
  )
}

/**
 * Change direction indicator arrow
 */
function ChangeIndicator({ direction }: { direction: 'up' | 'down' | 'flat' }) {
  if (direction === 'flat') {
    return (
      <svg className="w-4 h-4 text-gray-400" fill="currentColor" viewBox="0 0 20 20">
        <path fillRule="evenodd" d="M3 10a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1z" clipRule="evenodd" />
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
        <path fillRule="evenodd" d="M5.293 9.707a1 1 0 010-1.414l4-4a1 1 0 011.414 0l4 4a1 1 0 01-1.414 1.414L11 7.414V15a1 1 0 11-2 0V7.414L6.707 9.707a1 1 0 01-1.414 0z" clipRule="evenodd" />
      ) : (
        <path fillRule="evenodd" d="M14.707 10.293a1 1 0 010 1.414l-4 4a1 1 0 01-1.414 0l-4-4a1 1 0 111.414-1.414L9 12.586V5a1 1 0 012 0v7.586l2.293-2.293a1 1 0 011.414 0z" clipRule="evenodd" />
      )}
    </svg>
  )
}

/**
 * Info tooltip component (AC#3 - info tooltip for each metric)
 */
function InfoTooltip({ content }: { content: string }) {
  return (
    <div className="relative group">
      <button
        type="button"
        className="text-gray-400 hover:text-gray-600 transition-colors"
        aria-label="Más información"
      >
        <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
          <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z" clipRule="evenodd" />
        </svg>
      </button>
      <div className="absolute z-10 invisible group-hover:visible bg-gray-900 text-white text-xs rounded py-1 px-2 -top-8 left-1/2 transform -translate-x-1/2 whitespace-nowrap">
        {content}
        <div className="absolute top-full left-1/2 transform -translate-x-1/2 border-4 border-transparent border-t-gray-900" />
      </div>
    </div>
  )
}

/**
 * Format change percentage with sign
 */
function formatChangePercent(value: number): string {
  const sign = value >= 0 ? '+' : ''
  return `${sign}${value.toFixed(1).replace('.', ',')}%`
}

export default DashboardSummaryCard
