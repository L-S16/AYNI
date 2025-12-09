/**
 * DailyRevenueChart Component
 * Story 5.4: Monthly Dashboard Frontend UI (Task 3)
 * Story 5.8: Dashboard Performance Optimization (Task 8)
 *
 * Line/bar chart showing 28-31 daily data points for the month.
 * Features:
 * - X-axis: Day numbers (1, 2, 3... 31)
 * - Y-axis: Revenue with Chilean formatting ($1.234.567)
 * - Tooltip: Date, revenue, transactions, avg ticket on hover
 * - Highlights: Best and worst days annotated
 *
 * AC#2: Daily Revenue Chart
 * Story 5.8 AC#9: Performance optimizations
 * - Animation duration: 500ms (smooth 60fps)
 * - Animation easing: ease-out for natural motion
 */

import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ReferenceDot,
} from 'recharts'
import type { DailyDataPoint } from '../../api/analytics'

interface CustomTooltipProps {
  active?: boolean
  payload?: Array<{ payload: DailyDataPoint; value: number }>
  label?: string
}

interface DailyRevenueChartProps {
  /** Daily data points (28-31 days) */
  data: DailyDataPoint[]
  /** Year for display */
  year: number
  /** Month for display (1-12) */
  month: number
}

/**
 * Format currency in Chilean format ($1.234.567)
 */
function formatCurrency(value: number): string {
  return new Intl.NumberFormat('es-CL', {
    style: 'currency',
    currency: 'CLP',
    minimumFractionDigits: 0,
  }).format(value)
}

/**
 * Format Y-axis tick (abbreviated currency)
 */
function formatYAxisTick(value: number): string {
  if (value >= 1000000) {
    return `$${(value / 1000000).toFixed(1)}M`
  }
  if (value >= 1000) {
    return `$${(value / 1000).toFixed(0)}K`
  }
  return `$${value}`
}

/**
 * Custom tooltip component (AC#2)
 */
function CustomTooltip({ active, payload, label }: CustomTooltipProps) {
  if (!active || !payload || payload.length === 0) {
    return null
  }

  const data = payload[0].payload as DailyDataPoint

  return (
    <div className="bg-white shadow-lg rounded-lg p-3 border border-gray-200">
      <p className="font-semibold text-gray-900 mb-2">
        {data.day_of_week} {label}
      </p>
      <div className="space-y-1 text-sm">
        <p className="flex justify-between">
          <span className="text-gray-600">Ingresos:</span>
          <span className="font-medium text-gray-900 ml-3">{data.revenue_formatted}</span>
        </p>
        <p className="flex justify-between">
          <span className="text-gray-600">Transacciones:</span>
          <span className="font-medium text-gray-900 ml-3">{data.transactions}</span>
        </p>
        <p className="flex justify-between">
          <span className="text-gray-600">Ticket Promedio:</span>
          <span className="font-medium text-gray-900 ml-3">{formatCurrency(data.avg_ticket)}</span>
        </p>
        {data.vs_prev_day_pct !== null && (
          <p className="flex justify-between border-t border-gray-100 pt-1 mt-1">
            <span className="text-gray-600">vs. día anterior:</span>
            <span
              className={`font-medium ml-3 ${
                data.vs_prev_day_pct >= 0 ? 'text-green-600' : 'text-red-600'
              }`}
            >
              {data.vs_prev_day_pct >= 0 ? '+' : ''}
              {data.vs_prev_day_pct.toFixed(1)}%
            </span>
          </p>
        )}
      </div>
    </div>
  )
}

/**
 * DailyRevenueChart displays daily revenue for a month
 */
export function DailyRevenueChart(props: DailyRevenueChartProps) {
  const { data, month } = props
  // Note: year is available in props if needed
  // Process data to extract day numbers for X-axis
  const chartData = data.map((point) => ({
    ...point,
    day: parseInt(point.date.split('-')[2], 10),
    displayDate: `${parseInt(point.date.split('-')[2], 10)}/${month}`,
  }))

  // Find best and worst days with actual data (AC#2 - highlight)
  const daysWithData = chartData.filter((d) => d.has_data && d.revenue > 0)

  const bestDay = daysWithData.length > 0
    ? daysWithData.reduce((best, curr) =>
        curr.revenue > best.revenue ? curr : best
      )
    : null

  const worstDay = daysWithData.length > 1
    ? daysWithData.reduce((worst, curr) =>
        curr.revenue < worst.revenue ? curr : worst
      )
    : null

  // If no data, show empty state
  if (daysWithData.length === 0) {
    return (
      <div className="h-64 flex items-center justify-center bg-gray-50 rounded-lg">
        <div className="text-center">
          <svg className="w-12 h-12 text-gray-400 mx-auto mb-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
          </svg>
          <p className="text-gray-500">Sin datos para mostrar</p>
        </div>
      </div>
    )
  }

  // Calculate Y-axis domain
  const maxRevenue = Math.max(...daysWithData.map((d) => d.revenue))
  const yAxisMax = Math.ceil(maxRevenue * 1.1) // 10% padding

  return (
    <div className="space-y-4">
      {/* Chart - use fixed height (288px = h-72) to avoid ResponsiveContainer warnings */}
      {/* Story 5.8 AC#10: chart-container class prevents accidental zoom on mobile touch */}
      <div className="chart-container">
        <ResponsiveContainer width="100%" height={288}>
          <LineChart
            data={chartData}
            margin={{ top: 20, right: 30, left: 20, bottom: 5 }}
          >
            <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
            <XAxis
              dataKey="day"
              tick={{ fontSize: 12, fill: '#6b7280' }}
              tickLine={{ stroke: '#d1d5db' }}
              axisLine={{ stroke: '#d1d5db' }}
              label={{
                value: 'Día del mes',
                position: 'insideBottom',
                offset: -5,
                style: { fontSize: 11, fill: '#9ca3af' },
              }}
            />
            <YAxis
              tickFormatter={formatYAxisTick}
              tick={{ fontSize: 12, fill: '#6b7280' }}
              tickLine={{ stroke: '#d1d5db' }}
              axisLine={{ stroke: '#d1d5db' }}
              domain={[0, yAxisMax]}
              label={{
                value: 'Ingresos',
                angle: -90,
                position: 'insideLeft',
                style: { fontSize: 11, fill: '#9ca3af' },
              }}
            />
            <Tooltip content={<CustomTooltip />} />
            <Line
              type="monotone"
              dataKey="revenue"
              stroke="#0ea5e9"
              strokeWidth={2}
              dot={{ fill: '#0ea5e9', strokeWidth: 0, r: 3 }}
              activeDot={{ fill: '#0369a1', stroke: '#fff', strokeWidth: 2, r: 6 }}
              connectNulls={false}
              // Story 5.8 AC#9: Performance optimizations for smooth 60fps
              animationDuration={500}
              animationEasing="ease-out"
            />

            {/* Best day annotation (AC#2) */}
            {bestDay && (
              <ReferenceDot
                x={bestDay.day}
                y={bestDay.revenue}
                r={8}
                fill="#22c55e"
                stroke="#fff"
                strokeWidth={2}
              />
            )}

            {/* Worst day annotation (AC#2) */}
            {worstDay && worstDay.day !== bestDay?.day && (
              <ReferenceDot
                x={worstDay.day}
                y={worstDay.revenue}
                r={8}
                fill="#ef4444"
                stroke="#fff"
                strokeWidth={2}
              />
            )}
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* Legend for best/worst days */}
      <div className="flex justify-center space-x-6 text-sm">
        {bestDay && (
          <div className="flex items-center">
            <span className="w-3 h-3 rounded-full bg-green-500 mr-2" />
            <span className="text-gray-600">
              Mejor día: {bestDay.day}/{month} ({bestDay.revenue_formatted})
            </span>
          </div>
        )}
        {worstDay && worstDay.day !== bestDay?.day && (
          <div className="flex items-center">
            <span className="w-3 h-3 rounded-full bg-red-500 mr-2" />
            <span className="text-gray-600">
              Peor día: {worstDay.day}/{month} ({worstDay.revenue_formatted})
            </span>
          </div>
        )}
      </div>
    </div>
  )
}

export default DailyRevenueChart
