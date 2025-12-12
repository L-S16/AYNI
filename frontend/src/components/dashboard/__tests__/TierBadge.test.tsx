/**
 * TierBadge Component Tests
 * Story 6-2: Color-Coded Ranking Tiers
 *
 * Tests for all AC requirements:
 * - AC#1: Four visual tiers (Top 10%, Top 25%, Top 50%, Rest)
 * - AC#2: Color scheme (Green, Blue, Amber, Grey)
 * - AC#3: Spanish labels with tooltip descriptions
 * - AC#4: WCAG 2.1 AA color contrast compliance (visual verification)
 *
 * Updated to use backend tier names: top_10, top_25, top_50, rest
 */

import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { TierBadge } from '../TierBadge'
import { TIER_CONFIG } from '../../../config/tiers'

describe('TierBadge', () => {
  describe('AC#1: Four Visual Tiers', () => {
    it('should render top_10 tier badge', () => {
      render(<TierBadge tier="top_10" data-testid="tier-badge" />)

      const badge = screen.getByTestId('tier-badge')
      expect(badge).toBeInTheDocument()
      expect(badge).toHaveAttribute('role', 'status')
    })

    it('should render top_25 tier badge', () => {
      render(<TierBadge tier="top_25" data-testid="tier-badge" />)

      const badge = screen.getByTestId('tier-badge')
      expect(badge).toBeInTheDocument()
    })

    it('should render top_50 tier badge', () => {
      render(<TierBadge tier="top_50" data-testid="tier-badge" />)

      const badge = screen.getByTestId('tier-badge')
      expect(badge).toBeInTheDocument()
    })

    it('should render rest tier badge', () => {
      render(<TierBadge tier="rest" data-testid="tier-badge" />)

      const badge = screen.getByTestId('tier-badge')
      expect(badge).toBeInTheDocument()
    })
  })

  describe('AC#2: Color Scheme', () => {
    it('should apply green color for top_10 tier', () => {
      render(<TierBadge tier="top_10" data-testid="tier-badge" />)

      const badge = screen.getByTestId('tier-badge')
      expect(badge.className).toContain('green')
    })

    it('should apply blue color for top_25 tier', () => {
      render(<TierBadge tier="top_25" data-testid="tier-badge" />)

      const badge = screen.getByTestId('tier-badge')
      expect(badge.className).toContain('blue')
    })

    it('should apply amber color for top_50 tier', () => {
      render(<TierBadge tier="top_50" data-testid="tier-badge" />)

      const badge = screen.getByTestId('tier-badge')
      expect(badge.className).toContain('amber')
    })

    it('should apply gray color for rest tier', () => {
      render(<TierBadge tier="rest" data-testid="tier-badge" />)

      const badge = screen.getByTestId('tier-badge')
      expect(badge.className).toContain('gray')
    })
  })

  describe('AC#3: Spanish Labels', () => {
    it('should display label for top_10 in full variant', () => {
      render(<TierBadge tier="top_10" variant="full" />)

      expect(screen.getByText('Top 10%')).toBeInTheDocument()
    })

    it('should display label for top_25 in full variant', () => {
      render(<TierBadge tier="top_25" variant="full" />)

      expect(screen.getByText('Top 25%')).toBeInTheDocument()
    })

    it('should display label for top_50 in full variant', () => {
      render(<TierBadge tier="top_50" variant="full" />)

      expect(screen.getByText('Top 50%')).toBeInTheDocument()
    })

    it('should display Spanish label for rest in full variant', () => {
      render(<TierBadge tier="rest" variant="full" />)

      expect(screen.getByText('Por debajo del promedio')).toBeInTheDocument()
    })

    it('should display short label in compact variant', () => {
      render(<TierBadge tier="top_10" variant="compact" />)

      expect(screen.getByText('Top 10%')).toBeInTheDocument()
    })

    it('should display short Spanish label for all tiers in compact variant', () => {
      const { rerender } = render(<TierBadge tier="top_25" variant="compact" />)
      expect(screen.getByText('Top 25%')).toBeInTheDocument()

      rerender(<TierBadge tier="top_50" variant="compact" />)
      expect(screen.getByText('Top 50%')).toBeInTheDocument()

      rerender(<TierBadge tier="rest" variant="compact" />)
      expect(screen.getByText('Por mejorar')).toBeInTheDocument()
    })

    it('should have tooltip with full description in compact variant', () => {
      render(<TierBadge tier="top_10" variant="compact" showTooltip={true} />)

      const badge = screen.getByRole('status')
      expect(badge).toHaveAttribute('title', 'Top 10%')
    })
  })

  describe('Size Variants', () => {
    it('should apply small size classes', () => {
      render(<TierBadge tier="top_10" size="sm" data-testid="tier-badge" />)

      const badge = screen.getByTestId('tier-badge')
      expect(badge.className).toContain('text-xs')
    })

    it('should apply medium size classes (default)', () => {
      render(<TierBadge tier="top_10" size="md" data-testid="tier-badge" />)

      const badge = screen.getByTestId('tier-badge')
      expect(badge.className).toContain('text-sm')
    })

    it('should apply large size classes', () => {
      render(<TierBadge tier="top_10" size="lg" data-testid="tier-badge" />)

      const badge = screen.getByTestId('tier-badge')
      expect(badge.className).toContain('text-base')
    })
  })

  describe('Variant: inline', () => {
    it('should render inline variant with colored dot', () => {
      const { container } = render(<TierBadge tier="top_10" variant="inline" />)

      // Check for dot element (span with rounded-full and bg-green)
      const dot = container.querySelector('.rounded-full.bg-green-500')
      expect(dot).toBeInTheDocument()
    })

    it('should display short label in inline variant', () => {
      render(<TierBadge tier="top_10" variant="inline" />)

      expect(screen.getByText('Top 10%')).toBeInTheDocument()
    })
  })

  describe('Accessibility', () => {
    it('should have role="status" for screen readers', () => {
      render(<TierBadge tier="top_10" />)

      expect(screen.getByRole('status')).toBeInTheDocument()
    })

    it('should have aria-label with tier description', () => {
      render(<TierBadge tier="top_10" />)

      const badge = screen.getByRole('status')
      expect(badge).toHaveAttribute('aria-label', 'Tier: Top 10%')
    })

    it('should hide icon from screen readers', () => {
      const { container } = render(<TierBadge tier="top_10" />)

      const icon = container.querySelector('svg')
      expect(icon).toHaveAttribute('aria-hidden', 'true')
    })
  })

  describe('Custom className', () => {
    it('should apply custom className', () => {
      render(<TierBadge tier="top_10" className="custom-class" data-testid="tier-badge" />)

      const badge = screen.getByTestId('tier-badge')
      expect(badge.className).toContain('custom-class')
    })
  })
})

// Note: getTierBackgroundClass and getTierLightBackgroundClass are internal helper functions.
// Their behavior is tested indirectly through TierBadge component tests above.

describe('TIER_CONFIG', () => {
  it('should have all required tier configurations', () => {
    expect(TIER_CONFIG.top_10).toBeDefined()
    expect(TIER_CONFIG.top_25).toBeDefined()
    expect(TIER_CONFIG.top_50).toBeDefined()
    expect(TIER_CONFIG.rest).toBeDefined()
  })

  it('should have correct score ranges', () => {
    expect(TIER_CONFIG.top_10.min_score).toBe(90)
    expect(TIER_CONFIG.top_10.max_score).toBe(150)

    expect(TIER_CONFIG.top_25.min_score).toBe(75)
    expect(TIER_CONFIG.top_25.max_score).toBe(89)

    expect(TIER_CONFIG.top_50.min_score).toBe(50)
    expect(TIER_CONFIG.top_50.max_score).toBe(74)

    expect(TIER_CONFIG.rest.min_score).toBe(0)
    expect(TIER_CONFIG.rest.max_score).toBe(49)
  })

  it('should have hex colors for all tiers', () => {
    expect(TIER_CONFIG.top_10.color).toMatch(/^#[0-9a-fA-F]{6}$/)
    expect(TIER_CONFIG.top_25.color).toMatch(/^#[0-9a-fA-F]{6}$/)
    expect(TIER_CONFIG.top_50.color).toMatch(/^#[0-9a-fA-F]{6}$/)
    expect(TIER_CONFIG.rest.color).toMatch(/^#[0-9a-fA-F]{6}$/)
  })
})
