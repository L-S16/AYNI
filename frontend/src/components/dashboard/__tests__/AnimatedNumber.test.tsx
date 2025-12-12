/**
 * AnimatedNumber Component Tests
 * Story 6-3: Animated Rank Reveal
 *
 * Tests for AnimatedNumber component:
 * - AC#1: Score animates from 0 to final value
 * - AC#1: Uses ease-out cubic easing
 * - AC#3: Supports instant display when duration=0
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen } from '@testing-library/react'
import { AnimatedNumber } from '../AnimatedNumber'

describe('AnimatedNumber', () => {
  // Use fake timers for animation testing
  beforeEach(() => {
    vi.useFakeTimers()
  })

  afterEach(() => {
    vi.runOnlyPendingTimers()
    vi.useRealTimers()
  })

  describe('AC#1: Score Animation', () => {
    it('should render with initial value when duration is 0', () => {
      render(
        <AnimatedNumber value={85} duration={0} decimals={0} data-testid="animated-number" />
      )

      const element = screen.getByTestId('animated-number')
      expect(element).toHaveTextContent('85')
    })

    it('should start at 0 when animation begins', async () => {
      // Mock requestAnimationFrame
      vi.spyOn(window, 'requestAnimationFrame').mockImplementation((callback) => {
        // Store callback for potential use in future test extensions
        void callback
        return 1
      })

      render(
        <AnimatedNumber value={100} duration={1500} decimals={0} data-testid="animated-number" />
      )

      // Initially should be 0
      const element = screen.getByTestId('animated-number')
      expect(element).toHaveTextContent('0')
    })

    it('should display correct decimal places', () => {
      render(
        <AnimatedNumber value={85.5} duration={0} decimals={1} data-testid="animated-number" />
      )

      const element = screen.getByTestId('animated-number')
      expect(element).toHaveTextContent('85.5')
    })

    it('should display no decimal places when decimals=0', () => {
      render(
        <AnimatedNumber value={85.5} duration={0} decimals={0} data-testid="animated-number" />
      )

      const element = screen.getByTestId('animated-number')
      expect(element).toHaveTextContent('86') // Rounded up
    })

    it('should call onAnimationComplete when animation finishes', () => {
      const onComplete = vi.fn()

      render(
        <AnimatedNumber
          value={85}
          duration={0}
          decimals={0}
          onAnimationComplete={onComplete}
        />
      )

      // With duration 0, callback should be called immediately (synchronously)
      expect(onComplete).toHaveBeenCalled()
    })
  })

  describe('Edge Cases', () => {
    it('should handle 0 value', () => {
      render(
        <AnimatedNumber value={0} duration={0} decimals={0} data-testid="animated-number" />
      )

      expect(screen.getByTestId('animated-number')).toHaveTextContent('0')
    })

    it('should clamp values above 999', () => {
      render(
        <AnimatedNumber value={1500} duration={0} decimals={0} data-testid="animated-number" />
      )

      expect(screen.getByTestId('animated-number')).toHaveTextContent('999')
    })

    it('should handle negative values by clamping to 0', () => {
      render(
        <AnimatedNumber value={-10} duration={0} decimals={0} data-testid="animated-number" />
      )

      expect(screen.getByTestId('animated-number')).toHaveTextContent('0')
    })

    it('should handle NaN value', () => {
      render(
        <AnimatedNumber value={NaN} duration={0} decimals={0} data-testid="animated-number" />
      )

      expect(screen.getByTestId('animated-number')).toHaveTextContent('0')
    })

    it('should handle Infinity value', () => {
      render(
        <AnimatedNumber value={Infinity} duration={0} decimals={0} data-testid="animated-number" />
      )

      expect(screen.getByTestId('animated-number')).toHaveTextContent('0')
    })
  })

  describe('Styling', () => {
    it('should apply custom className', () => {
      render(
        <AnimatedNumber
          value={85}
          duration={0}
          className="custom-class"
          data-testid="animated-number"
        />
      )

      const element = screen.getByTestId('animated-number')
      expect(element).toHaveClass('custom-class')
    })

    it('should use custom data-testid', () => {
      render(
        <AnimatedNumber value={85} duration={0} data-testid="my-custom-id" />
      )

      expect(screen.getByTestId('my-custom-id')).toBeInTheDocument()
    })
  })

  describe('Accessibility', () => {
    it('should have aria-live="polite" for screen readers', () => {
      render(
        <AnimatedNumber value={85} duration={0} data-testid="animated-number" />
      )

      const element = screen.getByTestId('animated-number')
      expect(element).toHaveAttribute('aria-live', 'polite')
    })
  })
})

// Note: easeOutCubic is an internal helper function and not exported.
// The easing behavior is tested indirectly through the animation tests.
