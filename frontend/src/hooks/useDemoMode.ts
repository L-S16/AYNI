/**
 * useDemoMode Hook
 * Story 5.7: Dashboard Empty States & Error Handling (Task 2)
 *
 * Hook for managing demo mode state via URL parameter.
 * Enables demo dashboard display when ?demo=true is present.
 *
 * AC#2: Demo Dashboard Option
 */

import { useSearchParams } from 'react-router-dom'
import { useCallback, useMemo } from 'react'

export interface UseDemoModeReturn {
  /** Whether demo mode is active */
  isDemoMode: boolean
  /** Enable demo mode (adds ?demo=true to URL) */
  enableDemoMode: () => void
  /** Disable demo mode (removes demo param from URL) */
  disableDemoMode: () => void
  /** Toggle demo mode */
  toggleDemoMode: () => void
}

/**
 * Hook for managing demo mode state.
 * Demo mode is controlled via URL parameter ?demo=true
 *
 * @example
 * ```tsx
 * const { isDemoMode, enableDemoMode, disableDemoMode } = useDemoMode()
 *
 * if (isDemoMode) {
 *   return <DemoBanner onDismiss={disableDemoMode} />
 * }
 * ```
 */
export function useDemoMode(): UseDemoModeReturn {
  const [searchParams, setSearchParams] = useSearchParams()

  const isDemoMode = useMemo(() => {
    return searchParams.get('demo') === 'true'
  }, [searchParams])

  const enableDemoMode = useCallback(() => {
    setSearchParams((prev) => {
      prev.set('demo', 'true')
      return prev
    })
  }, [setSearchParams])

  const disableDemoMode = useCallback(() => {
    setSearchParams((prev) => {
      prev.delete('demo')
      return prev
    })
  }, [setSearchParams])

  const toggleDemoMode = useCallback(() => {
    if (isDemoMode) {
      disableDemoMode()
    } else {
      enableDemoMode()
    }
  }, [isDemoMode, enableDemoMode, disableDemoMode])

  return {
    isDemoMode,
    enableDemoMode,
    disableDemoMode,
    toggleDemoMode,
  }
}

export default useDemoMode
