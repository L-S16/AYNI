/**
 * ErrorBoundary Component
 * Story 5.7: Dashboard Empty States & Error Handling (Task 10)
 *
 * React Error Boundary to catch component crashes and display a friendly error UI.
 * Prevents white screen of death and allows graceful recovery.
 *
 * AC#9: Error Boundary
 * AC#10: Accessibility
 */

import { Component, type ReactNode, type ErrorInfo } from 'react'

export interface ErrorBoundaryProps {
  /** Child components to render */
  children: ReactNode
  /** Custom fallback UI (optional) */
  fallback?: ReactNode
  /** Callback when error is caught (for logging) */
  onError?: (error: Error, errorInfo: ErrorInfo) => void
  /** Reset key - when changed, resets the error state */
  resetKey?: string | number
}

interface ErrorBoundaryState {
  hasError: boolean
  error: Error | null
  errorInfo: ErrorInfo | null
}

/**
 * ErrorBoundary catches JavaScript errors in child components.
 * Displays a fallback UI instead of crashing the entire app.
 *
 * @example
 * ```tsx
 * <ErrorBoundary
 *   fallback={<CustomErrorUI />}
 *   onError={(error) => logToService(error)}
 * >
 *   <Dashboard />
 * </ErrorBoundary>
 * ```
 */
export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  constructor(props: ErrorBoundaryProps) {
    super(props)
    this.state = {
      hasError: false,
      error: null,
      errorInfo: null,
    }
  }

  /**
   * Update state when error is caught (AC#9)
   */
  static getDerivedStateFromError(error: Error): Partial<ErrorBoundaryState> {
    return { hasError: true, error }
  }

  /**
   * Log error information (AC#9)
   */
  componentDidCatch(error: Error, errorInfo: ErrorInfo): void {
    // Log to console for debugging
    console.error('ErrorBoundary caught error:', error)
    console.error('Component stack:', errorInfo.componentStack)

    // Store error info for display
    this.setState({ errorInfo })

    // Call onError callback if provided
    if (this.props.onError) {
      this.props.onError(error, errorInfo)
    }

    // TODO: Send to error monitoring service (e.g., Sentry)
    // sendToErrorService(error, errorInfo)
  }

  /**
   * Reset error state when resetKey changes
   */
  componentDidUpdate(prevProps: ErrorBoundaryProps): void {
    if (
      this.state.hasError &&
      prevProps.resetKey !== this.props.resetKey
    ) {
      this.setState({
        hasError: false,
        error: null,
        errorInfo: null,
      })
    }
  }

  /**
   * Handle page reload (AC#9)
   */
  handleReload = (): void => {
    window.location.reload()
  }

  /**
   * Handle try again (reset state)
   */
  handleTryAgain = (): void => {
    this.setState({
      hasError: false,
      error: null,
      errorInfo: null,
    })
  }

  render(): ReactNode {
    if (this.state.hasError) {
      // Return custom fallback if provided
      if (this.props.fallback) {
        return this.props.fallback
      }

      // Default error UI (AC#9)
      return (
        <div
          className="min-h-[400px] bg-white rounded-lg shadow-lg p-8 flex flex-col items-center justify-center"
          role="alert"
          aria-live="assertive"
        >
          {/* Error Icon */}
          <div className="mb-6" aria-hidden="true">
            <svg
              className="w-20 h-20 text-red-400"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={1.5}
                d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
              />
            </svg>
          </div>

          {/* Error Title (AC#9) */}
          <h2 className="text-xl font-bold text-gray-900 mb-2">
            Algo salió mal
          </h2>

          {/* Error Description */}
          <p className="text-gray-600 mb-6 text-center max-w-md">
            Ha ocurrido un error inesperado. Puedes intentar recargar la página
            o volver a intentarlo.
          </p>

          {/* Action Buttons (AC#9) */}
          <div className="flex flex-col sm:flex-row gap-3">
            {/* Reload Button */}
            <button
              onClick={this.handleReload}
              className="inline-flex items-center px-6 py-3 bg-sky-600 text-white font-medium rounded-lg hover:bg-sky-700 transition-colors focus:outline-none focus:ring-2 focus:ring-sky-500 focus:ring-offset-2"
              aria-label="Recargar la página"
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
                  d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
                />
              </svg>
              Recargar
            </button>

            {/* Try Again Button */}
            <button
              onClick={this.handleTryAgain}
              className="inline-flex items-center px-6 py-3 text-gray-700 font-medium rounded-lg border border-gray-300 bg-white hover:bg-gray-50 transition-colors focus:outline-none focus:ring-2 focus:ring-gray-500 focus:ring-offset-2"
              aria-label="Intentar de nuevo sin recargar"
            >
              Intentar de nuevo
            </button>
          </div>

          {/* Error Details (for developers) */}
          {process.env.NODE_ENV === 'development' && this.state.error && (
            <details className="mt-8 w-full max-w-2xl">
              <summary className="cursor-pointer text-sm text-gray-500 hover:text-gray-700">
                Detalles del error (solo visible en desarrollo)
              </summary>
              <pre className="mt-2 p-4 bg-gray-100 rounded-lg text-xs text-red-600 overflow-auto max-h-48">
                {this.state.error.toString()}
                {this.state.errorInfo?.componentStack}
              </pre>
            </details>
          )}

          {/* Help Link */}
          <p className="mt-6 text-sm text-gray-500">
            ¿El problema persiste?{' '}
            <a
              href="/help"
              className="text-sky-600 hover:underline focus:outline-none focus:ring-2 focus:ring-sky-500"
            >
              Contacta soporte
            </a>
          </p>
        </div>
      )
    }

    return this.props.children
  }
}

export default ErrorBoundary
