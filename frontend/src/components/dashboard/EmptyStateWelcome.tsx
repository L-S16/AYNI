/**
 * EmptyStateWelcome Component
 * Story 5.7: Dashboard Empty States & Error Handling (Task 1)
 *
 * Welcoming empty state for new users with no uploaded data.
 * Displays a friendly message and CTAs to upload data or view demo.
 *
 * AC#1: New User Empty State
 * AC#2: Demo Dashboard Option
 * AC#10: Accessibility
 */

import { Link } from 'react-router-dom'

export interface EmptyStateWelcomeProps {
  /** Callback when user clicks "Subir Datos" CTA */
  onUploadClick?: () => void
  /** Callback when user clicks "Ver Dashboard Demo" CTA */
  onDemoClick?: () => void
  /** Custom class name for container */
  className?: string
}

/**
 * EmptyStateWelcome displays a welcoming message for new users
 * with CTAs to upload data or view the demo dashboard.
 */
export function EmptyStateWelcome({
  onUploadClick,
  onDemoClick,
  className = '',
}: EmptyStateWelcomeProps) {
  return (
    <div
      className={`bg-white rounded-lg shadow-lg p-12 text-center ${className}`}
      role="region"
      aria-labelledby="empty-state-title"
    >
      {/* Illustration - Dashboard chart icon (AC#1) */}
      <div className="mb-6" aria-hidden="true">
        <svg
          className="w-24 h-24 mx-auto text-sky-400"
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={1.5}
            d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"
          />
        </svg>
      </div>

      {/* Welcome Title (AC#1) */}
      <h2
        id="empty-state-title"
        className="text-2xl font-bold text-gray-900 mb-3"
      >
        ¡Bienvenido a tu Dashboard!
      </h2>

      {/* Explanation (AC#1) */}
      <p className="text-gray-600 mb-8 max-w-md mx-auto">
        Aquí verás el rendimiento de tu negocio una vez que subas tus datos de ventas.
        Podrás ver métricas mensuales, tendencias y comparar tus locales.
      </p>

      {/* CTAs (AC#1, AC#2) */}
      <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
        {/* Primary CTA: Upload Data (AC#1) */}
        {onUploadClick ? (
          <button
            onClick={onUploadClick}
            className="inline-flex items-center px-6 py-3 bg-sky-600 text-white font-medium rounded-lg hover:bg-sky-700 transition-colors focus:outline-none focus:ring-2 focus:ring-sky-500 focus:ring-offset-2"
            aria-label="Subir datos de ventas"
          >
            <svg
              className="w-5 h-5 mr-2"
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
          </button>
        ) : (
          <Link
            to="/upload"
            className="inline-flex items-center px-6 py-3 bg-sky-600 text-white font-medium rounded-lg hover:bg-sky-700 transition-colors focus:outline-none focus:ring-2 focus:ring-sky-500 focus:ring-offset-2"
            aria-label="Subir datos de ventas"
          >
            <svg
              className="w-5 h-5 mr-2"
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
        )}

        {/* Secondary CTA: View Demo Dashboard (AC#2) */}
        {onDemoClick ? (
          <button
            onClick={onDemoClick}
            className="inline-flex items-center px-6 py-3 text-sky-600 font-medium rounded-lg border border-sky-200 bg-sky-50 hover:bg-sky-100 transition-colors focus:outline-none focus:ring-2 focus:ring-sky-500 focus:ring-offset-2"
            aria-label="Ver dashboard con datos de demostración"
          >
            Ver Dashboard Demo
            <svg
              className="w-4 h-4 ml-2"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              aria-hidden="true"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M9 5l7 7-7 7"
              />
            </svg>
          </button>
        ) : (
          <Link
            to="/dashboard?demo=true"
            className="inline-flex items-center px-6 py-3 text-sky-600 font-medium rounded-lg border border-sky-200 bg-sky-50 hover:bg-sky-100 transition-colors focus:outline-none focus:ring-2 focus:ring-sky-500 focus:ring-offset-2"
            aria-label="Ver dashboard con datos de demostración"
          >
            Ver Dashboard Demo
            <svg
              className="w-4 h-4 ml-2"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              aria-hidden="true"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M9 5l7 7-7 7"
              />
            </svg>
          </Link>
        )}
      </div>

      {/* Additional help text */}
      <p className="mt-6 text-sm text-gray-500">
        ¿Necesitas ayuda? Revisa nuestra{' '}
        <a
          href="/help"
          className="text-sky-600 hover:underline focus:outline-none focus:ring-2 focus:ring-sky-500"
        >
          guía de inicio rápido
        </a>
      </p>
    </div>
  )
}

export default EmptyStateWelcome
