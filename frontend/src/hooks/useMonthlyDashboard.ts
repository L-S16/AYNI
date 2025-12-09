/**
 * React Query hook for monthly dashboard data
 * Story 5.4: Monthly Dashboard Frontend UI (Task 1.3)
 *
 * Provides data fetching with caching for the monthly dashboard view.
 * - Stale time: 5 minutes (data is considered fresh)
 * - Cache time: 30 minutes (data is kept in cache)
 * - Auto refetch on window focus
 */

import { useQuery } from '@tanstack/react-query'
import type { UseQueryResult } from '@tanstack/react-query'
import {
  getMonthlyDashboardData,
  type MonthlyDashboardData,
} from '../api/analytics'

export interface UseMonthlyDashboardOptions {
  companyId: number | undefined
  year: number
  month: number
  locationId?: number | null
  enabled?: boolean
}

/**
 * Hook for fetching monthly dashboard data (AC#1, AC#6, AC#7)
 *
 * @param options - Hook options with companyId, year, month, and locationId
 * @returns React Query result with monthly dashboard data
 *
 * @example
 * ```tsx
 * const { data, isLoading, error } = useMonthlyDashboard({
 *   companyId: 123,
 *   year: 2025,
 *   month: 12,
 * })
 * ```
 */
export function useMonthlyDashboard({
  companyId,
  year,
  month,
  locationId,
  enabled = true,
}: UseMonthlyDashboardOptions): UseQueryResult<MonthlyDashboardData, Error> {
  return useQuery({
    queryKey: ['monthly-dashboard', companyId, year, month, locationId],
    queryFn: async () => {
      if (!companyId) {
        throw new Error('Company ID is required')
      }
      if (!year || !month) {
        throw new Error('Year and month are required')
      }
      const response = await getMonthlyDashboardData(companyId, year, month, locationId)
      return response.data
    },
    enabled: enabled && !!companyId && !!year && month >= 1 && month <= 12,
    staleTime: 5 * 60 * 1000, // 5 minutes - data is considered fresh
    gcTime: 30 * 60 * 1000, // 30 minutes - keep in cache (formerly cacheTime)
    refetchOnWindowFocus: true,
    retry: 2,
  })
}

/**
 * Get cache key for monthly dashboard data
 * Useful for cache invalidation
 */
export function getMonthlyDashboardQueryKey(
  companyId: number,
  year: number,
  month: number,
  locationId?: number | null
): (string | number | null | undefined)[] {
  return ['monthly-dashboard', companyId, year, month, locationId]
}
