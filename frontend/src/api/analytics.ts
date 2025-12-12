/**
 * Analytics API client for dashboard data
 * Story 3.6: Multi-Location Dashboard View Toggle
 * Story 5.2: Annual Dashboard Frontend UI
 * Story 6-4: Performance Index Historical Trends
 */

import { apiClient } from './client'
import type { PerformanceIndexData, PerformanceIndexResponse } from '../types/performance'

export interface DashboardMetrics {
  revenue: number
  transaction_count: number
  avg_transaction: number
  growth_pct: number
}

// =============================================================================
// Story 5.2: Annual Dashboard Types
// =============================================================================

/**
 * Alert level for growth metrics
 * - success: growth_pct >= 0 (✅)
 * - warning: -10 <= growth_pct < 0 (⚠️)
 * - critical: growth_pct < -10 (❌)
 */
export type AlertLevel = 'success' | 'warning' | 'critical'

/**
 * Direction of change/growth
 */
export type ChangeDirection = 'up' | 'down' | 'flat'

/**
 * Dashboard view type for API parameter
 */
export type DashboardView = 'annual' | 'monthly' | 'daily'

/**
 * Monthly card data in annual dashboard (AC#2)
 */
export interface MonthlyCardData {
  month: number // 1-12
  month_name: string // Spanish: Enero, Febrero, etc.
  revenue: number
  revenue_formatted: string // Chilean currency: $2.500.000
  transaction_count: number
  avg_transaction: number
  growth_pct: number | null // null if no previous data
  growth_direction: ChangeDirection | null
  alert_level: AlertLevel
  has_data: boolean
}

/**
 * Summary metric card in dashboard (AC#3)
 */
export interface DashboardSummaryMetric {
  key: string // 'total_annual_revenue', 'annual_growth', 'avg_monthly_revenue'
  label: string // Spanish: 'Ingresos Anuales'
  value: number
  formatted: string // Chilean currency: $30.000.000
  change_pct: number | null
  change_direction: ChangeDirection | null
  alert_level: AlertLevel
  tooltip_key: string | null
}

/**
 * Location summary in annual dashboard (AC#5)
 */
export interface LocationSummary {
  id: number
  name: string
  is_primary: boolean
  revenue: number
  revenue_pct: number // Percentage of total company revenue
}

/**
 * Annual dashboard response data (AC#1, AC#2, AC#3, AC#5)
 */
export interface AnnualDashboardData {
  company_id: number
  company_name: string
  year: number
  summary: DashboardSummaryMetric[]
  months: MonthlyCardData[]
  locations: LocationSummary[] | null
  location_id: number | null
  last_updated: string // ISO datetime
  data_source: string
}

/**
 * Wrapped API response for annual dashboard
 */
export interface AnnualDashboardResponse {
  status: string
  data: AnnualDashboardData
  message?: string
}

export interface LocationMetrics {
  id: number
  name: string
  is_primary: boolean
  revenue: number
  transaction_count: number
  avg_transaction: number
  growth_pct: number | null // null when no previous year data for comparison
}

export interface DashboardData {
  company_id: number
  location_id: number | null
  location_count: number
  location_name: string | null
  metrics: DashboardMetrics
  location_breakdown: LocationMetrics[] | null
}

export interface DashboardResponse {
  status: string
  data: DashboardData
  message?: string
}

/**
 * Get dashboard data for company or specific location (AC#1, AC#2, AC#4)
 *
 * @param companyId - Company ID
 * @param locationId - Optional location ID for filtered view
 * @returns Dashboard data with metrics and optional location breakdown
 */
export async function getDashboardData(
  companyId: number,
  locationId?: number | null
): Promise<DashboardResponse> {
  const params = new URLSearchParams({ company_id: companyId.toString() })

  if (locationId) {
    params.append('location_id', locationId.toString())
  }

  const response = await apiClient.get<DashboardResponse>(
    `/analytics/dashboard?${params.toString()}`
  )

  return response.data
}

// =============================================================================
// Story 5.2: Annual Dashboard API Functions
// =============================================================================

/**
 * Get annual dashboard data with 12 monthly cards and summary metrics (AC#1, AC#7)
 *
 * @param companyId - Company ID
 * @param year - Year for dashboard data (defaults to current year)
 * @param locationId - Optional location ID for filtered view
 * @returns Annual dashboard data with months and summary metrics
 */
export async function getAnnualDashboardData(
  companyId: number,
  year?: number,
  locationId?: number | null
): Promise<AnnualDashboardResponse> {
  const params = new URLSearchParams({
    company_id: companyId.toString(),
  })

  if (year) {
    params.append('year', year.toString())
  }

  if (locationId) {
    params.append('location_id', locationId.toString())
  }

  const response = await apiClient.get<AnnualDashboardResponse>(
    `/analytics/dashboard/annual?${params.toString()}`
  )

  return response.data
}

/**
 * Get available years for the year selector (AC#7)
 * Returns years from company's first data year to current year
 *
 * @param companyId - Company ID
 * @returns Array of available years
 */
// eslint-disable-next-line @typescript-eslint/no-unused-vars
export async function getAvailableYears(_companyId: number): Promise<number[]> {
  // For now, return current year and 2 previous years as default
  // TODO: Call backend endpoint with companyId to get actual data years
  const currentYear = new Date().getFullYear()
  return [currentYear, currentYear - 1, currentYear - 2]
}

// =============================================================================
// Story 5.4: Monthly Dashboard Types (Task 1.2)
// =============================================================================

/**
 * Daily data point in monthly dashboard (AC#2)
 * Represents one day of the month with metrics.
 */
export interface DailyDataPoint {
  date: string // YYYY-MM-DD format
  day_of_week: string // Spanish: Lunes, Martes, etc.
  revenue: number
  revenue_formatted: string // Chilean currency: $150.000
  transactions: number
  avg_ticket: number
  vs_prev_day_pct: number | null // Percentage change vs previous day
  alert_level: AlertLevel
  has_data: boolean
}

/**
 * Product performance in monthly dashboard (AC#3)
 * Top 10 products by revenue for the month.
 */
export interface ProductPerformance {
  rank: number // 1-10
  product_name: string
  quantity_sold: number
  revenue: number
  revenue_formatted: string // Chilean currency
  revenue_pct: number // Percentage of total monthly revenue
}

/**
 * Location comparison data in monthly dashboard (AC#4)
 * Each item represents one location's performance for the month.
 */
export interface LocationMonthlyData {
  location_id: number
  name: string
  revenue: number
  revenue_formatted: string
  transactions: number
  growth_pct: number | null
  rank: number
}

/**
 * Year-over-year monthly comparison (AC#5)
 * Compares current month to same month in previous year.
 */
export interface MonthlyComparison {
  previous_year_revenue: number
  previous_year_formatted: string
  change_pct: number
  change_direction: ChangeDirection
}

/**
 * Monthly dashboard data (AC#1-6, AC#8)
 * Contains daily data points, top products, and optional location breakdown.
 */
export interface MonthlyDashboardData {
  company_id: number
  company_name: string
  year: number
  month: number // 1-12
  month_name: string // Spanish: Enero, Febrero, etc.
  summary: DashboardSummaryMetric[]
  daily_data: DailyDataPoint[]
  top_products: ProductPerformance[]
  location_comparison: LocationMonthlyData[] | null
  vs_last_year: MonthlyComparison | null
  location_id: number | null
  last_updated: string // ISO datetime
  data_source: string
}

/**
 * Wrapped API response for monthly dashboard
 */
export interface MonthlyDashboardResponse {
  status: string
  data: MonthlyDashboardData
  message?: string
}

// =============================================================================
// Story 5.4: Monthly Dashboard API Functions (Task 1.1)
// =============================================================================

/**
 * Get monthly dashboard data with daily revenue chart and top products (AC#1, AC#7)
 *
 * @param companyId - Company ID
 * @param year - Year for dashboard data
 * @param month - Month number (1-12)
 * @param locationId - Optional location ID for filtered view
 * @returns Monthly dashboard data with daily data and top products
 */
export async function getMonthlyDashboardData(
  companyId: number,
  year: number,
  month: number,
  locationId?: number | null
): Promise<MonthlyDashboardResponse> {
  const params = new URLSearchParams({
    company_id: companyId.toString(),
    year: year.toString(),
    month: month.toString(),
  })

  if (locationId) {
    params.append('location_id', locationId.toString())
  }

  const response = await apiClient.get<MonthlyDashboardResponse>(
    `/analytics/dashboard/monthly?${params.toString()}`
  )

  return response.data
}

// =============================================================================
// Story 6-4: Performance Index API Functions
// =============================================================================

/**
 * Get performance index data for a company (AC#1-4)
 *
 * Returns:
 * - Current score and tier
 * - 12-month history for sparkline
 * - Trend direction (up/down/flat)
 * - Change vs last month percentage
 * - Sector context (name, company count)
 *
 * @param companyId - Company ID
 * @returns Performance index data with history and trend
 */
export async function getPerformanceIndexData(
  companyId: number
): Promise<PerformanceIndexResponse> {
  const params = new URLSearchParams({
    company_id: companyId.toString(),
  })

  const response = await apiClient.get<PerformanceIndexResponse>(
    `/analytics/performance-index?${params.toString()}`
  )

  return response.data
}

// Re-export performance types for convenience
export type { PerformanceIndexData, PerformanceIndexResponse }
