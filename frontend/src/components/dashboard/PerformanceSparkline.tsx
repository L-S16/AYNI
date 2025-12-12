/**
 * PerformanceSparkline Component
 * Story 6-4: Performance Index Historical Trends (AC#2)
 *
 * A minimal sparkline chart displaying 12-month performance history.
 * Features:
 * - No axes, labels, or grid - pure trend visualization
 * - Color-coded based on current tier
 * - Responsive sizing
 * - Accessibility support (role="img" with aria-label)
 * - Respects prefers-reduced-motion
 *
 * Uses Recharts AreaChart for the sparkline visualization.
 */

import { useMemo } from 'react'
import { ResponsiveContainer, AreaChart, Area } from 'recharts'
import type { PerformanceHistoryPoint, PerformanceTier } from '../../types/performance'
import { usePrefersReducedMotion } from '../../hooks/usePrefersReducedMotion'

/** Tier to gradient color mapping - uses colors from tiers.ts */
const TIER_COLORS: Record<PerformanceTier, { stroke: string; fill: string }> = {
  top_10: { stroke: '#22c55e', fill: 'url(#sparklineGradientTop10)' },
  top_25: { stroke: '#3b82f6', fill: 'url(#sparklineGradientTop25)' },
  top_50: { stroke: '#f59e0b', fill: 'url(#sparklineGradientTop50)' },
  rest: { stroke: '#6b7280', fill: 'url(#sparklineGradientRest)' },
}

interface PerformanceSparklineProps {
  /** Historical performance data points (oldest first) */
  history: PerformanceHistoryPoint[]
  /** Current performance tier for color coding */
  tier: PerformanceTier
  /** Width of the sparkline (default: 100%) */
  width?: number | string
  /** Height of the sparkline (default: 40) */
  height?: number
  /** Additional CSS classes */
  className?: string
  /** For testing */
  'data-testid'?: string
}

/**
 * PerformanceSparkline displays a minimal area chart showing score trends
 */
export function PerformanceSparkline({
  history,
  tier,
  width = '100%',
  height = 40,
  className = '',
  'data-testid': testId = 'performance-sparkline',
}: PerformanceSparklineProps) {
  const prefersReducedMotion = usePrefersReducedMotion()

  // Transform history data for Recharts
  const chartData = useMemo(
    () =>
      history.map((point, index) => ({
        index,
        score: point.score,
        period: point.period_month,
      })),
    [history]
  )

  // Get tier colors
  const colors = TIER_COLORS[tier] || TIER_COLORS.rest

  // Calculate score range for accessibility label
  const scores = history.map((p) => p.score)
  const minScore = scores.length > 0 ? Math.min(...scores) : 0
  const maxScore = scores.length > 0 ? Math.max(...scores) : 0
  const latestScore = scores.length > 0 ? scores[scores.length - 1] : 0

  // Accessibility label
  const ariaLabel = `Tendencia de rendimiento: ${history.length} meses. Puntaje actual ${latestScore.toFixed(0)}, rango ${minScore.toFixed(0)} - ${maxScore.toFixed(0)}`

  // Empty state
  if (history.length === 0) {
    return (
      <div
        className={`flex items-center justify-center bg-gray-50 rounded ${className}`}
        style={{ width, height }}
        role="img"
        aria-label="Sin datos históricos disponibles"
        data-testid={testId}
      >
        <span className="text-xs text-gray-400">Sin historial</span>
      </div>
    )
  }

  // Minimal data state (less than 2 points - can't show trend)
  if (history.length < 2) {
    return (
      <div
        className={`flex items-center justify-center bg-gray-50 rounded ${className}`}
        style={{ width, height }}
        role="img"
        aria-label="Datos insuficientes para mostrar tendencia"
        data-testid={testId}
      >
        <span className="text-xs text-gray-400">Datos insuficientes</span>
      </div>
    )
  }

  return (
    <div
      className={className}
      style={{ width, height }}
      role="img"
      aria-label={ariaLabel}
      data-testid={testId}
    >
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={chartData} margin={{ top: 2, right: 2, bottom: 2, left: 2 }}>
          {/* Gradient definitions for each tier */}
          <defs>
            <linearGradient id="sparklineGradientTop10" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#22c55e" stopOpacity={0.3} />
              <stop offset="100%" stopColor="#22c55e" stopOpacity={0.05} />
            </linearGradient>
            <linearGradient id="sparklineGradientTop25" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#3b82f6" stopOpacity={0.3} />
              <stop offset="100%" stopColor="#3b82f6" stopOpacity={0.05} />
            </linearGradient>
            <linearGradient id="sparklineGradientTop50" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#f59e0b" stopOpacity={0.3} />
              <stop offset="100%" stopColor="#f59e0b" stopOpacity={0.05} />
            </linearGradient>
            <linearGradient id="sparklineGradientRest" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#6b7280" stopOpacity={0.3} />
              <stop offset="100%" stopColor="#6b7280" stopOpacity={0.05} />
            </linearGradient>
          </defs>

          <Area
            type="monotone"
            dataKey="score"
            stroke={colors.stroke}
            strokeWidth={1.5}
            fill={colors.fill}
            dot={false}
            activeDot={false}
            isAnimationActive={!prefersReducedMotion}
            animationDuration={500}
            animationEasing="ease-out"
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  )
}

export default PerformanceSparkline
export type { PerformanceSparklineProps }
