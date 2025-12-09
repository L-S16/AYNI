/**
 * DashboardNavigationBar Component
 * Story 5.6: Hybrid Time Granularity Navigation (Task 9)
 *
 * Combines all navigation elements into a cohesive navigation bar:
 * - Breadcrumb navigation
 * - Time view tabs (Annual/Monthly/Daily)
 * - Period navigation arrows
 * - Quick actions menu
 * - Year and Month selectors
 *
 * Layout:
 * ┌─────────────────────────────────────────────────────────────────┐
 * │  Dashboard > 2025 > Diciembre          [◀ Nov] [Ene ▶]  [⚡]    │
 * │  ─────────────────────────────────────────────────────────────  │
 * │  [ Anual ]  [ Mensual ]  [ Diario ]         ▼ 2025  ▼ Diciembre │
 * └─────────────────────────────────────────────────────────────────┘
 */

import { DashboardBreadcrumb } from './DashboardBreadcrumb'
import { TimeNavigationTabs, type TimeView } from './TimeNavigationTabs'
import { PeriodNavigationArrows } from './PeriodNavigationArrows'
import { QuickActionsMenu, type QuickAction } from './QuickActionsMenu'
import { YearSelectorCompact } from './YearSelector'
import { MonthSelectorCompact } from './MonthSelector'

interface DashboardNavigationBarProps {
  /** Company name for breadcrumb */
  companyName: string
  /** Current view type */
  view: TimeView | null
  /** Current year */
  year: number
  /** Current month (1-12) */
  month: number
  /** Spanish month name */
  monthName: string
  /** Current day (optional) */
  day?: number | null
  /** Selected location name */
  locationName?: string | null
  /** Can navigate to next period */
  canGoNext: boolean
  /** View change handler */
  onViewChange: (view: TimeView) => void
  /** Navigate to previous period */
  onPrevious: () => void
  /** Navigate to next period */
  onNext: () => void
  /** Navigate to company view */
  onCompanyClick: () => void
  /** Navigate to annual view */
  onYearClick: () => void
  /** Navigate to monthly view */
  onMonthClick?: () => void
  /** Quick action handler */
  onQuickAction: (action: QuickAction, target: { year: number; month?: number; day?: number }) => void
  /** Year change handler */
  onYearChange: (year: number) => void
  /** Month change handler */
  onMonthChange: (month: number) => void
  /** Optional: Years with data */
  yearsWithData?: number[]
  /** Optional: Months with data */
  monthsWithData?: number[]
  /** Optional class name */
  className?: string
}

export function DashboardNavigationBar({
  companyName,
  view,
  year,
  month,
  monthName,
  day,
  locationName,
  canGoNext,
  onViewChange,
  onPrevious,
  onNext,
  onCompanyClick,
  onYearClick,
  onMonthClick,
  onQuickAction,
  onYearChange,
  onMonthChange,
  yearsWithData,
  monthsWithData,
  className = '',
}: DashboardNavigationBarProps) {
  // Only show navigation bar when in a dashboard view
  if (!view) return null

  return (
    <div className={`bg-white rounded-lg shadow-sm border border-gray-200 mb-6 ${className}`}>
      {/* Top Row: Breadcrumb, Period Arrows, Quick Actions */}
      <div className="px-4 py-3 border-b border-gray-100">
        <div className="flex items-center justify-between flex-wrap gap-2">
          {/* Breadcrumb - Left */}
          <DashboardBreadcrumb
            companyName={companyName}
            locationName={locationName}
            year={year}
            monthName={view === 'monthly' || view === 'daily' ? monthName : undefined}
            day={view === 'daily' ? day : undefined}
            view={view}
            onCompanyClick={onCompanyClick}
            onYearClick={view === 'monthly' || view === 'daily' ? onYearClick : undefined}
            onMonthClick={view === 'daily' ? onMonthClick : undefined}
          />

          {/* Right side: Period arrows + Quick actions */}
          <div className="flex items-center space-x-2">
            {/* Period Navigation Arrows */}
            <PeriodNavigationArrows
              view={view === 'daily' ? 'monthly' : view}
              year={year}
              month={view === 'monthly' || view === 'daily' ? month : undefined}
              onPrevious={onPrevious}
              onNext={onNext}
              canGoNext={canGoNext}
            />

            {/* Quick Actions Menu */}
            <QuickActionsMenu
              onActionSelect={onQuickAction}
              disabledActions={['last_30_days', 'today']} // today disabled until daily view implemented
            />
          </div>
        </div>
      </div>

      {/* Bottom Row: Time Tabs + Selectors */}
      <div className="px-4 py-3">
        <div className="flex items-center justify-between flex-wrap gap-3">
          {/* Time Navigation Tabs - Left */}
          <TimeNavigationTabs
            activeView={view}
            onViewChange={onViewChange}
            disabledViews={['daily']} // Daily view disabled until implemented
          />

          {/* Selectors - Right */}
          <div className="flex items-center space-x-3">
            {/* Year Selector - always visible */}
            <YearSelectorCompact
              selectedYear={year}
              onYearChange={onYearChange}
              yearsWithData={yearsWithData}
            />

            {/* Month Selector - only in monthly/daily view */}
            {(view === 'monthly' || view === 'daily') && (
              <MonthSelectorCompact
                selectedMonth={month}
                onMonthChange={onMonthChange}
                monthsWithData={monthsWithData}
                disableFuture={true}
                year={year}
              />
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
