/**
 * Tier Configuration Tests
 * Story 6-2: Color-Coded Ranking Tiers
 *
 * Tests for tier configuration functions and constants
 * Updated to use backend tier names: top_10, top_25, top_50, rest
 */

import { describe, it, expect } from 'vitest'
import {
  TIER_CONFIG,
  getTierInfo,
  getTierColor,
  getTierFromScore,
  TIER_CSS_VARS,
} from '../tiers'

describe('TIER_CONFIG', () => {
  it('should have all four tiers defined', () => {
    expect(TIER_CONFIG.top_10).toBeDefined()
    expect(TIER_CONFIG.top_25).toBeDefined()
    expect(TIER_CONFIG.top_50).toBeDefined()
    expect(TIER_CONFIG.rest).toBeDefined()
  })

  it('should have correct colors per PRD FR5.4', () => {
    expect(TIER_CONFIG.top_10.color).toBe('#22c55e') // Green
    expect(TIER_CONFIG.top_25.color).toBe('#3b82f6') // Blue
    expect(TIER_CONFIG.top_50.color).toBe('#f59e0b') // Amber
    expect(TIER_CONFIG.rest.color).toBe('#6b7280') // Grey
  })

  it('should have non-overlapping score ranges', () => {
    // Top 10%: 90-150
    expect(TIER_CONFIG.top_10.min_score).toBe(90)
    expect(TIER_CONFIG.top_10.max_score).toBe(150)

    // Top 25%: 75-89
    expect(TIER_CONFIG.top_25.min_score).toBe(75)
    expect(TIER_CONFIG.top_25.max_score).toBe(89)
    expect(TIER_CONFIG.top_25.min_score).toBe(TIER_CONFIG.top_10.min_score - 15) // No gap

    // Top 50%: 50-74
    expect(TIER_CONFIG.top_50.min_score).toBe(50)
    expect(TIER_CONFIG.top_50.max_score).toBe(74)
    expect(TIER_CONFIG.top_50.max_score).toBe(TIER_CONFIG.top_25.min_score - 1) // No gap

    // Rest: 0-49
    expect(TIER_CONFIG.rest.min_score).toBe(0)
    expect(TIER_CONFIG.rest.max_score).toBe(49)
    expect(TIER_CONFIG.rest.max_score).toBe(TIER_CONFIG.top_50.min_score - 1) // No gap
  })

  it('should have Spanish labels', () => {
    expect(TIER_CONFIG.top_10.label).toBe('Top 10%')
    expect(TIER_CONFIG.top_10.label_short).toBe('Top 10%')

    expect(TIER_CONFIG.top_25.label).toBe('Top 25%')
    expect(TIER_CONFIG.top_25.label_short).toBe('Top 25%')

    expect(TIER_CONFIG.top_50.label).toBe('Top 50%')
    expect(TIER_CONFIG.top_50.label_short).toBe('Top 50%')

    expect(TIER_CONFIG.rest.label).toBe('Por debajo del promedio')
    expect(TIER_CONFIG.rest.label_short).toBe('Por mejorar')
  })

  it('should have icons for each tier', () => {
    expect(TIER_CONFIG.top_10.icon).toBe('trophy')
    expect(TIER_CONFIG.top_25.icon).toBe('trending-up')
    expect(TIER_CONFIG.top_50.icon).toBe('minus')
    expect(TIER_CONFIG.rest.icon).toBe('trending-down')
  })
})

describe('getTierInfo', () => {
  it('should return correct info for top_10 tier', () => {
    const info = getTierInfo('top_10')
    expect(info.tier).toBe('top_10')
    expect(info.color).toBe('#22c55e')
    expect(info.label).toBe('Top 10%')
  })

  it('should return correct info for top_25 tier', () => {
    const info = getTierInfo('top_25')
    expect(info.tier).toBe('top_25')
    expect(info.color).toBe('#3b82f6')
  })

  it('should return correct info for top_50 tier', () => {
    const info = getTierInfo('top_50')
    expect(info.tier).toBe('top_50')
    expect(info.color).toBe('#f59e0b')
  })

  it('should return correct info for rest tier', () => {
    const info = getTierInfo('rest')
    expect(info.tier).toBe('rest')
    expect(info.color).toBe('#6b7280')
  })
})

describe('getTierColor', () => {
  it('should return green for top_10', () => {
    expect(getTierColor('top_10')).toBe('#22c55e')
  })

  it('should return blue for top_25', () => {
    expect(getTierColor('top_25')).toBe('#3b82f6')
  })

  it('should return amber for top_50', () => {
    expect(getTierColor('top_50')).toBe('#f59e0b')
  })

  it('should return grey for rest', () => {
    expect(getTierColor('rest')).toBe('#6b7280')
  })
})

describe('getTierFromScore', () => {
  describe('top_10 tier (90+)', () => {
    it('should return top_10 for score 90', () => {
      expect(getTierFromScore(90)).toBe('top_10')
    })

    it('should return top_10 for score 100', () => {
      expect(getTierFromScore(100)).toBe('top_10')
    })

    it('should return top_10 for score 150', () => {
      expect(getTierFromScore(150)).toBe('top_10')
    })

    it('should return top_10 for scores above 150', () => {
      expect(getTierFromScore(175)).toBe('top_10')
      expect(getTierFromScore(200)).toBe('top_10')
    })
  })

  describe('top_25 tier (75-89)', () => {
    it('should return top_25 for score 75', () => {
      expect(getTierFromScore(75)).toBe('top_25')
    })

    it('should return top_25 for score 82', () => {
      expect(getTierFromScore(82)).toBe('top_25')
    })

    it('should return top_25 for score 89', () => {
      expect(getTierFromScore(89)).toBe('top_25')
    })
  })

  describe('top_50 tier (50-74)', () => {
    it('should return top_50 for score 50', () => {
      expect(getTierFromScore(50)).toBe('top_50')
    })

    it('should return top_50 for score 62', () => {
      expect(getTierFromScore(62)).toBe('top_50')
    })

    it('should return top_50 for score 74', () => {
      expect(getTierFromScore(74)).toBe('top_50')
    })
  })

  describe('rest tier (0-49)', () => {
    it('should return rest for score 0', () => {
      expect(getTierFromScore(0)).toBe('rest')
    })

    it('should return rest for score 25', () => {
      expect(getTierFromScore(25)).toBe('rest')
    })

    it('should return rest for score 49', () => {
      expect(getTierFromScore(49)).toBe('rest')
    })

    it('should return rest for negative scores', () => {
      expect(getTierFromScore(-5)).toBe('rest')
    })
  })

  describe('boundary conditions', () => {
    it('should handle boundary at 90 correctly', () => {
      expect(getTierFromScore(89.9)).toBe('top_25')
      expect(getTierFromScore(90)).toBe('top_10')
    })

    it('should handle boundary at 75 correctly', () => {
      expect(getTierFromScore(74.9)).toBe('top_50')
      expect(getTierFromScore(75)).toBe('top_25')
    })

    it('should handle boundary at 50 correctly', () => {
      expect(getTierFromScore(49.9)).toBe('rest')
      expect(getTierFromScore(50)).toBe('top_50')
    })
  })
})

describe('TIER_CSS_VARS', () => {
  it('should have CSS variable names for all tiers', () => {
    expect(TIER_CSS_VARS.top_10).toBe('--tier-top-10')
    expect(TIER_CSS_VARS.top_25).toBe('--tier-top-25')
    expect(TIER_CSS_VARS.top_50).toBe('--tier-top-50')
    expect(TIER_CSS_VARS.rest).toBe('--tier-rest')
  })
})
