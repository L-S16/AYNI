/**
 * MonthSelector Component
 * Story 5.6: Hybrid Time Granularity Navigation (Task 6 - AC#7)
 *
 * Month dropdown for monthly view navigation.
 * - Spanish month names (Enero, Febrero, etc.)
 * - Highlights current month
 * - Marks months with/without data
 */

import { useMemo } from 'react'
import { ChevronDown } from 'lucide-react'

interface MonthSelectorProps {
  /** Currently selected month (1-12) */
  selectedMonth: number
  /** Callback when month is changed */
  onMonthChange: (month: number) => void
  /** Optional: Months that have data (others will be marked differently) */
  monthsWithData?: number[]
  /** Optional: Disable future months for current year */
  disableFuture?: boolean
  /** Optional: Current year for future month calculation */
  year?: number
  /** Optional class name for custom styling */
  className?: string
}

/** Spanish month names */
const SPANISH_MONTHS = [
  'Enero', 'Febrero', 'Marzo', 'Abril',
  'Mayo', 'Junio', 'Julio', 'Agosto',
  'Septiembre', 'Octubre', 'Noviembre', 'Diciembre',
]

/** Spanish month abbreviations */
const SPANISH_MONTHS_SHORT = [
  'Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun',
  'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic',
]

interface MonthOption {
  value: number
  label: string
  hasData: boolean
  disabled: boolean
}

export function MonthSelector({
  selectedMonth,
  onMonthChange,
  monthsWithData,
  disableFuture = false,
  year,
  className = '',
}: MonthSelectorProps) {
  // Generate month options
  const monthOptions = useMemo((): MonthOption[] => {
    const now = new Date()
    const currentYear = now.getFullYear()
    const currentMonth = now.getMonth() + 1

    return SPANISH_MONTHS.map((label, index) => {
      const monthNum = index + 1
      const hasData = monthsWithData ? monthsWithData.includes(monthNum) : true

      // Disable future months if option enabled and viewing current year
      const isFuture = disableFuture && year === currentYear && monthNum > currentMonth

      return {
        value: monthNum,
        label,
        hasData,
        disabled: isFuture,
      }
    })
  }, [monthsWithData, disableFuture, year])

  return (
    <div className={`inline-flex items-center space-x-2 ${className}`}>
      <label
        htmlFor="month-selector"
        className="text-sm font-medium text-gray-700"
      >
        Mes:
      </label>
      <div className="relative">
        <select
          id="month-selector"
          value={selectedMonth}
          onChange={(e) => onMonthChange(parseInt(e.target.value, 10))}
          className="appearance-none block w-36 pl-3 pr-8 py-2 border border-gray-300 rounded-md shadow-sm text-sm bg-white focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-sky-500 cursor-pointer"
          aria-label="Seleccionar mes"
        >
          {monthOptions.map((option) => (
            <option
              key={option.value}
              value={option.value}
              disabled={option.disabled}
            >
              {option.label}
              {!option.hasData && ' (Sin datos)'}
              {option.disabled && ' (Futuro)'}
            </option>
          ))}
        </select>
        <div className="pointer-events-none absolute inset-y-0 right-0 flex items-center pr-2">
          <ChevronDown className="h-4 w-4 text-gray-400" aria-hidden="true" />
        </div>
      </div>
    </div>
  )
}

/**
 * Compact variant of MonthSelector for use in navigation bar
 */
interface MonthSelectorCompactProps {
  selectedMonth: number
  onMonthChange: (month: number) => void
  monthsWithData?: number[]
  disableFuture?: boolean
  year?: number
  className?: string
}

export function MonthSelectorCompact({
  selectedMonth,
  onMonthChange,
  monthsWithData,
  disableFuture = false,
  year,
  className = '',
}: MonthSelectorCompactProps) {
  // Generate month options
  const monthOptions = useMemo((): MonthOption[] => {
    const now = new Date()
    const currentYear = now.getFullYear()
    const currentMonth = now.getMonth() + 1

    return SPANISH_MONTHS_SHORT.map((_, index) => {
      const monthNum = index + 1
      const hasData = monthsWithData ? monthsWithData.includes(monthNum) : true
      const isFuture = disableFuture && year === currentYear && monthNum > currentMonth

      return {
        value: monthNum,
        label: SPANISH_MONTHS[index],
        hasData,
        disabled: isFuture,
      }
    })
  }, [monthsWithData, disableFuture, year])

  return (
    <div className={`relative inline-block ${className}`}>
      <select
        value={selectedMonth}
        onChange={(e) => onMonthChange(parseInt(e.target.value, 10))}
        className="appearance-none block w-32 pl-3 pr-7 py-1.5 border border-gray-300 rounded-md shadow-sm text-sm bg-white focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-sky-500 cursor-pointer"
        aria-label="Seleccionar mes"
      >
        {monthOptions.map((option) => (
          <option
            key={option.value}
            value={option.value}
            disabled={option.disabled}
          >
            {option.label}
            {!option.hasData && ' ∅'}
          </option>
        ))}
      </select>
      <div className="pointer-events-none absolute inset-y-0 right-0 flex items-center pr-2">
        <ChevronDown className="h-3 w-3 text-gray-400" aria-hidden="true" />
      </div>
    </div>
  )
}

// Utilities moved to ../../utils/dashboardUtils
// Import from there: getSpanishMonthName, getSpanishMonthNameShort, SPANISH_MONTHS, SPANISH_MONTHS_SHORT
