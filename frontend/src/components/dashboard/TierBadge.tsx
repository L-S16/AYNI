/**
 * TierBadge Component
 * Story 6-2: Color-Coded Ranking Tiers
 *
 * Displays the Performance Index tier with color-coded badge.
 * - AC#1: Four visual tiers (Top 10%, Top 25%, Top 50%, Rest)
 * - AC#2: Color scheme (Green, Blue, Amber, Grey)
 * - AC#3: Spanish labels with tooltip descriptions
 * - AC#4: WCAG 2.1 AA color contrast compliance
 */

import { TIER_CONFIG, type FrontendTierInfo } from '../../config/tiers'
import type { PerformanceTier } from '../../types/performance'

/**
 * Badge size variants
 */
type TierBadgeSize = 'sm' | 'md' | 'lg'

/**
 * Badge display variants
 * - full: Shows icon + label + description tooltip
 * - compact: Shows icon + short label
 * - inline: Shows colored dot + short label (for tables/lists)
 */
type TierBadgeVariant = 'full' | 'compact' | 'inline'

interface TierBadgeProps {
  /** Performance tier to display */
  tier: PerformanceTier
  /** Size variant */
  size?: TierBadgeSize
  /** Display variant */
  variant?: TierBadgeVariant
  /** Show tooltip with full description */
  showTooltip?: boolean
  /** Additional CSS classes */
  className?: string
  /** For testing */
  'data-testid'?: string
}

/**
 * Get icon SVG for a tier
 */
function TierIcon({ tier, className }: { tier: PerformanceTier; className?: string }) {
  const iconClass = className || 'w-4 h-4'

  switch (tier) {
    case 'top_10':
      // Trophy icon
      return (
        <svg className={iconClass} fill="currentColor" viewBox="0 0 20 20" aria-hidden="true">
          <path
            fillRule="evenodd"
            d="M10 2a1 1 0 011 1v1.323l3.954 1.582 1.599-.8a1 1 0 01.894 1.79l-1.233.616 1.738 5.42a1 1 0 01-.285 1.05A3.989 3.989 0 0115 15a3.989 3.989 0 01-2.667-1.019 1 1 0 01-.285-1.05l1.715-5.349L11 6.477V16h2a1 1 0 110 2H7a1 1 0 110-2h2V6.477L6.237 7.582l1.715 5.349a1 1 0 01-.285 1.05A3.989 3.989 0 015 15a3.989 3.989 0 01-2.667-1.019 1 1 0 01-.285-1.05l1.738-5.42-1.233-.617a1 1 0 01.894-1.788l1.599.799L9 4.323V3a1 1 0 011-1z"
            clipRule="evenodd"
          />
        </svg>
      )
    case 'top_25':
      // Trending up icon
      return (
        <svg className={iconClass} fill="currentColor" viewBox="0 0 20 20" aria-hidden="true">
          <path
            fillRule="evenodd"
            d="M12 7a1 1 0 011-1h4a1 1 0 011 1v4a1 1 0 11-2 0V8.414l-5.293 5.293a1 1 0 01-1.414 0L7 11.414l-4.293 4.293a1 1 0 01-1.414-1.414l5-5a1 1 0 011.414 0L10 11.586 14.586 7H13a1 1 0 01-1-1z"
            clipRule="evenodd"
          />
        </svg>
      )
    case 'top_50':
      // Minus/neutral icon
      return (
        <svg className={iconClass} fill="currentColor" viewBox="0 0 20 20" aria-hidden="true">
          <path
            fillRule="evenodd"
            d="M3 10a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1z"
            clipRule="evenodd"
          />
        </svg>
      )
    case 'rest':
      // Trending down icon
      return (
        <svg className={iconClass} fill="currentColor" viewBox="0 0 20 20" aria-hidden="true">
          <path
            fillRule="evenodd"
            d="M12 13a1 1 0 001 1h4a1 1 0 001-1v-4a1 1 0 10-2 0v2.586l-5.293-5.293a1 1 0 00-1.414 0L7 8.586 2.707 4.293a1 1 0 00-1.414 1.414l5 5a1 1 0 001.414 0L10 8.414 14.586 13H13a1 1 0 00-1 1z"
            clipRule="evenodd"
          />
        </svg>
      )
  }
}

/**
 * Get Tailwind CSS classes for background based on tier
 */
function getTierBackgroundClass(tier: PerformanceTier): string {
  switch (tier) {
    case 'top_10':
      return 'bg-green-500'
    case 'top_25':
      return 'bg-blue-500'
    case 'top_50':
      return 'bg-amber-500'
    case 'rest':
      return 'bg-gray-500'
  }
}

/**
 * Get Tailwind CSS classes for light background based on tier
 */
function getTierLightBackgroundClass(tier: PerformanceTier): string {
  switch (tier) {
    case 'top_10':
      return 'bg-green-50 text-green-700 border-green-200'
    case 'top_25':
      return 'bg-blue-50 text-blue-700 border-blue-200'
    case 'top_50':
      return 'bg-amber-50 text-amber-700 border-amber-200'
    case 'rest':
      return 'bg-gray-50 text-gray-700 border-gray-200'
  }
}

/**
 * Get size classes for badge
 */
function getSizeClasses(size: TierBadgeSize, variant: TierBadgeVariant): string {
  if (variant === 'inline') {
    switch (size) {
      case 'sm':
        return 'text-xs'
      case 'md':
        return 'text-sm'
      case 'lg':
        return 'text-base'
    }
  }

  switch (size) {
    case 'sm':
      return 'px-2 py-0.5 text-xs'
    case 'md':
      return 'px-2.5 py-1 text-sm'
    case 'lg':
      return 'px-3 py-1.5 text-base'
  }
}

/**
 * Get icon size classes
 */
function getIconSizeClass(size: TierBadgeSize): string {
  switch (size) {
    case 'sm':
      return 'w-3 h-3'
    case 'md':
      return 'w-4 h-4'
    case 'lg':
      return 'w-5 h-5'
  }
}

export function TierBadge({
  tier,
  size = 'md',
  variant = 'full',
  showTooltip = true,
  className = '',
  'data-testid': testId,
}: TierBadgeProps) {
  const tierInfo: FrontendTierInfo = TIER_CONFIG[tier]

  if (variant === 'inline') {
    // Inline variant: colored dot + short label
    return (
      <span
        className={`inline-flex items-center space-x-1.5 ${getSizeClasses(size, variant)} ${className}`}
        title={showTooltip ? tierInfo.label : undefined}
        data-testid={testId}
        role="status"
        aria-label={`Tier: ${tierInfo.label}`}
      >
        <span
          className={`inline-block rounded-full ${getTierBackgroundClass(tier)} ${
            size === 'sm' ? 'w-2 h-2' : size === 'md' ? 'w-2.5 h-2.5' : 'w-3 h-3'
          }`}
          aria-hidden="true"
        />
        <span className="font-medium text-gray-700">{tierInfo.label_short}</span>
      </span>
    )
  }

  // Full and compact variants
  const label = variant === 'full' ? tierInfo.label : tierInfo.label_short

  return (
    <span
      className={`inline-flex items-center rounded-full border font-medium ${getTierLightBackgroundClass(tier)} ${getSizeClasses(size, variant)} ${className}`}
      title={showTooltip && variant === 'compact' ? tierInfo.label : undefined}
      data-testid={testId}
      role="status"
      aria-label={`Tier: ${tierInfo.label}`}
    >
      <TierIcon tier={tier} className={`${getIconSizeClass(size)} mr-1.5`} />
      {label}
    </span>
  )
}

export type { TierBadgeSize, TierBadgeVariant }
