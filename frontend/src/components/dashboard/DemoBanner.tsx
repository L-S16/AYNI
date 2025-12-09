/**
 * DemoBanner Component
 * Story 5.7: Dashboard Empty States & Error Handling (Task 2)
 *
 * Banner displayed when viewing the dashboard in demo mode.
 * Indicates that data shown is sample data and provides exit option.
 *
 * AC#2: Demo Dashboard Option
 * AC#10: Accessibility
 */

import { Link } from 'react-router-dom'

export interface DemoBannerProps {
  /** Callback to exit demo mode */
  onExitDemo?: () => void
  /** Custom class name */
  className?: string
}

/**
 * DemoBanner shows a prominent banner when in demo mode.
 * Indicates that the user is viewing sample data.
 */
export function DemoBanner({ onExitDemo, className = '' }: DemoBannerProps) {
  return (
    <div
      className={`bg-amber-50 border-b border-amber-200 ${className}`}
      role="status"
      aria-live="polite"
    >
      <div className="max-w-7xl mx-auto px-4 py-3 sm:px-6 lg:px-8">
        <div className="flex flex-wrap items-center justify-between gap-2">
          {/* Demo mode indicator */}
          <div className="flex items-center">
            <span
              className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-amber-100 text-amber-800 mr-3"
              aria-hidden="true"
            >
              Demo
            </span>
            <p className="text-sm text-amber-800">
              <strong>Modo demostración:</strong> Estás viendo datos de ejemplo.{' '}
              <span className="hidden sm:inline">
                Sube tus datos para ver información real de tu negocio.
              </span>
            </p>
          </div>

          {/* Actions */}
          <div className="flex items-center space-x-3">
            {/* Upload CTA */}
            <Link
              to="/upload"
              className="inline-flex items-center px-3 py-1.5 text-sm font-medium text-white bg-sky-600 rounded-md hover:bg-sky-700 transition-colors focus:outline-none focus:ring-2 focus:ring-sky-500 focus:ring-offset-2 focus:ring-offset-amber-50"
              aria-label="Subir mis datos de ventas"
            >
              <svg
                className="w-4 h-4 mr-1.5"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
                aria-hidden="true"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"
                />
              </svg>
              Subir Datos
            </Link>

            {/* Exit demo button */}
            {onExitDemo && (
              <button
                onClick={onExitDemo}
                className="inline-flex items-center px-3 py-1.5 text-sm font-medium text-amber-700 bg-amber-100 rounded-md hover:bg-amber-200 transition-colors focus:outline-none focus:ring-2 focus:ring-amber-500 focus:ring-offset-2 focus:ring-offset-amber-50"
                aria-label="Salir del modo demostración"
              >
                <svg
                  className="w-4 h-4 mr-1.5"
                  fill="none"
                  viewBox="0 0 24 24"
                  stroke="currentColor"
                  aria-hidden="true"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M6 18L18 6M6 6l12 12"
                  />
                </svg>
                Salir Demo
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

/**
 * Compact demo indicator for header
 */
export function DemoBadge({ className = '' }: { className?: string }) {
  return (
    <span
      className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-amber-100 text-amber-800 ${className}`}
      title="Modo demostración - Datos de ejemplo"
    >
      <svg
        className="w-3 h-3 mr-1"
        fill="none"
        viewBox="0 0 24 24"
        stroke="currentColor"
        aria-hidden="true"
      >
        <path
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth={2}
          d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"
        />
      </svg>
      Demo
    </span>
  )
}

export default DemoBanner
