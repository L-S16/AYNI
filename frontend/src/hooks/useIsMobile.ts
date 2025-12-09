/**
 * useIsMobile Hook
 * Story 5.8: Dashboard Performance Optimization (Task 9)
 *
 * Hook for detecting mobile devices and screen sizes.
 * Used for performance optimizations like reduced data points and touch handling.
 *
 * AC#10: Mobile Performance Optimizations
 */

import { useState, useEffect } from 'react'

/** Breakpoint for mobile devices (matches Tailwind's sm breakpoint) */
const MOBILE_BREAKPOINT = 640

/** Breakpoint for tablet devices (matches Tailwind's md breakpoint) */
const TABLET_BREAKPOINT = 768

export interface UseIsMobileReturn {
  /** Whether the device is a mobile screen (<640px) */
  isMobile: boolean
  /** Whether the device is a tablet screen (<768px) */
  isTablet: boolean
  /** Whether the device supports touch */
  isTouchDevice: boolean
  /** Current viewport width */
  viewportWidth: number
}

/**
 * Hook for detecting mobile/tablet devices and screen sizes.
 * Uses matchMedia for efficient resize handling.
 *
 * @returns Mobile detection results
 *
 * @example
 * ```tsx
 * const { isMobile, isTouchDevice } = useIsMobile()
 *
 * // Reduce chart data points on mobile
 * const dataPoints = isMobile ? 50 : 200
 *
 * // Add touch-specific styles
 * const buttonClass = isTouchDevice ? 'p-4' : 'p-2'
 * ```
 */
export function useIsMobile(): UseIsMobileReturn {
  const [isMobile, setIsMobile] = useState<boolean>(() => {
    if (typeof window === 'undefined') return false
    return window.innerWidth < MOBILE_BREAKPOINT
  })

  const [isTablet, setIsTablet] = useState<boolean>(() => {
    if (typeof window === 'undefined') return false
    return window.innerWidth < TABLET_BREAKPOINT
  })

  const [viewportWidth, setViewportWidth] = useState<number>(() => {
    if (typeof window === 'undefined') return 1024
    return window.innerWidth
  })

  // Detect touch capability (doesn't change after initial load)
  const isTouchDevice = typeof window !== 'undefined' && (
    'ontouchstart' in window ||
    navigator.maxTouchPoints > 0
  )

  useEffect(() => {
    // Use matchMedia for efficient media query listening
    const mobileQuery = window.matchMedia(`(max-width: ${MOBILE_BREAKPOINT - 1}px)`)
    const tabletQuery = window.matchMedia(`(max-width: ${TABLET_BREAKPOINT - 1}px)`)

    // Handler for mobile breakpoint changes
    const handleMobileChange = (e: MediaQueryListEvent) => {
      setIsMobile(e.matches)
    }

    // Handler for tablet breakpoint changes
    const handleTabletChange = (e: MediaQueryListEvent) => {
      setIsTablet(e.matches)
    }

    // Handler for resize (for viewport width)
    const handleResize = () => {
      setViewportWidth(window.innerWidth)
    }

    // Initial values are set via useState initializers above
    // Only need to add listeners for future changes

    // Add listeners
    mobileQuery.addEventListener('change', handleMobileChange)
    tabletQuery.addEventListener('change', handleTabletChange)
    window.addEventListener('resize', handleResize)

    return () => {
      mobileQuery.removeEventListener('change', handleMobileChange)
      tabletQuery.removeEventListener('change', handleTabletChange)
      window.removeEventListener('resize', handleResize)
    }
  }, [])

  return {
    isMobile,
    isTablet,
    isTouchDevice,
    viewportWidth,
  }
}

/**
 * Utility function to downsample data for mobile performance
 * Story 5.8 AC#10: Reduced data payload for mobile
 *
 * @param data - Array of data points
 * @param targetPoints - Target number of points for mobile
 * @returns Downsampled array
 */
export function downsampleForMobile<T>(data: T[], targetPoints: number): T[] {
  if (data.length <= targetPoints) {
    return data
  }

  const step = Math.ceil(data.length / targetPoints)
  const result: T[] = []

  for (let i = 0; i < data.length; i += step) {
    result.push(data[i])
  }

  // Always include the last point
  if (result[result.length - 1] !== data[data.length - 1]) {
    result.push(data[data.length - 1])
  }

  return result
}

export default useIsMobile
