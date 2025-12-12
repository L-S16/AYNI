/**
 * usePrefersReducedMotion Hook
 * Story 6-3: Animated Rank Reveal
 *
 * Custom hook to detect prefers-reduced-motion preference.
 * - AC#3: Honor prefers-reduced-motion preference
 * - AC#3: Skip animations when user prefers reduced motion
 *
 * SSR-safe: defaults to false on server (animations enabled).
 */

import { useSyncExternalStore } from 'react'

/**
 * Media query string for reduced motion preference
 */
const REDUCED_MOTION_QUERY = '(prefers-reduced-motion: reduce)'

/**
 * Get the current value of the media query
 */
function getSnapshot(): boolean {
  if (typeof window === 'undefined') return false
  if (!window.matchMedia) return false
  return window.matchMedia(REDUCED_MOTION_QUERY).matches
}

/**
 * Server snapshot - return false (animations enabled by default)
 */
function getServerSnapshot(): boolean {
  return false
}

/**
 * Subscribe to changes in the media query
 */
function subscribe(callback: () => void): () => void {
  if (typeof window === 'undefined') return () => {}
  if (!window.matchMedia) return () => {}

  const mediaQuery = window.matchMedia(REDUCED_MOTION_QUERY)

  // Use addEventListener for modern browsers
  if (mediaQuery.addEventListener) {
    mediaQuery.addEventListener('change', callback)
    return () => mediaQuery.removeEventListener('change', callback)
  } else {
    // Fallback for older browsers
    mediaQuery.addListener(callback)
    return () => mediaQuery.removeListener(callback)
  }
}

/**
 * Hook to detect if user prefers reduced motion.
 *
 * Returns true if user has enabled reduced motion in their OS settings.
 * This is used to skip animations for accessibility (WCAG 2.1 compliance).
 *
 * @returns boolean - true if reduced motion is preferred
 *
 * @example
 * ```tsx
 * function AnimatedComponent() {
 *   const prefersReducedMotion = usePrefersReducedMotion()
 *
 *   return (
 *     <AnimatedNumber
 *       value={85.5}
 *       duration={prefersReducedMotion ? 0 : 1500}
 *     />
 *   )
 * }
 * ```
 */
export function usePrefersReducedMotion(): boolean {
  return useSyncExternalStore(subscribe, getSnapshot, getServerSnapshot)
}

export default usePrefersReducedMotion
