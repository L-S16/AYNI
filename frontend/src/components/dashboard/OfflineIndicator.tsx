/**
 * OfflineIndicator Component
 * Story 5.7: Dashboard Empty States & Error Handling (Task 8)
 *
 * Displays offline status indicator when network connection is lost.
 * Shows reconnection status and provides manual reconnect option.
 *
 * AC#7: Network Offline Handling
 * AC#10: Accessibility
 */

import { useOnlineStatus } from '../../hooks/useOnlineStatus'

export interface OfflineIndicatorProps {
  /** Callback when connection is restored */
  onReconnect?: () => void
  /** Position of the indicator */
  position?: 'top' | 'bottom' | 'header'
  /** Custom class name */
  className?: string
}

/**
 * Format time since offline
 */
function formatOfflineTime(offlineSince: Date | null): string {
  if (!offlineSince) return ''

  const now = new Date()
  const diffMs = now.getTime() - offlineSince.getTime()
  const diffMins = Math.floor(diffMs / 60000)

  if (diffMins < 1) return 'hace unos segundos'
  if (diffMins < 60) return `hace ${diffMins} minuto${diffMins > 1 ? 's' : ''}`

  const diffHours = Math.floor(diffMins / 60)
  return `hace ${diffHours} hora${diffHours > 1 ? 's' : ''}`
}

/**
 * OfflineIndicator shows when user is offline.
 * Provides visual feedback and reconnection options.
 */
export function OfflineIndicator({
  onReconnect,
  position = 'top',
  className = '',
}: OfflineIndicatorProps) {
  const { isOnline, offlineSince, checkConnection } = useOnlineStatus({
    onReconnect,
  })

  // Don't render if online
  if (isOnline) {
    return null
  }

  const handleManualCheck = async () => {
    await checkConnection()
  }

  // Position-specific styles
  const positionStyles = {
    top: 'fixed top-0 left-0 right-0 z-50',
    bottom: 'fixed bottom-0 left-0 right-0 z-50',
    header: 'relative',
  }

  return (
    <div
      className={`
        ${positionStyles[position]}
        bg-gray-800 text-white px-4 py-3
        ${className}
      `}
      role="alert"
      aria-live="assertive"
    >
      <div className="max-w-7xl mx-auto flex items-center justify-between">
        <div className="flex items-center">
          {/* Offline Icon */}
          <svg
            className="w-5 h-5 mr-3 text-yellow-400"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            aria-hidden="true"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M18.364 5.636a9 9 0 010 12.728m0 0l-2.829-2.829m2.829 2.829L21 21M15.536 8.464a5 5 0 010 7.072m0 0l-2.829-2.829m-4.243 2.829a4.978 4.978 0 01-1.414-2.83m-1.414 5.658a9 9 0 01-2.167-9.238m7.824 2.167a1 1 0 111.414 1.414m-1.414-1.414L3 3"
            />
          </svg>

          {/* Message (AC#7) */}
          <div>
            <p className="font-medium">Sin conexión a internet</p>
            {offlineSince && (
              <p className="text-sm text-gray-300">
                Desconectado {formatOfflineTime(offlineSince)}
              </p>
            )}
          </div>
        </div>

        <div className="flex items-center space-x-4">
          {/* Cached Data Notice (AC#7) */}
          <span className="text-sm text-gray-300 hidden sm:inline">
            Mostrando datos guardados
          </span>

          {/* Reconnect Button */}
          <button
            onClick={handleManualCheck}
            className="inline-flex items-center px-3 py-1.5 bg-gray-700 hover:bg-gray-600 rounded-md text-sm font-medium transition-colors focus:outline-none focus:ring-2 focus:ring-white focus:ring-offset-2 focus:ring-offset-gray-800"
            aria-label="Intentar reconectar"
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
            Reintentar
          </button>
        </div>
      </div>
    </div>
  )
}

/**
 * Compact offline badge for headers
 */
export function OfflineBadge({ className = '' }: { className?: string }) {
  const { isOnline } = useOnlineStatus()

  if (isOnline) return null

  return (
    <span
      className={`inline-flex items-center px-2 py-1 bg-gray-700 text-white rounded-full text-xs font-medium ${className}`}
      title="Sin conexión a internet"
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
          d="M18.364 5.636a9 9 0 010 12.728m0 0l-2.829-2.829m2.829 2.829L21 21M15.536 8.464a5 5 0 010 7.072m0 0l-2.829-2.829m-4.243 2.829a4.978 4.978 0 01-1.414-2.83m-1.414 5.658a9 9 0 01-2.167-9.238m7.824 2.167a1 1 0 111.414 1.414m-1.414-1.414L3 3"
        />
      </svg>
      Offline
    </span>
  )
}

export default OfflineIndicator
