/**
 * DashboardBreadcrumb Component
 * Story 3.6: Multi-Location Dashboard View Toggle (Task 5 - AC#2, AC#5)
 * Story 5.2: Annual Dashboard Frontend UI (Task 6)
 * Story 5.6: Hybrid Time Granularity Navigation (Task 2 - AC#3, AC#8)
 *
 * Displays breadcrumb navigation with company, year, month, and location context.
 * - Company-level view: "Dashboard"
 * - Annual view: "Dashboard > 2024"
 * - Monthly view: "Dashboard > 2024 > Enero"
 * - Daily view: "Dashboard > 2024 > Enero > 15"
 * - Location-filtered view: Shows location name in context
 *
 * AC#3: Clicking segments navigates to appropriate view
 * AC#8: Context preservation for drill-up navigation
 */

export interface DashboardBreadcrumbProps {
  companyName: string
  locationName?: string | null
  /** Year for annual/monthly view (Story 5.2) */
  year?: number | null
  /** Month name for monthly view (Story 5.2) */
  monthName?: string | null
  /** Day number for daily view (Story 5.6) */
  day?: number | null
  /** View type for proper navigation (Story 5.2, 5.6) */
  view?: 'company' | 'annual' | 'monthly' | 'daily' | 'location'
  onCompanyClick: () => void
  /** Handler for year click (Story 5.2) */
  onYearClick?: () => void
  /** Handler for month click (Story 5.6) - navigates to monthly view */
  onMonthClick?: () => void
}

export function DashboardBreadcrumb({
  companyName,
  locationName,
  year,
  monthName,
  day,
  view = 'company',
  onCompanyClick,
  onYearClick,
  onMonthClick,
}: DashboardBreadcrumbProps) {
  // Story 5.6: Determine clickability for each segment
  // Dashboard is clickable when not at company/annual root level
  const isDashboardClickable = view !== 'company' && view !== 'annual'

  // Year is shown in annual, monthly, and daily views
  const showYear = year && (view === 'annual' || view === 'monthly' || view === 'daily')
  // Year is clickable when in monthly or daily view (to go back to annual)
  const isYearClickable = (view === 'monthly' || view === 'daily') && onYearClick

  // Month is shown in monthly and daily views
  const showMonth = monthName && (view === 'monthly' || view === 'daily')
  // Month is clickable when in daily view (to go back to monthly)
  const isMonthClickable = view === 'daily' && onMonthClick

  // Day is shown only in daily view (current segment, not clickable)
  const showDay = day && view === 'daily'

  return (
    <nav className="mb-4" aria-label="Breadcrumb">
      <ol className="flex items-center space-x-2 text-sm flex-wrap">
        {/* Dashboard - always shown */}
        <li>
          <button
            onClick={onCompanyClick}
            className={`${
              isDashboardClickable
                ? 'text-sky-600 hover:text-sky-700 hover:underline'
                : 'text-gray-900 font-medium cursor-default'
            } transition-colors focus:outline-none focus:ring-2 focus:ring-sky-500 focus:ring-offset-1 rounded`}
            type="button"
            aria-current={!isDashboardClickable ? 'page' : undefined}
          >
            Dashboard
          </button>
        </li>

        {/* Year (Story 5.2, 5.6 - Annual/Monthly/Daily View) */}
        {showYear && (
          <>
            <BreadcrumbSeparator />
            <li>
              {isYearClickable ? (
                <button
                  onClick={onYearClick}
                  className="text-sky-600 hover:text-sky-700 hover:underline transition-colors focus:outline-none focus:ring-2 focus:ring-sky-500 focus:ring-offset-1 rounded"
                  type="button"
                  aria-label={`Ver año ${year}`}
                >
                  {year}
                </button>
              ) : (
                <span
                  className="text-gray-900 font-medium"
                  aria-current={view === 'annual' ? 'page' : undefined}
                >
                  {year}
                </span>
              )}
            </li>
          </>
        )}

        {/* Month (Story 5.6 - Monthly/Daily View) */}
        {showMonth && (
          <>
            <BreadcrumbSeparator />
            <li>
              {isMonthClickable ? (
                <button
                  onClick={onMonthClick}
                  className="text-sky-600 hover:text-sky-700 hover:underline transition-colors focus:outline-none focus:ring-2 focus:ring-sky-500 focus:ring-offset-1 rounded"
                  type="button"
                  aria-label={`Ver mes ${monthName}`}
                >
                  {monthName}
                </button>
              ) : (
                <span
                  className="text-gray-900 font-medium"
                  aria-current={view === 'monthly' ? 'page' : undefined}
                >
                  {monthName}
                </span>
              )}
            </li>
          </>
        )}

        {/* Day (Story 5.6 - Daily View) */}
        {showDay && (
          <>
            <BreadcrumbSeparator />
            <li>
              <span
                className="text-gray-900 font-medium"
                aria-current="page"
              >
                {day}
              </span>
            </li>
          </>
        )}

        {/* Location filter indicator (shown when location is selected) */}
        {locationName && (view === 'annual' || view === 'monthly' || view === 'daily') && (
          <>
            <BreadcrumbSeparator />
            <li className="flex items-center">
              <span className="text-gray-500 mr-1.5" aria-hidden="true">
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z" />
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 11a3 3 0 11-6 0 3 3 0 016 0z" />
                </svg>
              </span>
              <span className="text-gray-600 text-xs bg-gray-100 px-2 py-0.5 rounded-full">
                {locationName}
              </span>
            </li>
          </>
        )}

        {/* Legacy Location View (Story 3.6 - for backwards compatibility) */}
        {locationName && view === 'location' && (
          <>
            <BreadcrumbSeparator />
            {/* Company */}
            <li>
              <button
                onClick={onCompanyClick}
                className="text-sky-600 hover:text-sky-700 hover:underline transition-colors focus:outline-none focus:ring-2 focus:ring-sky-500 focus:ring-offset-1 rounded"
                type="button"
              >
                {companyName}
              </button>
            </li>

            <BreadcrumbSeparator />
            {/* Location (current - not clickable) */}
            <li>
              <span className="text-gray-900 font-medium" aria-current="page">
                {locationName}
              </span>
            </li>
          </>
        )}
      </ol>
    </nav>
  )
}

/**
 * Breadcrumb separator chevron
 */
function BreadcrumbSeparator() {
  return (
    <li className="text-gray-400" aria-hidden="true">
      <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
        <path
          fillRule="evenodd"
          d="M7.293 14.707a1 1 0 010-1.414L10.586 10 7.293 6.707a1 1 0 011.414-1.414l4 4a1 1 0 010 1.414l-4 4a1 1 0 01-1.414 0z"
          clipRule="evenodd"
        />
      </svg>
    </li>
  )
}
