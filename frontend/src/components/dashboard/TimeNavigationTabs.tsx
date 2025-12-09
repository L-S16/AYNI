/**
 * TimeNavigationTabs Component
 * Story 5.6: Hybrid Time Granularity Navigation (Task 1 - AC#1, AC#2)
 *
 * Tab buttons for switching between Annual, Monthly, and Daily views.
 * - Visual indicator for active tab
 * - Disabled state for Daily (placeholder for future)
 * - Triggers URL state change via callback
 */

export type TimeView = 'annual' | 'monthly' | 'daily'

interface TimeNavigationTabsProps {
  /** Currently active view */
  activeView: TimeView
  /** Callback when tab is clicked */
  onViewChange: (view: TimeView) => void
  /** Optional disabled views (e.g., Daily for placeholder) */
  disabledViews?: TimeView[]
  /** Optional class name for custom styling */
  className?: string
}

interface TabConfig {
  key: TimeView
  label: string
  ariaLabel: string
}

const TABS: TabConfig[] = [
  { key: 'annual', label: 'Anual', ariaLabel: 'Vista anual' },
  { key: 'monthly', label: 'Mensual', ariaLabel: 'Vista mensual' },
  { key: 'daily', label: 'Diario', ariaLabel: 'Vista diaria (próximamente)' },
]

export function TimeNavigationTabs({
  activeView,
  onViewChange,
  disabledViews = ['daily'],
  className = '',
}: TimeNavigationTabsProps) {
  return (
    <div
      className={`inline-flex rounded-lg bg-gray-100 p-1 ${className}`}
      role="tablist"
      aria-label="Navegación de período de tiempo"
    >
      {TABS.map((tab) => {
        const isActive = activeView === tab.key
        const isDisabled = disabledViews.includes(tab.key)

        return (
          <button
            key={tab.key}
            role="tab"
            aria-selected={isActive}
            aria-controls={`${tab.key}-panel`}
            aria-label={tab.ariaLabel}
            disabled={isDisabled}
            onClick={() => !isDisabled && onViewChange(tab.key)}
            className={`
              px-4 py-2 text-sm font-medium rounded-md transition-all duration-150
              focus:outline-none focus:ring-2 focus:ring-sky-500 focus:ring-offset-1
              ${
                isActive
                  ? 'bg-white text-sky-700 shadow-sm'
                  : isDisabled
                    ? 'text-gray-400 cursor-not-allowed'
                    : 'text-gray-600 hover:text-gray-900 hover:bg-gray-50'
              }
            `}
            type="button"
          >
            {tab.label}
            {isDisabled && (
              <span className="sr-only"> (próximamente)</span>
            )}
          </button>
        )
      })}
    </div>
  )
}
