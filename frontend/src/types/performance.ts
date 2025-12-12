/**
 * Performance Index types for dashboard display
 * Story 6-2: Color-Coded Ranking Tiers
 * Story 6-4: Performance Index Historical Trends
 *
 * These types mirror the backend Pydantic schemas from:
 * - backend/app/schemas/analytics.py (PerformanceHistoryPoint, PerformanceIndexData, etc.)
 * - backend/app/services/performance.py (PerformanceService)
 */

/**
 * Performance tier classification
 * Maps to backend PerformanceTier enum
 * Values must match backend exactly: top_10, top_25, top_50, rest
 */
export type PerformanceTier =
  | 'top_10'
  | 'top_25'
  | 'top_50'
  | 'rest'

/**
 * Trend direction for score changes
 */
export type TrendDirection = 'up' | 'down' | 'flat'

/**
 * Tier metadata for display
 * Contains color, icon, and labels for visual presentation
 * Matches backend TierInfo schema
 */
export interface TierInfo {
  tier: PerformanceTier
  label_es: string // Spanish label: "Top 10%"
  label_en: string // English label: "Top 10%"
  color: string // Hex color: "#22c55e"
  position_text_es: string // "Estás en el top 10% de tu sector"
  position_text_en: string // "You're in the top 10% of your sector"
}

/**
 * Single point in 12-month performance history (Story 6-4 AC#1)
 * Maps to backend PerformanceHistoryPoint schema
 */
export interface PerformanceHistoryPoint {
  period_month: string // YYYY-MM-DD format (first day of month)
  score: number
  tier: PerformanceTier
}

/**
 * Sector information from API
 * Matches backend SectorInfo schema
 */
export interface SectorInfo {
  id: number
  code: string
  name_es: string
  name_en: string
  companies_count: number
}

/**
 * Performance index data from API
 * Includes current score, tier, trend, and 12-month history
 * Matches backend PerformanceIndexData schema exactly
 */
export interface PerformanceIndexData {
  company_id: number
  period_month: string // YYYY-MM-DD format
  score: number
  tier: PerformanceTier
  tier_info: TierInfo
  company_avg_revenue: number
  sector_avg_revenue: number
  companies_in_sector: number
  sector: SectorInfo
  history: PerformanceHistoryPoint[]
  trend_direction: TrendDirection | null
  trend_pct: number | null
  is_sufficient_data: boolean
  calculated_at: string // ISO datetime string
}

/**
 * Response when performance index is not available
 * Matches backend PerformanceIndexNotAvailable schema
 */
export interface PerformanceIndexNotAvailable {
  reason: 'no_sector_selected' | 'insufficient_sector_data' | 'no_company_data'
  message_es: string
  message_en: string
  action_required: string | null
}

/**
 * API response wrapper for performance index
 * Matches backend PerformanceIndexResponse schema
 */
export interface PerformanceIndexResponse {
  status: string
  data: PerformanceIndexData | null
  not_available: PerformanceIndexNotAvailable | null
  message?: string
}
