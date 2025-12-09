/**
 * useErrorHandler Hook
 * Story 5.7: Dashboard Empty States & Error Handling (Task 5)
 *
 * Hook for handling API errors with retry logic and cached data fallback.
 * Integrates with React Query for error state management.
 *
 * AC#4: API Error Handling
 */

import { useCallback, useState } from 'react'

export interface ErrorState {
  /** Whether an error has occurred */
  hasError: boolean
  /** Error message to display */
  message: string
  /** Original error object */
  error: Error | null
  /** Number of retry attempts made */
  retryCount: number
  /** Whether currently retrying */
  isRetrying: boolean
  /** Whether showing cached/stale data */
  showingCachedData: boolean
}

export interface UseErrorHandlerOptions {
  /** Maximum number of retry attempts */
  maxRetries?: number
  /** Base delay between retries in ms */
  baseRetryDelay?: number
  /** Callback to execute on retry */
  onRetry?: () => Promise<void>
  /** Whether cached data is available */
  hasCachedData?: boolean
}

export interface UseErrorHandlerReturn {
  /** Current error state */
  errorState: ErrorState
  /** Handle an error */
  handleError: (error: Error) => void
  /** Trigger a retry */
  retry: () => Promise<void>
  /** Clear error state */
  clearError: () => void
  /** Mark as showing cached data */
  setShowingCachedData: (showing: boolean) => void
}

/**
 * Spanish error messages for common error types
 */
const ERROR_MESSAGES: Record<string, string> = {
  'Network Error': 'No pudimos conectar con el servidor. Verifica tu conexión a internet.',
  'Request failed': 'La solicitud falló. Por favor, intenta de nuevo.',
  'timeout': 'La solicitud tardó demasiado. El servidor puede estar ocupado.',
  '500': 'Hubo un problema en el servidor. Nuestro equipo ha sido notificado.',
  '503': 'El servidor no está disponible temporalmente. Intenta de nuevo en unos minutos.',
  '401': 'Tu sesión ha expirado. Por favor, inicia sesión de nuevo.',
  '403': 'No tienes permiso para ver esta información.',
  '404': 'No se encontró el recurso solicitado.',
  'Failed to fetch': 'No pudimos conectar con el servidor.',
}

/**
 * Get user-friendly error message from error object
 */
function getErrorMessage(error: Error): string {
  const errorStr = error.message

  // Check for known error patterns
  for (const [pattern, message] of Object.entries(ERROR_MESSAGES)) {
    if (errorStr.toLowerCase().includes(pattern.toLowerCase())) {
      return message
    }
  }

  // Return generic message for unknown errors
  return 'Ocurrió un error inesperado. Por favor, intenta de nuevo.'
}

/**
 * Calculate retry delay with exponential backoff
 */
function calculateRetryDelay(attempt: number, baseDelay: number): number {
  // Exponential backoff: baseDelay * 2^attempt, capped at 30 seconds
  return Math.min(baseDelay * Math.pow(2, attempt), 30000)
}

/**
 * Hook for handling API errors with retry logic.
 *
 * @param options - Configuration options
 * @returns Error state and handlers
 *
 * @example
 * ```tsx
 * const { errorState, handleError, retry } = useErrorHandler({
 *   maxRetries: 3,
 *   onRetry: () => refetch(),
 * })
 *
 * if (queryError) {
 *   handleError(queryError)
 * }
 *
 * if (errorState.hasError) {
 *   return <ErrorDisplay error={errorState.error} onRetry={retry} />
 * }
 * ```
 */
export function useErrorHandler(
  options: UseErrorHandlerOptions = {}
): UseErrorHandlerReturn {
  const {
    maxRetries = 3,
    baseRetryDelay = 1000,
    onRetry,
    hasCachedData = false,
  } = options

  const [errorState, setErrorState] = useState<ErrorState>({
    hasError: false,
    message: '',
    error: null,
    retryCount: 0,
    isRetrying: false,
    showingCachedData: false,
  })

  /**
   * Handle an error occurrence (AC#4)
   */
  const handleError = useCallback((error: Error) => {
    const message = getErrorMessage(error)

    setErrorState((prev) => ({
      ...prev,
      hasError: true,
      message,
      error,
      showingCachedData: hasCachedData,
    }))
  }, [hasCachedData])

  /**
   * Retry the failed operation (AC#4)
   * Uses exponential backoff for retry delay
   */
  const retry = useCallback(async () => {
    if (!onRetry) return

    if (errorState.retryCount >= maxRetries) {
      console.warn(`Max retries (${maxRetries}) reached`)
      return
    }

    setErrorState((prev) => ({
      ...prev,
      isRetrying: true,
    }))

    // Calculate delay with exponential backoff
    const delay = calculateRetryDelay(errorState.retryCount, baseRetryDelay)

    // Wait before retrying
    await new Promise((resolve) => setTimeout(resolve, delay))

    try {
      await onRetry()

      // Clear error on success
      setErrorState({
        hasError: false,
        message: '',
        error: null,
        retryCount: 0,
        isRetrying: false,
        showingCachedData: false,
      })
    } catch (error) {
      // Increment retry count on failure
      setErrorState((prev) => ({
        ...prev,
        retryCount: prev.retryCount + 1,
        isRetrying: false,
        error: error instanceof Error ? error : new Error(String(error)),
        message: getErrorMessage(error instanceof Error ? error : new Error(String(error))),
      }))
    }
  }, [onRetry, errorState.retryCount, maxRetries, baseRetryDelay])

  /**
   * Clear error state
   */
  const clearError = useCallback(() => {
    setErrorState({
      hasError: false,
      message: '',
      error: null,
      retryCount: 0,
      isRetrying: false,
      showingCachedData: false,
    })
  }, [])

  /**
   * Mark as showing cached data
   */
  const setShowingCachedData = useCallback((showing: boolean) => {
    setErrorState((prev) => ({
      ...prev,
      showingCachedData: showing,
    }))
  }, [])

  return {
    errorState,
    handleError,
    retry,
    clearError,
    setShowingCachedData,
  }
}

/**
 * Default React Query retry configuration (AC#4)
 * Use with useQuery for automatic retry with exponential backoff
 */
export const defaultQueryRetryConfig = {
  retry: 3,
  retryDelay: (attemptIndex: number) => Math.min(1000 * 2 ** attemptIndex, 30000),
}

export default useErrorHandler
