/**
 * PerformanceIndexCard Component
 * Story 6-2: Color-Coded Ranking Tiers
 * Story 6-3: Animated Rank Reveal
 * Story 6-4: Performance Index Historical Trends
 *
 * Dashboard card displaying the Performance Index score with tier badge.
 * - AC#1 (6-2): Prominent display of tier badge
 * - AC#2 (6-2): Score display with trend indicator
 * - AC#3 (6-2): Sector context information
 * - AC#5 (6-2): Loading and error states
 * - AC#1 (6-3): Score animates from 0 to final value in 1.5s
 * - AC#2 (6-3): Tier badge fades in after score animation
 * - AC#3 (6-3): Animation skipped when prefers-reduced-motion
 * - AC#4 (6-3): Animation does not replay on cache hit
 * - AC#2 (6-4): 12-month sparkline visualization
 * - AC#4 (6-4): TrendIndicator shows month-over-month change
 */

import { useState, useEffect, useMemo } from 'react'
import { motion } from 'framer-motion'
import { TierBadge } from './TierBadge'
import { AnimatedNumber } from './AnimatedNumber'
import { TrendIndicator } from './TrendIndicator'
import { PerformanceSparkline } from './PerformanceSparkline'
import { getTierFromScore, TIER_COLORS } from '../../config/tiers'
import { usePrefersReducedMotion } from '../../hooks/usePrefersReducedMotion'
import type { PerformanceIndexData, PerformanceIndexNotAvailable, PerformanceTier } from '../../types/performance'

/** Animation duration for score counter in milliseconds */
const ANIMATION_DURATION = 1500

/** Delay before tier badge fades in (after score animation) */
const TIER_FADE_DELAY = 1600

/** Duration for tier badge fade-in animation */
const TIER_FADE_DURATION = 0.5

/** Session storage key for tracking animation playback */
const ANIMATION_CACHE_KEY = 'performance_animation_played'

/**
 * Check if animation should play based on cached timestamp
 */
function shouldPlayAnimation(lastCalculated?: string): boolean {
  if (!lastCalculated) return true

  try {
    const cached = sessionStorage.getItem(ANIMATION_CACHE_KEY)
    if (!cached) return true

    const { timestamp } = JSON.parse(cached)
    return timestamp !== lastCalculated
  } catch {
    // If sessionStorage fails, default to playing animation
    return true
  }
}

/**
 * Mark animation as played in session storage
 */
function markAnimationPlayed(lastCalculated: string): void {
  try {
    sessionStorage.setItem(
      ANIMATION_CACHE_KEY,
      JSON.stringify({ timestamp: lastCalculated })
    )
  } catch {
    // Ignore sessionStorage errors (private browsing, etc.)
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

interface PerformanceIndexCardProps {
  /** Performance index data from API */
  data?: PerformanceIndexData | null
  /** Not available message from API */
  notAvailable?: PerformanceIndexNotAvailable | null
  /** Loading state */
  isLoading?: boolean
  /** Error state */
  error?: string | null
  /** Compact mode for sidebar/mobile */
  compact?: boolean
  /** Additional CSS classes */
  className?: string
  /** Control animation (default: true) */
  animate?: boolean
  /** For testing */
  'data-testid'?: string
}

/**
 * Loading skeleton for the card
 */
function LoadingSkeleton({ compact }: { compact: boolean }) {
  return (
    <div
      className={`bg-white rounded-lg shadow border border-gray-200 ${compact ? 'p-4' : 'p-6'} animate-pulse`}
      role="status"
      aria-label="Cargando índice de rendimiento"
    >
      <div className="flex items-center justify-between mb-4">
        <div className="h-4 bg-gray-200 rounded w-32" />
        <div className="h-6 bg-gray-200 rounded-full w-24" />
      </div>
      <div className="flex items-end space-x-4">
        <div className="h-12 bg-gray-200 rounded w-20" />
        <div className="h-4 bg-gray-200 rounded w-32" />
      </div>
      <div className="mt-4 pt-4 border-t border-gray-100">
        <div className="h-3 bg-gray-200 rounded w-40" />
      </div>
      <span className="sr-only">Cargando...</span>
    </div>
  )
}

/**
 * Error display state
 */
function ErrorState({ error, compact }: { error: string; compact: boolean }) {
  return (
    <div
      className={`bg-white rounded-lg shadow border border-red-200 ${compact ? 'p-4' : 'p-6'}`}
      role="alert"
      aria-live="polite"
    >
      <div className="flex items-center text-red-600 mb-2">
        <svg className="w-5 h-5 mr-2" fill="currentColor" viewBox="0 0 20 20" aria-hidden="true">
          <path
            fillRule="evenodd"
            d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7 4a1 1 0 11-2 0 1 1 0 012 0zm-1-9a1 1 0 00-1 1v4a1 1 0 102 0V6a1 1 0 00-1-1z"
            clipRule="evenodd"
          />
        </svg>
        <span className="font-medium">Error al cargar</span>
      </div>
      <p className="text-sm text-gray-600">{error}</p>
    </div>
  )
}

/**
 * Not available state - handles all not_available reasons from backend
 */
function NotAvailableState({ message, compact }: { message: string; compact: boolean }) {
  return (
    <div
      className={`bg-white rounded-lg shadow border border-gray-200 ${compact ? 'p-4' : 'p-6'}`}
      role="status"
    >
      <div className="flex items-center justify-between mb-4">
        <span className="text-sm font-medium text-gray-500">Índice de Rendimiento</span>
        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-amber-100 text-amber-800">
          No disponible
        </span>
      </div>
      <p className="text-gray-600 text-sm">{message}</p>
    </div>
  )
}

export function PerformanceIndexCard({
  data,
  notAvailable,
  isLoading = false,
  error = null,
  compact = false,
  className = '',
  animate = true,
  'data-testid': testId = 'performance-index-card',
}: PerformanceIndexCardProps) {
  // Check reduced motion preference
  const prefersReducedMotion = usePrefersReducedMotion()

  // Determine if we should animate (memoized to avoid recalculation)
  // Animation only plays when:
  // 1. animate prop is true (default)
  // 2. User doesn't prefer reduced motion
  // 3. Data hasn't been shown before (based on calculated_at timestamp)
  const shouldAnimate = useMemo(
    () => animate && !prefersReducedMotion && shouldPlayAnimation(data?.calculated_at),
    [animate, prefersReducedMotion, data?.calculated_at]
  )

  // State for tier badge visibility (controls fade-in)
  // Initialize based on whether animation should play
  const [showTier, setShowTier] = useState(() => !shouldAnimate)

  // Handle tier badge fade-in after score animation
  useEffect(() => {
    if (!data) return

    if (shouldAnimate) {
      // Wait for score animation to complete, then show tier badge
      const timer = setTimeout(() => {
        setShowTier(true)
        if (data.calculated_at) {
          markAnimationPlayed(data.calculated_at)
        }
      }, TIER_FADE_DELAY)

      return () => clearTimeout(timer)
    }
    // If not animating, initial state is already true via useState initializer
  }, [data, shouldAnimate])

  // Loading state
  if (isLoading) {
    return <LoadingSkeleton compact={compact} />
  }

  // Error state
  if (error) {
    return <ErrorState error={error} compact={compact} />
  }

  // Not available state (from backend)
  if (notAvailable) {
    return <NotAvailableState message={notAvailable.message_es} compact={compact} />
  }

  // No data state
  if (!data) {
    return <NotAvailableState message="No hay datos disponibles" compact={compact} />
  }

  // Insufficient data state (check is_sufficient_data flag)
  if (!data.is_sufficient_data) {
    return <NotAvailableState message="Se necesitan al menos 5 empresas en tu sector para calcular el índice." compact={compact} />
  }

  // Get tier information
  const tier: PerformanceTier = data.tier || getTierFromScore(data.score)

  // Calculate animation duration (0 if animations should be skipped)
  const animationDuration = shouldAnimate ? ANIMATION_DURATION : 0

  return (
    <div
      className={`bg-white rounded-lg shadow border border-gray-200 ${compact ? 'p-4' : 'p-6'} ${className}`}
      data-testid={testId}
    >
      {/* Header: Title + Tier Badge */}
      <div className="flex items-center justify-between mb-4">
        <span className="text-sm font-medium text-gray-500">Índice de Rendimiento</span>
        <motion.div
          initial={shouldAnimate ? { opacity: 0, y: 10 } : { opacity: 1, y: 0 }}
          animate={{
            opacity: showTier ? 1 : 0,
            y: showTier ? 0 : 10,
          }}
          transition={{ duration: TIER_FADE_DURATION }}
        >
          <TierBadge
            tier={tier}
            size={compact ? 'sm' : 'md'}
            variant={compact ? 'compact' : 'full'}
            data-testid={`${testId}-tier-badge`}
          />
        </motion.div>
      </div>

      {/* Score Display */}
      <div className="flex items-end space-x-4">
        <div className="flex items-baseline">
          <AnimatedNumber
            value={data.score}
            duration={animationDuration}
            decimals={0}
            className={`text-4xl font-bold`}
            style={{ color: TIER_COLORS[tier] }}
            data-testid={`${testId}-score`}
          />
          <span className="text-lg text-gray-400 ml-1">pts</span>
        </div>

        {/* Trend Indicator (Story 6-4 AC#4) */}
        <TrendIndicator
          trend={data.trend_direction ?? 'flat'}
          change={data.trend_pct}
          size="sm"
          showLabel={!compact}
          data-testid={`${testId}-trend`}
        />
      </div>

      {/* Historical Sparkline (Story 6-4 AC#2) - only show if history available */}
      {data.history && data.history.length >= 2 && !compact && (
        <div className="mt-4" data-testid={`${testId}-sparkline-container`}>
          <div className="flex items-center justify-between text-xs text-gray-500 mb-1">
            <span>Tendencia 12 meses</span>
            <span>{data.history.length} meses</span>
          </div>
          <PerformanceSparkline
            history={data.history}
            tier={tier}
            height={48}
            data-testid={`${testId}-sparkline`}
          />
        </div>
      )}

      {/* Score Progress Bar */}
      <div className="mt-4" role="progressbar" aria-valuenow={data.score} aria-valuemin={0} aria-valuemax={150}>
        <div className="w-full bg-gray-200 rounded-full h-2 overflow-hidden">
          <motion.div
            className={`h-2 rounded-full ${getTierBackgroundClass(tier)}`}
            initial={shouldAnimate ? { width: '0%' } : { width: `${Math.min((data.score / 150) * 100, 100)}%` }}
            animate={{ width: `${Math.min((data.score / 150) * 100, 100)}%` }}
            transition={{
              duration: shouldAnimate ? ANIMATION_DURATION / 1000 : 0,
              ease: [0.33, 1, 0.68, 1], // cubic-bezier for ease-out cubic
            }}
          />
        </div>
        <div className="flex justify-between text-xs text-gray-400 mt-1">
          <span>0</span>
          <span>50</span>
          <span>75</span>
          <span>90</span>
          <span>150+</span>
        </div>
      </div>

      {/* Sector Context */}
      <div className="mt-4 pt-4 border-t border-gray-100">
        <p className="text-xs text-gray-500">
          Comparado con <span className="font-medium text-gray-700">{data.sector.companies_count}</span> empresas en{' '}
          <span className="font-medium text-gray-700">{data.sector.name_es}</span>
        </p>
      </div>
    </div>
  )
}

export type { PerformanceIndexCardProps }
