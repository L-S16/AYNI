/**
 * YearSelector Component
 * Story 5.6: Hybrid Time Granularity Navigation (Task 5 - AC#6)
 *
 * Standalone year dropdown for selecting which year to view.
 * - Shows available years (company's data years)
 * - Highlights current year
 * - Marks years without data as "Sin datos"
 */

import { useMemo } from 'react'
import { ChevronDown } from 'lucide-react'

interface YearSelectorProps {
  /** Currently selected year */
  selectedYear: number
  /** Callback when year is changed */
  onYearChange: (year: number) => void
  /** Optional: Years that have data (others will be marked as "Sin datos") */
  yearsWithData?: number[]
  /** Optional: Custom list of available years */
  availableYears?: number[]
  /** Optional: How many years back to show (default: 3) */
  yearRange?: number
  /** Optional class name for custom styling */
  className?: string
}

/** Generate list of available years */
function generateYearList(yearRange: number, currentYear: number): number[] {
  return Array.from({ length: yearRange }, (_, i) => currentYear - i)
}

export function YearSelector({
  selectedYear,
  onYearChange,
  yearsWithData,
  availableYears,
  yearRange = 3,
  className = '',
}: YearSelectorProps) {
  // Calculate available years
  const years = useMemo(() => {
    if (availableYears && availableYears.length > 0) {
      return availableYears.sort((a, b) => b - a)
    }
    const currentYear = new Date().getFullYear()
    return generateYearList(yearRange, currentYear)
  }, [availableYears, yearRange])

  // Check if a year has data
  const hasData = (year: number): boolean => {
    if (!yearsWithData) return true // Assume all have data if not provided
    return yearsWithData.includes(year)
  }

  return (
    <div className={`inline-flex items-center space-x-2 ${className}`}>
      <label
        htmlFor="year-selector"
        className="text-sm font-medium text-gray-700"
      >
        Año:
      </label>
      <div className="relative">
        <select
          id="year-selector"
          value={selectedYear}
          onChange={(e) => onYearChange(parseInt(e.target.value, 10))}
          className="appearance-none block w-28 pl-3 pr-8 py-2 border border-gray-300 rounded-md shadow-sm text-sm bg-white focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-sky-500 cursor-pointer"
          aria-label="Seleccionar año"
        >
          {years.map((year) => {
            const yearHasData = hasData(year)
            return (
              <option key={year} value={year}>
                {year}
                {!yearHasData && ' (Sin datos)'}
              </option>
            )
          })}
        </select>
        <div className="pointer-events-none absolute inset-y-0 right-0 flex items-center pr-2">
          <ChevronDown className="h-4 w-4 text-gray-400" aria-hidden="true" />
        </div>
      </div>
    </div>
  )
}

/**
 * Compact variant of YearSelector for use in navigation bar
 */
interface YearSelectorCompactProps {
  selectedYear: number
  onYearChange: (year: number) => void
  yearsWithData?: number[]
  availableYears?: number[]
  yearRange?: number
  className?: string
}

export function YearSelectorCompact({
  selectedYear,
  onYearChange,
  yearsWithData,
  availableYears,
  yearRange = 3,
  className = '',
}: YearSelectorCompactProps) {
  // Calculate available years
  const years = useMemo(() => {
    if (availableYears && availableYears.length > 0) {
      return availableYears.sort((a, b) => b - a)
    }
    const currentYear = new Date().getFullYear()
    return generateYearList(yearRange, currentYear)
  }, [availableYears, yearRange])

  // Check if a year has data
  const hasData = (year: number): boolean => {
    if (!yearsWithData) return true
    return yearsWithData.includes(year)
  }

  return (
    <div className={`relative inline-block ${className}`}>
      <select
        value={selectedYear}
        onChange={(e) => onYearChange(parseInt(e.target.value, 10))}
        className="appearance-none block w-24 pl-3 pr-7 py-1.5 border border-gray-300 rounded-md shadow-sm text-sm bg-white focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-sky-500 cursor-pointer"
        aria-label="Seleccionar año"
      >
        {years.map((year) => {
          const yearHasData = hasData(year)
          return (
            <option key={year} value={year}>
              {year}
              {!yearHasData && ' ∅'}
            </option>
          )
        })}
      </select>
      <div className="pointer-events-none absolute inset-y-0 right-0 flex items-center pr-2">
        <ChevronDown className="h-3 w-3 text-gray-400" aria-hidden="true" />
      </div>
    </div>
  )
}
