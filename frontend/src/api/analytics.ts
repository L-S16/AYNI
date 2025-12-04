/**
 * Analytics API client for dashboard data
 * Story 3.6: Multi-Location Dashboard View Toggle
 */

import { apiClient } from './client'

export interface DashboardMetrics {
  revenue: number
  transaction_count: number
  avg_transaction: number
  growth_pct: number
}

export interface LocationMetrics {
  id: number
  name: string
  is_primary: boolean
  revenue: number
  transaction_count: number
  avg_transaction: number
  growth_pct: number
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
