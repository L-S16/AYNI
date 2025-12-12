/**
 * Tier configuration for Performance Index
 * Story 6-2: Color-Coded Ranking Tiers
 *
 * This configuration mirrors the backend TIER_CONFIG from:
 * - backend/app/services/performance.py
 *
 * Tier names match backend exactly: top_10, top_25, top_50, rest
 *
 * Colors follow PRD FR5.4:
 * - Top 10% (90+): Green (#22c55e) - Tailwind green-500
 * - Top 25% (75-89): Blue (#3b82f6) - Tailwind blue-500
 * - Top 50% (50-74): Amber (#f59e0b) - Tailwind amber-500
 * - Rest (<50): Grey (#6b7280) - Tailwind gray-500
 */

import type { PerformanceTier } from '../types/performance'

/**
 * Frontend TierInfo for UI display
 * Different from backend TierInfo - includes icon and score ranges
 */
export interface FrontendTierInfo {
  tier: PerformanceTier
  label: string // Full Spanish label
  label_short: string // Short Spanish label
  color: string // Hex color
  icon: string // Icon identifier
  min_score: number
  max_score: number
}

/**
 * Complete tier configuration with Spanish labels
 * Used by TierBadge and PerformanceIndexCard components
 */
export const TIER_CONFIG: Record<PerformanceTier, FrontendTierInfo> = {
  top_10: {
    tier: 'top_10',
    label: 'Top 10%',
    label_short: 'Top 10%',
    color: '#22c55e', // green-500
    icon: 'trophy',
    min_score: 90,
    max_score: 150,
  },
  top_25: {
    tier: 'top_25',
    label: 'Top 25%',
    label_short: 'Top 25%',
    color: '#3b82f6', // blue-500
    icon: 'trending-up',
    min_score: 75,
    max_score: 89,
  },
  top_50: {
    tier: 'top_50',
    label: 'Top 50%',
    label_short: 'Top 50%',
    color: '#f59e0b', // amber-500
    icon: 'minus',
    min_score: 50,
    max_score: 74,
  },
  rest: {
    tier: 'rest',
    label: 'Por debajo del promedio',
    label_short: 'Por mejorar',
    color: '#6b7280', // gray-500
    icon: 'trending-down',
    min_score: 0,
    max_score: 49,
  },
} as const

/**
 * Get tier info for a given tier key
 * @param tier - The performance tier
 * @returns FrontendTierInfo object with color, label, and icon
 */
export function getTierInfo(tier: PerformanceTier): FrontendTierInfo {
  return TIER_CONFIG[tier]
}

/**
 * Get tier color for a given tier
 * @param tier - The performance tier
 * @returns Hex color string
 */
export function getTierColor(tier: PerformanceTier): string {
  return TIER_CONFIG[tier].color
}

/**
 * Determine tier from a score
 * @param score - Performance score (0-150+)
 * @returns The corresponding PerformanceTier
 */
export function getTierFromScore(score: number): PerformanceTier {
  if (score >= 90) return 'top_10'
  if (score >= 75) return 'top_25'
  if (score >= 50) return 'top_50'
  return 'rest'
}

/**
 * CSS custom property names for tier colors
 * Use these when referencing colors via CSS variables
 */
export const TIER_CSS_VARS = {
  top_10: '--tier-top-10',
  top_25: '--tier-top-25',
  top_50: '--tier-top-50',
  rest: '--tier-rest',
} as const

/**
 * Direct color lookup by tier
 * Use this for inline styles instead of dynamic class names
 */
export const TIER_COLORS: Record<PerformanceTier, string> = {
  top_10: '#22c55e',
  top_25: '#3b82f6',
  top_50: '#f59e0b',
  rest: '#6b7280',
} as const
