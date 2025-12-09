/**
 * ErrorDisplay Component
 * Story 5.7: Dashboard Empty States & Error Handling (Task 6)
 *
 * Reusable error display component with retry functionality.
 * Shows user-friendly error messages and provides recovery options.
 *
 * AC#4: API Error Handling
 * AC#9: Error Boundary (fallback UI)
 * AC#10: Accessibility
 */

export interface ErrorDisplayProps {
  /** Error object or message to display */
  error: Error | string | null
  /** Callback when user clicks retry button */
  onRetry?: () => void
  /** Whether to show stale/cached data warning */
  showCachedDataWarning?: boolean
  /** Additional details about the error (optional) */
  details?: string
  /** Custom class name for container */
  className?: string
  /** Size variant */
  variant?: 'default' | 'compact' | 'full-page'
}

/**
 * Error message translations (Spanish)
 */
const ERROR_MESSAGES: Record<string, string> = {
  'Network Error': 'No pudimos conectar con el servidor',
  'Request failed': 'La solicitud falló',
  'timeout': 'La solicitud tardó demasiado',
  '500': 'Hubo un problema en el servidor',
  '503': 'El servidor no está disponible temporalmente',
  '401': 'Tu sesión ha expirado',
  '403': 'No tienes permiso para ver esta información',
  '404': 'No se encontró el recurso solicitado',
}

/**
 * Get user-friendly error message from error object
 */
function getErrorMessage(error: Error | string | null): string {
  if (!error) return 'Ocurrió un error inesperado'

  const errorStr = typeof error === 'string' ? error : error.message

  // Check for known error patterns
  for (const [pattern, message] of Object.entries(ERROR_MESSAGES)) {
    if (errorStr.toLowerCase().includes(pattern.toLowerCase())) {
      return message
    }
  }

  // Return the original message if no pattern matches
  return errorStr || 'Ocurrió un error inesperado'
}

/**
 * ErrorDisplay shows error state with retry option.
 * Provides user-friendly Spanish error messages.
 */
export function ErrorDisplay({
  error,
  onRetry,
  showCachedDataWarning = false,
  details,
  className = '',
  variant = 'default',
}: ErrorDisplayProps) {
  const message = getErrorMessage(error)

  // Variant-specific styles
  const variantStyles = {
    default: 'p-6',
    compact: 'p-4',
    'full-page': 'p-12 min-h-[400px] flex flex-col items-center justify-center',
  }

  const iconSize = {
    default: 'w-12 h-12',
    compact: 'w-8 h-8',
    'full-page': 'w-16 h-16',
  }

  return (
    <div
      className={`bg-red-50 border border-red-200 rounded-lg text-center ${variantStyles[variant]} ${className}`}
      role="alert"
      aria-live="assertive"
    >
      {/* Error Icon (AC#4) */}
      <svg
        className={`${iconSize[variant]} text-red-400 mx-auto mb-4`}
        fill="none"
        viewBox="0 0 24 24"
        stroke="currentColor"
        aria-hidden="true"
      >
        <path
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth={2}
          d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
        />
      </svg>

      {/* Error Title (AC#4) */}
      <h3 className="text-lg font-semibold text-red-800 mb-2">
        No pudimos cargar los datos
      </h3>

      {/* Error Message (AC#4) */}
      <p className="text-red-600 mb-4">{message}</p>

      {/* Additional Details */}
      {details && (
        <p className="text-sm text-red-500 mb-4">{details}</p>
      )}

      {/* Cached Data Warning (AC#4) */}
      {showCachedDataWarning && (
        <div className="mb-4 px-4 py-2 bg-yellow-50 border border-yellow-200 rounded-md inline-block">
          <p className="text-sm text-yellow-800 flex items-center">
            <svg
              className="w-4 h-4 mr-2 flex-shrink-0"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              aria-hidden="true"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"
              />
            </svg>
            Mostrando datos guardados. Pueden estar desactualizados.
          </p>
        </div>
      )}

      {/* Retry Button (AC#4) */}
      {onRetry && (
        <button
          onClick={onRetry}
          className="inline-flex items-center px-4 py-2 bg-red-600 text-white font-medium rounded-md hover:bg-red-700 transition-colors focus:outline-none focus:ring-2 focus:ring-red-500 focus:ring-offset-2"
          aria-label="Intentar cargar los datos de nuevo"
        >
          <svg
            className="w-4 h-4 mr-2"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            aria-hidden="true"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
            />
          </svg>
          Intentar de nuevo
        </button>
      )}

      {/* Help text */}
      <p className="mt-4 text-sm text-red-500">
        Si el problema persiste,{' '}
        <a
          href="/help"
          className="underline hover:text-red-700 focus:outline-none focus:ring-2 focus:ring-red-500"
        >
          contacta soporte
        </a>
      </p>
    </div>
  )
}

/**
 * Inline error variant for use within components
 */
export function ErrorDisplayInline({
  error,
  onRetry,
  className = '',
}: Pick<ErrorDisplayProps, 'error' | 'onRetry' | 'className'>) {
  const message = getErrorMessage(error)

  return (
    <div
      className={`flex items-center justify-between p-3 bg-red-50 border border-red-200 rounded-md ${className}`}
      role="alert"
    >
      <div className="flex items-center">
        <svg
          className="w-5 h-5 text-red-400 mr-2 flex-shrink-0"
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
          aria-hidden="true"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={2}
            d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
          />
        </svg>
        <span className="text-sm text-red-700">{message}</span>
      </div>
      {onRetry && (
        <button
          onClick={onRetry}
          className="text-sm text-red-600 hover:text-red-800 font-medium underline ml-4"
          aria-label="Reintentar"
        >
          Reintentar
        </button>
      )}
    </div>
  )
}

export default ErrorDisplay
