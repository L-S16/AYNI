/**
 * useDashboardNavigation Hook
 * Story 5.6: Hybrid Time Granularity Navigation (Tasks 7, 8 - AC#8, AC#9, AC#10)
 *
 * Centralized hook for dashboard navigation with:
 * - URL state management (AC#9)
 * - Context preservation (AC#8)
 * - Keyboard shortcuts (AC#10)
 */

import { useCallback, useEffect, useMemo } from 'react'
import { useSearchParams } from 'react-router-dom'
import type { TimeView } from '../components/dashboard/TimeNavigationTabs'
import type { QuickAction } from '../components/dashboard/QuickActionsMenu'
import {
  calculatePreviousPeriod,
  calculateNextPeriod,
  canNavigateToNext,
  getSpanishMonthName,
} from '../utils/dashboardUtils'

interface UseDashboardNavigationOptions {
  /** Default year if not in URL */
  defaultYear?: number
  /** Default month if not in URL */
  defaultMonth?: number
  /** Enable keyboard navigation */
  enableKeyboardNav?: boolean
}

interface DashboardNavigationState {
  /** Current view type */
  view: TimeView | null
  /** Selected year */
  year: number
  /** Selected month (1-12) */
  month: number
  /** Selected day (1-31), if in daily view */
  day: number | null
  /** Selected location ID */
  locationId: number | null
  /** Company ID from URL */
  companyId: number | null
  /** Spanish month name for display */
  monthName: string
}

interface DashboardNavigationActions {
  /** Navigate to annual view */
  navigateToAnnual: (year?: number) => void
  /** Navigate to monthly view */
  navigateToMonthly: (year: number, month: number) => void
  /** Navigate to daily view */
  navigateToDaily: (year: number, month: number, day: number) => void
  /** Navigate to previous period */
  navigateToPrevious: () => void
  /** Navigate to next period */
  navigateToNext: () => void
  /** Navigate up one level (daily→monthly→annual→company) */
  navigateUp: () => void
  /** Navigate to company dashboard (clear view params) */
  navigateToCompany: () => void
  /** Change year in current view */
  changeYear: (year: number) => void
  /** Change month in monthly view */
  changeMonth: (month: number) => void
  /** Handle quick action selection */
  handleQuickAction: (action: QuickAction, target: { year: number; month?: number; day?: number }) => void
  /** Set location filter */
  setLocationFilter: (locationId: number | null) => void
  /** Check if can navigate to next period */
  canGoNext: boolean
}

export function useDashboardNavigation(
  options: UseDashboardNavigationOptions = {}
): [DashboardNavigationState, DashboardNavigationActions] {
  const {
    defaultYear = new Date().getFullYear(),
    defaultMonth = new Date().getMonth() + 1,
    enableKeyboardNav = true,
  } = options

  const [searchParams, setSearchParams] = useSearchParams()

  // Parse URL state
  const state = useMemo((): DashboardNavigationState => {
    const viewParam = searchParams.get('view') as TimeView | null
    const yearParam = searchParams.get('year')
    const monthParam = searchParams.get('month')
    const dayParam = searchParams.get('day')
    const locationIdParam = searchParams.get('location_id')
    const companyIdParam = searchParams.get('company_id')

    const year = yearParam ? parseInt(yearParam, 10) : defaultYear
    const month = monthParam ? parseInt(monthParam, 10) : defaultMonth
    const day = dayParam ? parseInt(dayParam, 10) : null
    const locationId = locationIdParam ? parseInt(locationIdParam, 10) : null
    const companyId = companyIdParam ? parseInt(companyIdParam, 10) : null

    return {
      view: viewParam,
      year,
      month,
      day,
      locationId,
      companyId,
      monthName: getSpanishMonthName(month),
    }
  }, [searchParams, defaultYear, defaultMonth])

  // Calculate if can navigate to next period
  const canGoNext = useMemo(() => {
    if (!state.view || state.view === 'annual') {
      return canNavigateToNext('annual', state.year)
    }
    return canNavigateToNext('monthly', state.year, state.month)
  }, [state.view, state.year, state.month])

  // Navigation functions
  const navigateToAnnual = useCallback((year?: number) => {
    const params = new URLSearchParams(searchParams)
    params.set('view', 'annual')
    params.set('year', String(year ?? state.year))
    params.delete('month')
    params.delete('day')
    setSearchParams(params)
  }, [searchParams, setSearchParams, state.year])

  const navigateToMonthly = useCallback((year: number, month: number) => {
    const params = new URLSearchParams(searchParams)
    params.set('view', 'monthly')
    params.set('year', String(year))
    params.set('month', String(month))
    params.delete('day')
    setSearchParams(params)
  }, [searchParams, setSearchParams])

  const navigateToDaily = useCallback((year: number, month: number, day: number) => {
    const params = new URLSearchParams(searchParams)
    params.set('view', 'daily')
    params.set('year', String(year))
    params.set('month', String(month))
    params.set('day', String(day))
    setSearchParams(params)
  }, [searchParams, setSearchParams])

  const navigateToPrevious = useCallback(() => {
    if (!state.view) return

    if (state.view === 'annual') {
      navigateToAnnual(state.year - 1)
    } else if (state.view === 'monthly') {
      const { year, month } = calculatePreviousPeriod('monthly', state.year, state.month)
      navigateToMonthly(year, month!)
    }
    // Daily view: previous day navigation (future enhancement)
  }, [state.view, state.year, state.month, navigateToAnnual, navigateToMonthly])

  const navigateToNext = useCallback(() => {
    if (!state.view || !canGoNext) return

    if (state.view === 'annual') {
      navigateToAnnual(state.year + 1)
    } else if (state.view === 'monthly') {
      const { year, month } = calculateNextPeriod('monthly', state.year, state.month)
      navigateToMonthly(year, month!)
    }
    // Daily view: next day navigation (future enhancement)
  }, [state.view, state.year, state.month, canGoNext, navigateToAnnual, navigateToMonthly])

  const navigateUp = useCallback(() => {
    if (state.view === 'daily') {
      navigateToMonthly(state.year, state.month)
    } else if (state.view === 'monthly') {
      navigateToAnnual(state.year)
    } else {
      // Annual or no view - go to company dashboard
      const params = new URLSearchParams(searchParams)
      params.delete('view')
      params.delete('year')
      params.delete('month')
      params.delete('day')
      setSearchParams(params)
    }
  }, [state.view, state.year, state.month, searchParams, setSearchParams, navigateToAnnual, navigateToMonthly])

  const navigateToCompany = useCallback(() => {
    const params = new URLSearchParams(searchParams)
    params.delete('view')
    params.delete('year')
    params.delete('month')
    params.delete('day')
    params.delete('location_id')
    setSearchParams(params)
  }, [searchParams, setSearchParams])

  const changeYear = useCallback((year: number) => {
    const params = new URLSearchParams(searchParams)
    params.set('year', String(year))
    setSearchParams(params)
  }, [searchParams, setSearchParams])

  const changeMonth = useCallback((month: number) => {
    const params = new URLSearchParams(searchParams)
    params.set('month', String(month))
    setSearchParams(params)
  }, [searchParams, setSearchParams])

  const handleQuickAction = useCallback((
    action: QuickAction,
    target: { year: number; month?: number; day?: number }
  ) => {
    switch (action) {
      case 'today':
        if (target.day) {
          navigateToDaily(target.year, target.month!, target.day)
        }
        break
      case 'this_month':
        if (target.month) {
          navigateToMonthly(target.year, target.month)
        }
        break
      case 'this_year':
        navigateToAnnual(target.year)
        break
      case 'last_30_days':
        // Placeholder - future feature
        break
    }
  }, [navigateToAnnual, navigateToMonthly, navigateToDaily])

  const setLocationFilter = useCallback((locationId: number | null) => {
    const params = new URLSearchParams(searchParams)
    if (locationId) {
      params.set('location_id', String(locationId))
    } else {
      params.delete('location_id')
    }
    setSearchParams(params)
  }, [searchParams, setSearchParams])

  // Keyboard navigation (AC#10)
  useEffect(() => {
    if (!enableKeyboardNav) return

    const handleKeyDown = (e: KeyboardEvent) => {
      // Don't trigger if user is typing in an input
      const target = e.target as HTMLElement
      if (
        target.tagName === 'INPUT' ||
        target.tagName === 'TEXTAREA' ||
        target.tagName === 'SELECT' ||
        target.isContentEditable
      ) {
        return
      }

      // Only handle keyboard navigation when in a dashboard view
      if (!state.view) return

      switch (e.key) {
        case 'ArrowLeft':
          e.preventDefault()
          navigateToPrevious()
          break
        case 'ArrowRight':
          e.preventDefault()
          if (canGoNext) {
            navigateToNext()
          }
          break
        case 'Escape':
          e.preventDefault()
          navigateUp()
          break
      }
    }

    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [enableKeyboardNav, state.view, navigateToPrevious, navigateToNext, navigateUp, canGoNext])

  const actions: DashboardNavigationActions = {
    navigateToAnnual,
    navigateToMonthly,
    navigateToDaily,
    navigateToPrevious,
    navigateToNext,
    navigateUp,
    navigateToCompany,
    changeYear,
    changeMonth,
    handleQuickAction,
    setLocationFilter,
    canGoNext,
  }

  return [state, actions]
}
