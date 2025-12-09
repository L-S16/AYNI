/**
 * LocationComparisonChart Component
 * Story 5.5: Location Breakdown Panel Multi-Location Support (Task 3)
 * Story 5.8: Dashboard Performance Optimization (Task 8)
 *
 * Horizontal bar chart comparing revenue across locations.
 * - AC#8: Visual comparison chart showing % of total revenue per location
 * - Uses Recharts for responsive visualization
 * - Clickable bars for location drill-down
 * - Story 5.8 AC#9: Animation optimizations (500ms, ease-out)
 */

import { useMemo } from 'react'
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  Cell,
  LabelList,
} from 'recharts'
import type { LocationMetrics } from '../../api/analytics'

/** Extended location data with computed rank and percentage */
interface RankedLocation extends LocationMetrics {
  rank: number
  revenue_pct: number
}

interface LocationComparisonChartProps {
  /** Array of locations with rank and revenue percentage */
  locations: RankedLocation[]
  /** Currently selected location ID for highlighting */
  selectedLocationId?: number | null
  /** Callback when a bar is clicked */
  onLocationClick?: (locationId: number) => void
}

// Color palette for bars
const COLORS = {
  primary: '#0ea5e9', // sky-500 for primary location
  default: '#60a5fa', // blue-400 for other locations
  selected: '#0284c7', // sky-600 for selected
  hover: '#38bdf8', // sky-400 for hover state
}

/**
 * Custom tooltip for the chart
 */
function CustomTooltip({
  active,
  payload,
}: {
  active?: boolean
  payload?: Array<{
    payload: RankedLocation
    value: number
  }>
}) {
  if (!active || !payload || payload.length === 0) {
    return null
  }

  const location = payload[0].payload

  // Format currency for Chilean locale
  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('es-CL', {
      style: 'currency',
      currency: 'CLP',
      minimumFractionDigits: 0,
    }).format(value)
  }

  const formatPercent = (value: number | null | undefined) => {
    if (value == null) return 'N/A'
    const sign = value >= 0 ? '+' : ''
    return `${sign}${value.toFixed(1)}%`
  }

  return (
    <div className="bg-white shadow-lg rounded-lg p-3 border border-gray-200">
      <p className="font-semibold text-gray-900 mb-1 flex items-center">
        #{location.rank} {location.name}
        {location.is_primary && (
          <span className="ml-2 text-xs px-1.5 py-0.5 bg-sky-100 text-sky-800 rounded-full">
            Principal
          </span>
        )}
      </p>
      <div className="space-y-1 text-sm text-gray-600">
        <p>
          <span className="font-medium">Ingresos:</span>{' '}
          {formatCurrency(location.revenue)}
        </p>
        <p>
          <span className="font-medium">Participación:</span>{' '}
          {location.revenue_pct.toFixed(1)}%
        </p>
        <p>
          <span className="font-medium">Crecimiento:</span>{' '}
          <span
            className={
              location.growth_pct == null
                ? 'text-gray-500'
                : location.growth_pct >= 0
                  ? 'text-green-600'
                  : 'text-red-600'
            }
          >
            {formatPercent(location.growth_pct)}
          </span>
        </p>
      </div>
    </div>
  )
}

/**
 * LocationComparisonChart displays a horizontal bar chart comparing
 * revenue percentage across all company locations.
 */
export function LocationComparisonChart({
  locations,
  selectedLocationId,
  onLocationClick,
}: LocationComparisonChartProps) {
  // Prepare chart data - sort by rank (which is already by revenue)
  const chartData = useMemo(() => {
    return locations.map((loc) => ({
      ...loc,
      // Add formatted name for display (truncate if too long)
      displayName:
        loc.name.length > 15 ? `${loc.name.substring(0, 15)}...` : loc.name,
    }))
  }, [locations])

  // Handle bar click
  const handleBarClick = (data: RankedLocation) => {
    if (onLocationClick) {
      onLocationClick(data.id)
    }
  }

  // Get bar color based on state
  const getBarColor = (location: RankedLocation) => {
    if (selectedLocationId === location.id) {
      return COLORS.selected
    }
    if (location.is_primary) {
      return COLORS.primary
    }
    return COLORS.default
  }

  // Don't render if no data
  if (!locations || locations.length === 0) {
    return null
  }

  // Calculate dynamic height based on number of locations
  const chartHeight = Math.max(200, locations.length * 50)

  return (
    <div className="bg-white rounded-lg p-4 shadow-sm">
      <h4 className="text-sm font-medium text-gray-700 mb-3 flex items-center">
        <svg
          className="w-4 h-4 mr-1.5 text-sky-500"
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"
          />
        </svg>
        Comparativa de Ingresos por Ubicación
      </h4>

      {/* Story 5.8 AC#10: chart-container class prevents accidental zoom on mobile touch */}
      <div className="chart-container">
        <ResponsiveContainer width="100%" height={chartHeight} debounce={1}>
          <BarChart
          data={chartData}
          layout="vertical"
          margin={{ top: 5, right: 40, left: 10, bottom: 5 }}
        >
          <XAxis
            type="number"
            domain={[0, 100]}
            tickFormatter={(value) => `${value}%`}
            fontSize={12}
            stroke="#6b7280"
          />
          <YAxis
            type="category"
            dataKey="displayName"
            width={100}
            fontSize={12}
            stroke="#6b7280"
            tickLine={false}
            axisLine={false}
          />
          <Tooltip content={<CustomTooltip />} cursor={{ fill: '#f3f4f6' }} />
          <Bar
            dataKey="revenue_pct"
            radius={[0, 4, 4, 0]}
            onClick={(_: unknown, index: number) => {
              handleBarClick(chartData[index])
            }}
            style={{ cursor: 'pointer' }}
            // Story 5.8 AC#9: Performance optimizations for smooth 60fps
            animationDuration={500}
            animationEasing="ease-out"
          >
            {chartData.map((entry) => (
              <Cell
                key={`cell-${entry.id}`}
                fill={getBarColor(entry)}
                className="transition-all duration-200 hover:opacity-80"
              />
            ))}
            <LabelList
              dataKey="revenue_pct"
              position="right"
              formatter={(value) => {
                if (typeof value === 'number') return `${value.toFixed(1)}%`
                if (typeof value === 'string') return `${value}%`
                return ''
              }}
              fontSize={11}
              fill="#374151"
            />
          </Bar>
        </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Legend */}
      <div className="flex items-center justify-center gap-4 mt-3 text-xs text-gray-500">
        <div className="flex items-center">
          <div
            className="w-3 h-3 rounded mr-1"
            style={{ backgroundColor: COLORS.primary }}
          />
          <span>Principal</span>
        </div>
        <div className="flex items-center">
          <div
            className="w-3 h-3 rounded mr-1"
            style={{ backgroundColor: COLORS.default }}
          />
          <span>Sucursal</span>
        </div>
        {selectedLocationId && (
          <div className="flex items-center">
            <div
              className="w-3 h-3 rounded mr-1 ring-2 ring-sky-300"
              style={{ backgroundColor: COLORS.selected }}
            />
            <span>Seleccionado</span>
          </div>
        )}
      </div>
    </div>
  )
}

export default LocationComparisonChart
