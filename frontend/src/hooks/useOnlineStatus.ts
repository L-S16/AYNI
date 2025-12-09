/**
 * useOnlineStatus Hook
 * Story 5.7: Dashboard Empty States & Error Handling (Task 8)
 *
 * Hook for detecting network online/offline status.
 * Provides real-time network status and reconnection callbacks.
 *
 * AC#7: Network Offline Handling
 */

import { useState, useEffect, useCallback } from 'react'

export interface UseOnlineStatusOptions {
  /** Callback when connection is restored */
  onReconnect?: () => void
  /** Callback when connection is lost */
  onDisconnect?: () => void
}

export interface UseOnlineStatusReturn {
  /** Whether the browser is online */
  isOnline: boolean
  /** Time since last online state (null if currently online) */
  offlineSince: Date | null
  /** Manually trigger reconnection check */
  checkConnection: () => Promise<boolean>
}

/**
 * Hook for monitoring network connectivity status.
 * Uses browser's navigator.onLine API and online/offline events.
 *
 * @param options - Configuration options
 * @returns Online status and utilities
 *
 * @example
 * ```tsx
 * const { isOnline, offlineSince } = useOnlineStatus({
 *   onReconnect: () => refetchData(),
 * })
 *
 * if (!isOnline) {
 *   return <OfflineIndicator since={offlineSince} />
 * }
 * ```
 */
export function useOnlineStatus(
  options: UseOnlineStatusOptions = {}
): UseOnlineStatusReturn {
  const { onReconnect, onDisconnect } = options

  const [isOnline, setIsOnline] = useState<boolean>(
    typeof navigator !== 'undefined' ? navigator.onLine : true
  )
  const [offlineSince, setOfflineSince] = useState<Date | null>(() => {
    // Initialize offlineSince if starting offline
    if (typeof navigator !== 'undefined' && !navigator.onLine) {
      return new Date()
    }
    return null
  })

  /**
   * Handle coming online
   */
  const handleOnline = useCallback(() => {
    setIsOnline(true)
    setOfflineSince(null)

    if (onReconnect) {
      onReconnect()
    }
  }, [onReconnect])

  /**
   * Handle going offline
   */
  const handleOffline = useCallback(() => {
    setIsOnline(false)
    setOfflineSince(new Date())

    if (onDisconnect) {
      onDisconnect()
    }
  }, [onDisconnect])

  /**
   * Manually check connection by making a HEAD request
   */
  const checkConnection = useCallback(async (): Promise<boolean> => {
    try {
      // Try to fetch a small resource to verify actual connectivity
      const response = await fetch('/api/health', {
        method: 'HEAD',
        cache: 'no-store',
      })
      const connected = response.ok
      if (connected && !isOnline) {
        handleOnline()
      }
      return connected
    } catch {
      if (isOnline) {
        handleOffline()
      }
      return false
    }
  }, [isOnline, handleOnline, handleOffline])

  useEffect(() => {
    // Add event listeners for online/offline events
    // Initial state is handled via useState initializer above
    window.addEventListener('online', handleOnline)
    window.addEventListener('offline', handleOffline)

    return () => {
      window.removeEventListener('online', handleOnline)
      window.removeEventListener('offline', handleOffline)
    }
  }, [handleOnline, handleOffline])

  return {
    isOnline,
    offlineSince,
    checkConnection,
  }
}

export default useOnlineStatus
