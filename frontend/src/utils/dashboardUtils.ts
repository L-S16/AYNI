/**
 * Dashboard Utility Functions
 * Story 5.6: Hybrid Time Granularity Navigation
 *
 * Shared utility functions for dashboard components.
 * Extracted to separate file to support React Fast Refresh.
 */

/**
 * Spanish month names (full)
 */
export const SPANISH_MONTHS = [
  'Enero',
  'Febrero',
  'Marzo',
  'Abril',
  'Mayo',
  'Junio',
  'Julio',
  'Agosto',
  'Septiembre',
  'Octubre',
  'Noviembre',
  'Diciembre',
]

/**
 * Spanish month names (abbreviated)
 */
export const SPANISH_MONTHS_SHORT = [
  'Ene',
  'Feb',
  'Mar',
  'Abr',
  'May',
  'Jun',
  'Jul',
  'Ago',
  'Sep',
  'Oct',
  'Nov',
  'Dic',
]

/**
 * Get Spanish month name (full)
 * @param month - Month number (1-12)
 */
export function getSpanishMonthName(month: number): string {
  return SPANISH_MONTHS[month - 1] || ''
}

/**
 * Get Spanish month name (abbreviated)
 * @param month - Month number (1-12)
 */
export function getSpanishMonthNameShort(month: number): string {
  return SPANISH_MONTHS_SHORT[month - 1] || ''
}

/**
 * Period view type
 */
export type PeriodView = 'annual' | 'monthly'

/**
 * Calculate the previous period given current view and date
 */
export function calculatePreviousPeriod(
  view: PeriodView,
  year: number,
  month?: number
): { year: number; month: number | undefined } {
  if (view === 'annual') {
    return { year: year - 1, month: undefined }
  }
  // Monthly view
  if (month === 1) {
    return { year: year - 1, month: 12 }
  }
  return { year, month: month! - 1 }
}

/**
 * Calculate the next period given current view and date
 */
export function calculateNextPeriod(
  view: PeriodView,
  year: number,
  month?: number
): { year: number; month: number | undefined } {
  if (view === 'annual') {
    return { year: year + 1, month: undefined }
  }
  // Monthly view
  if (month === 12) {
    return { year: year + 1, month: 1 }
  }
  return { year, month: month! + 1 }
}

/**
 * Check if navigation to next period is allowed (can't go beyond current date)
 */
export function canNavigateToNext(
  view: PeriodView,
  year: number,
  month?: number
): boolean {
  const now = new Date()
  const currentYear = now.getFullYear()
  const currentMonth = now.getMonth() + 1

  if (view === 'annual') {
    return year < currentYear
  }
  // Monthly view
  if (year < currentYear) return true
  if (year === currentYear && month && month < currentMonth) return true
  return false
}
