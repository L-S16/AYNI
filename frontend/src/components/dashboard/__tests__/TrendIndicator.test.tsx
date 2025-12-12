/**
 * TrendIndicator Component Tests
 * Story 6-4: Performance Index Historical Trends (AC#4)
 *
 * Tests for trend display:
 * - AC#4: Month-over-month trend indicator
 * - Direction icons (up/down/flat)
 * - Color coding (green/red/gray)
 * - Percentage display with sign
 * - Spanish localization
 * - Accessibility (aria-label)
 */

import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { TrendIndicator } from '../TrendIndicator'

describe('TrendIndicator', () => {
  describe('AC#4: Trend Direction Display', () => {
    it('should render upward trend with positive change', () => {
      render(
        <TrendIndicator
          trend="up"
          change={12.5}
          data-testid="trend-indicator"
        />
      )

      const indicator = screen.getByTestId('trend-indicator')
      expect(indicator).toBeInTheDocument()
      expect(indicator).toHaveTextContent('+12.5%')
    })

    it('should render downward trend with negative change', () => {
      render(
        <TrendIndicator
          trend="down"
          change={-8.3}
          data-testid="trend-indicator"
        />
      )

      const indicator = screen.getByTestId('trend-indicator')
      expect(indicator).toHaveTextContent('-8.3%')
    })

    it('should render flat trend with no change', () => {
      render(
        <TrendIndicator
          trend="flat"
          change={0}
          data-testid="trend-indicator"
        />
      )

      const indicator = screen.getByTestId('trend-indicator')
      expect(indicator).toHaveTextContent('Sin cambio')
    })

    it('should render flat trend when change is null', () => {
      render(
        <TrendIndicator
          trend="flat"
          change={null}
          data-testid="trend-indicator"
        />
      )

      const indicator = screen.getByTestId('trend-indicator')
      expect(indicator).toHaveTextContent('Sin cambio')
    })
  })

  describe('Color Coding', () => {
    it('should apply green color class for upward trend', () => {
      render(
        <TrendIndicator
          trend="up"
          change={5}
          data-testid="trend-indicator"
        />
      )

      const indicator = screen.getByTestId('trend-indicator')
      expect(indicator.className).toContain('text-green-600')
    })

    it('should apply red color class for downward trend', () => {
      render(
        <TrendIndicator
          trend="down"
          change={-5}
          data-testid="trend-indicator"
        />
      )

      const indicator = screen.getByTestId('trend-indicator')
      expect(indicator.className).toContain('text-red-600')
    })

    it('should apply gray color class for flat trend', () => {
      render(
        <TrendIndicator
          trend="flat"
          change={0}
          data-testid="trend-indicator"
        />
      )

      const indicator = screen.getByTestId('trend-indicator')
      expect(indicator.className).toContain('text-gray-500')
    })
  })

  describe('Label Display', () => {
    it('should show label by default', () => {
      render(
        <TrendIndicator
          trend="up"
          change={10}
          data-testid="trend-indicator"
        />
      )

      expect(screen.getByText(/vs. mes anterior/)).toBeInTheDocument()
    })

    it('should hide label when showLabel is false', () => {
      render(
        <TrendIndicator
          trend="up"
          change={10}
          showLabel={false}
          data-testid="trend-indicator"
        />
      )

      expect(screen.queryByText(/vs. mes anterior/)).not.toBeInTheDocument()
    })

    it('should use custom label when provided', () => {
      render(
        <TrendIndicator
          trend="up"
          change={10}
          label="vs. año anterior"
          data-testid="trend-indicator"
        />
      )

      expect(screen.getByText(/vs. año anterior/)).toBeInTheDocument()
    })
  })

  describe('Size Variants', () => {
    it('should apply small size classes', () => {
      render(
        <TrendIndicator
          trend="up"
          change={5}
          size="sm"
          data-testid="trend-indicator"
        />
      )

      const indicator = screen.getByTestId('trend-indicator')
      expect(indicator.className).toContain('text-xs')
    })

    it('should apply medium size classes (default)', () => {
      render(
        <TrendIndicator
          trend="up"
          change={5}
          size="md"
          data-testid="trend-indicator"
        />
      )

      const indicator = screen.getByTestId('trend-indicator')
      expect(indicator.className).toContain('text-sm')
    })

    it('should apply large size classes', () => {
      render(
        <TrendIndicator
          trend="up"
          change={5}
          size="lg"
          data-testid="trend-indicator"
        />
      )

      const indicator = screen.getByTestId('trend-indicator')
      expect(indicator.className).toContain('text-base')
    })
  })

  describe('Accessibility', () => {
    it('should have role="status" for screen readers', () => {
      render(
        <TrendIndicator
          trend="up"
          change={12.5}
          data-testid="trend-indicator"
        />
      )

      const indicator = screen.getByTestId('trend-indicator')
      expect(indicator).toHaveAttribute('role', 'status')
    })

    it('should have descriptive aria-label for upward trend', () => {
      render(
        <TrendIndicator
          trend="up"
          change={12.5}
          data-testid="trend-indicator"
        />
      )

      const indicator = screen.getByTestId('trend-indicator')
      expect(indicator).toHaveAttribute('aria-label', 'Puntaje subió 12.5% vs. mes anterior')
    })

    it('should have descriptive aria-label for downward trend', () => {
      render(
        <TrendIndicator
          trend="down"
          change={-8.3}
          data-testid="trend-indicator"
        />
      )

      const indicator = screen.getByTestId('trend-indicator')
      expect(indicator).toHaveAttribute('aria-label', 'Puntaje bajó 8.3% vs. mes anterior')
    })

    it('should have descriptive aria-label for flat trend', () => {
      render(
        <TrendIndicator
          trend="flat"
          change={0}
          data-testid="trend-indicator"
        />
      )

      const indicator = screen.getByTestId('trend-indicator')
      expect(indicator).toHaveAttribute('aria-label', 'Sin cambio respecto al mes anterior')
    })

    it('should hide icon from screen readers', () => {
      const { container } = render(
        <TrendIndicator
          trend="up"
          change={10}
          data-testid="trend-indicator"
        />
      )

      const icon = container.querySelector('svg')
      expect(icon).toHaveAttribute('aria-hidden', 'true')
    })
  })

  describe('Custom className', () => {
    it('should apply custom className', () => {
      render(
        <TrendIndicator
          trend="up"
          change={5}
          className="custom-trend-class"
          data-testid="trend-indicator"
        />
      )

      const indicator = screen.getByTestId('trend-indicator')
      expect(indicator.className).toContain('custom-trend-class')
    })
  })

  describe('Edge Cases', () => {
    it('should handle very small percentage changes', () => {
      render(
        <TrendIndicator
          trend="up"
          change={0.1}
          data-testid="trend-indicator"
        />
      )

      expect(screen.getByText(/\+0.1%/)).toBeInTheDocument()
    })

    it('should handle very large percentage changes', () => {
      render(
        <TrendIndicator
          trend="up"
          change={250.5}
          data-testid="trend-indicator"
        />
      )

      expect(screen.getByText(/\+250.5%/)).toBeInTheDocument()
    })

    it('should handle negative change with downward trend', () => {
      render(
        <TrendIndicator
          trend="down"
          change={-0.5}
          data-testid="trend-indicator"
        />
      )

      // Should show the negative sign from the value itself
      expect(screen.getByText(/-0.5%/)).toBeInTheDocument()
    })

    it('should format change to 1 decimal place', () => {
      render(
        <TrendIndicator
          trend="up"
          change={12.567}
          data-testid="trend-indicator"
        />
      )

      // Should round to 12.6%
      expect(screen.getByText(/\+12.6%/)).toBeInTheDocument()
    })
  })
})
