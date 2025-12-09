/**
 * PeriodNavigationArrows Component
 * Story 5.6: Hybrid Time Granularity Navigation (Task 3 - AC#4)
 *
 * Previous/Next period navigation arrows for annual and monthly views.
 * - Shows period labels (e.g., "◀ Nov" / "Ene ▶")
 * - Disables right arrow if period is in the future
 * - Integrates with URL state management
 */

import { useMemo } from 'react'
import { ChevronLeft, ChevronRight } from 'lucide-react'
import { canNavigateToNext, type PeriodView } from '../../utils/dashboardUtils'

interface PeriodNavigationArrowsProps {
  /** Current view type */
  view: PeriodView
  /** Current year */
  year: number
  /** Current month (1-12), only used for monthly view */
  month?: number
  /** Callback when previous period is clicked */
  onPrevious: () => void
  /** Callback when next period is clicked */
  onNext: () => void
  /** Optional: explicitly set if can navigate to next period */
  canGoNext?: boolean
  /** Optional class name for custom styling */
  className?: string
}

/** Spanish month abbreviations for navigation arrows */
const SPANISH_MONTHS_SHORT = [
  'Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun',
  'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic',
]

/** Get previous period info based on current view */
function getPreviousPeriod(view: PeriodView, year: number, month?: number) {
  if (view === 'annual') {
    return { label: String(year - 1) }
  }
  // Monthly view
  if (month === 1) {
    return { label: SPANISH_MONTHS_SHORT[11] } // December of previous year
  }
  return { label: SPANISH_MONTHS_SHORT[month! - 2] }
}

/** Get next period info based on current view */
function getNextPeriod(view: PeriodView, year: number, month?: number) {
  if (view === 'annual') {
    return { label: String(year + 1) }
  }
  // Monthly view
  if (month === 12) {
    return { label: SPANISH_MONTHS_SHORT[0] } // January of next year
  }
  return { label: SPANISH_MONTHS_SHORT[month!] }
}

// canNavigateToNext imported from utils/dashboardUtils

export function PeriodNavigationArrows({
  view,
  year,
  month,
  onPrevious,
  onNext,
  canGoNext: canGoNextProp,
  className = '',
}: PeriodNavigationArrowsProps) {
  const previousPeriod = useMemo(
    () => getPreviousPeriod(view, year, month),
    [view, year, month]
  )

  const nextPeriod = useMemo(
    () => getNextPeriod(view, year, month),
    [view, year, month]
  )

  // Use prop if provided, otherwise calculate
  const canNavigateNext = canGoNextProp ?? canNavigateToNext(view, year, month)

  return (
    <div className={`inline-flex items-center space-x-1 ${className}`} role="navigation" aria-label="Navegación de período">
      {/* Previous Period Button */}
      <button
        onClick={onPrevious}
        className="inline-flex items-center px-3 py-1.5 text-sm font-medium text-gray-600 bg-white border border-gray-300 rounded-md hover:bg-gray-50 hover:text-gray-900 transition-colors focus:outline-none focus:ring-2 focus:ring-sky-500 focus:ring-offset-1"
        type="button"
        aria-label={`Ir al período anterior: ${previousPeriod.label}`}
      >
        <ChevronLeft className="w-4 h-4 mr-1" aria-hidden="true" />
        <span>{previousPeriod.label}</span>
      </button>

      {/* Next Period Button */}
      <button
        onClick={onNext}
        disabled={!canNavigateNext}
        className={`inline-flex items-center px-3 py-1.5 text-sm font-medium border rounded-md transition-colors focus:outline-none focus:ring-2 focus:ring-sky-500 focus:ring-offset-1 ${
          canNavigateNext
            ? 'text-gray-600 bg-white border-gray-300 hover:bg-gray-50 hover:text-gray-900'
            : 'text-gray-400 bg-gray-100 border-gray-200 cursor-not-allowed'
        }`}
        type="button"
        aria-label={
          canNavigateNext
            ? `Ir al período siguiente: ${nextPeriod.label}`
            : 'No se puede navegar al futuro'
        }
        aria-disabled={!canNavigateNext}
      >
        <span>{nextPeriod.label}</span>
        <ChevronRight className="w-4 h-4 ml-1" aria-hidden="true" />
      </button>
    </div>
  )
}

// Utilities moved to ../../utils/dashboardUtils
// Import from there: calculatePreviousPeriod, calculateNextPeriod, canNavigateToNext
