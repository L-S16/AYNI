/**
 * DashboardBreadcrumb Component
 * Story 3.6: Multi-Location Dashboard View Toggle (Task 5 - AC#2, AC#5)
 *
 * Displays breadcrumb navigation with company and location context.
 * - Company-level view: "Dashboard"
 * - Location-level view: "Dashboard > Company > [Location Name]"
 */

interface DashboardBreadcrumbProps {
  companyName: string
  locationName?: string | null
  onCompanyClick: () => void
}

export function DashboardBreadcrumb({
  companyName,
  locationName,
  onCompanyClick,
}: DashboardBreadcrumbProps) {
  return (
    <nav className="mb-4" aria-label="Breadcrumb">
      <ol className="flex items-center space-x-2 text-sm">
        {/* Dashboard */}
        <li>
          <button
            onClick={onCompanyClick}
            className={`${
              locationName
                ? 'text-sky-600 hover:text-sky-700'
                : 'text-gray-900 font-medium'
            } transition-colors`}
            type="button"
          >
            Dashboard
          </button>
        </li>

        {locationName && (
          <>
            {/* Separator */}
            <li className="text-gray-400">
              <svg
                className="w-4 h-4"
                fill="currentColor"
                viewBox="0 0 20 20"
              >
                <path
                  fillRule="evenodd"
                  d="M7.293 14.707a1 1 0 010-1.414L10.586 10 7.293 6.707a1 1 0 011.414-1.414l4 4a1 1 0 010 1.414l-4 4a1 1 0 01-1.414 0z"
                  clipRule="evenodd"
                />
              </svg>
            </li>

            {/* Company */}
            <li>
              <button
                onClick={onCompanyClick}
                className="text-sky-600 hover:text-sky-700 transition-colors"
                type="button"
              >
                {companyName}
              </button>
            </li>

            {/* Separator */}
            <li className="text-gray-400">
              <svg
                className="w-4 h-4"
                fill="currentColor"
                viewBox="0 0 20 20"
              >
                <path
                  fillRule="evenodd"
                  d="M7.293 14.707a1 1 0 010-1.414L10.586 10 7.293 6.707a1 1 0 011.414-1.414l4 4a1 1 0 010 1.414l-4 4a1 1 0 01-1.414 0z"
                  clipRule="evenodd"
                />
              </svg>
            </li>

            {/* Location (current - not clickable) */}
            <li>
              <span className="text-gray-900 font-medium">{locationName}</span>
            </li>
          </>
        )}
      </ol>
    </nav>
  )
}
