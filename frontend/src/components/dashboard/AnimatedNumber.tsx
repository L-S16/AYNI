/**
 * AnimatedNumber Component
 * Story 6-3: Animated Rank Reveal
 *
 * Animates a number from 0 to a final value using requestAnimationFrame.
 * - AC#1: Score animates from 0 to final value over configurable duration
 * - AC#1: Uses ease-out cubic easing for natural deceleration
 * - AC#1: Shows configurable decimal places during animation
 * - AC#3: Supports instant display when duration=0 (for reduced motion)
 */

import { useState, useEffect, useRef, useMemo, type CSSProperties } from 'react'

export interface AnimatedNumberProps {
  /** Target value to animate to */
  value: number
  /** Animation duration in milliseconds (0 for instant) */
  duration: number
  /** Number of decimal places to display */
  decimals?: number
  /** Additional CSS classes */
  className?: string
  /** Inline styles */
  style?: CSSProperties
  /** For testing */
  'data-testid'?: string
  /** Callback when animation completes */
  onAnimationComplete?: () => void
}

/**
 * Ease-out cubic easing function
 * Creates natural deceleration - fast start, slow finish
 *
 * @param t - Progress value from 0 to 1
 * @returns Eased progress value
 */
function easeOutCubic(t: number): number {
  return 1 - Math.pow(1 - t, 3)
}

/**
 * Clamp a number between min and max bounds
 */
function clamp(value: number, min: number, max: number): number {
  return Math.min(Math.max(value, min), max)
}

/**
 * AnimatedNumber Component
 *
 * Animates a number counter from 0 to the target value using
 * requestAnimationFrame for smooth 60fps animation.
 */
export function AnimatedNumber({
  value,
  duration,
  decimals = 1,
  className = '',
  style,
  'data-testid': testId = 'animated-number',
  onAnimationComplete,
}: AnimatedNumberProps) {
  // Compute target value once
  const targetValue = useMemo(() => {
    if (!Number.isFinite(value)) return 0
    return clamp(value, 0, 999)
  }, [value])

  // Determine if we should animate
  const shouldAnimate = duration > 0

  // Display value state - start at 0 if animating, otherwise target value
  const [displayValue, setDisplayValue] = useState(() =>
    shouldAnimate ? 0 : targetValue
  )

  const frameRef = useRef<number | undefined>(undefined)
  const completedRef = useRef(false)

  useEffect(() => {
    // For non-animated case, just call completion callback once
    if (!shouldAnimate) {
      if (!completedRef.current) {
        completedRef.current = true
        onAnimationComplete?.()
      }
      return
    }

    // Reset for new animation
    completedRef.current = false

    // Cancel any existing animation
    if (frameRef.current) {
      cancelAnimationFrame(frameRef.current)
    }

    const startTime = performance.now()
    const startValue = 0

    const animate = (currentTime: number) => {
      const elapsed = currentTime - startTime
      const progress = Math.min(elapsed / duration, 1)

      // Apply ease-out cubic easing
      const easeProgress = easeOutCubic(progress)
      const current = startValue + (targetValue - startValue) * easeProgress

      setDisplayValue(current)

      if (progress < 1) {
        frameRef.current = requestAnimationFrame(animate)
      } else {
        // Animation complete
        setDisplayValue(targetValue) // Ensure exact final value
        completedRef.current = true
        onAnimationComplete?.()
      }
    }

    frameRef.current = requestAnimationFrame(animate)

    // Cleanup on unmount or when dependencies change
    return () => {
      if (frameRef.current) {
        cancelAnimationFrame(frameRef.current)
      }
    }
  }, [targetValue, duration, shouldAnimate, onAnimationComplete])

  // For non-animated mode, always show the target value
  // For animated mode, show the animated display value
  const valueToShow = shouldAnimate ? displayValue : targetValue

  // Format the display value with the specified decimal places
  const formattedValue = valueToShow.toFixed(decimals)

  return (
    <span className={className} style={style} data-testid={testId} aria-live="polite">
      {formattedValue}
    </span>
  )
}

export default AnimatedNumber
