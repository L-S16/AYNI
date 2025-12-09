/**
 * EmptyPeriod Component
 * Story 5.7: Dashboard Empty States & Error Handling (Task 3)
 *
 * Empty state for periods without transaction data.
 * Displays a friendly message and navigation hints.
 *
 * AC#3: Period Without Data
 * AC#6: Partial Data Display (for months without data)
 * AC#10: Accessibility
 */

export type PeriodType = 'year' | 'month' | 'day'

export interface EmptyPeriodProps {
  /** Type of period (year, month, day) */
  periodType: PeriodType
  /** Label for the period (e.g., "Diciembre 2025", "2025") */
  periodLabel: string
  /** Callback when user wants to navigate to another period */
  onNavigateOther?: () => void
  /** Custom class name for container */
  className?: string
}

/**
 * Period type labels in Spanish
 */
const periodTypeLabels: Record<PeriodType, string> = {
  year: 'año',
  month: 'mes',
  day: 'día',
}

/**
 * EmptyPeriod displays a message when a specific period has no data.
 * Provides navigation hints to other periods.
 */
export function EmptyPeriod({
  periodType,
  periodLabel,
  onNavigateOther,
  className = '',
}: EmptyPeriodProps) {
  return (
    <div
      className={`bg-gray-50 border border-gray-200 rounded-lg p-8 text-center ${className}`}
      role="region"
      aria-labelledby="empty-period-title"
      aria-live="polite"
    >
      {/* Empty chart placeholder illustration (AC#3) */}
      <div className="mb-4" aria-hidden="true">
        <svg
          className="w-16 h-16 mx-auto text-gray-300"
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
        >
          {/* Empty chart bars */}
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={1.5}
            d="M3 13h2v8H3v-8zM9 9h2v12H9V9zM15 5h2v16h-2V5zM21 1h0"
          />
          {/* Dashed line indicating missing data */}
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={1.5}
            strokeDasharray="4 4"
            d="M3 21h18"
          />
        </svg>
      </div>

      {/* Message (AC#3) */}
      <h3
        id="empty-period-title"
        className="text-lg font-semibold text-gray-700 mb-2"
      >
        Sin datos para este período
      </h3>

      {/* Period label */}
      <p className="text-gray-500 mb-4">
        No hay transacciones registradas para{' '}
        <span className="font-medium text-gray-700">{periodLabel}</span>
      </p>

      {/* Suggestion (AC#3) */}
      <p className="text-sm text-gray-500 mb-4">
        Prueba otro período o sube más datos para ver información aquí.
      </p>

      {/* Navigation hint */}
      {onNavigateOther && (
        <button
          onClick={onNavigateOther}
          className="inline-flex items-center px-4 py-2 text-sky-600 font-medium rounded-lg border border-sky-200 bg-white hover:bg-sky-50 transition-colors focus:outline-none focus:ring-2 focus:ring-sky-500 focus:ring-offset-2"
          aria-label={`Ver otro ${periodTypeLabels[periodType]}`}
        >
          <svg
            className="w-4 h-4 mr-2"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            aria-hidden="true"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z"
            />
          </svg>
          Cambiar período
        </button>
      )}
    </div>
  )
}

/**
 * Compact variant for use within cards/grids
 */
export function EmptyPeriodCompact({
  periodLabel,
  className = '',
}: Pick<EmptyPeriodProps, 'periodLabel' | 'className'>) {
  return (
    <div
      className={`bg-gray-50 rounded-lg p-4 text-center border-2 border-dashed border-gray-200 ${className}`}
      role="status"
      aria-label={`Sin datos para ${periodLabel}`}
    >
      <svg
        className="w-8 h-8 mx-auto text-gray-300 mb-2"
        fill="none"
        viewBox="0 0 24 24"
        stroke="currentColor"
        aria-hidden="true"
      >
        <path
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth={1.5}
          d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"
        />
      </svg>
      <p className="text-sm text-gray-400">Sin datos</p>
    </div>
  )
}

export default EmptyPeriod
