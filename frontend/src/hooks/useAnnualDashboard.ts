/**
 * React Query hook for annual dashboard data
 * Story 5.2: Annual Dashboard Frontend UI (Task 1.3)
 *
 * Provides data fetching with caching for the annual dashboard view.
 * - Stale time: 5 minutes (data is considered fresh)
 * - Cache time: 30 minutes (data is kept in cache)
 * - Auto refetch on window focus
 */

import { useQuery } from '@tanstack/react-query'
import type { UseQueryResult } from '@tanstack/react-query'
import {
  getAnnualDashboardData,
  type AnnualDashboardData,
} from '../api/analytics'

export interface UseAnnualDashboardOptions {
  companyId: number | undefined
  year?: number
  locationId?: number | null
  enabled?: boolean
}

/**
 * Hook for fetching annual dashboard data (AC#1, AC#6, AC#7)
 *
 * @param options - Hook options with companyId, year, and locationId
 * @returns React Query result with annual dashboard data
 *
 * @example
 * ```tsx
 * const { data, isLoading, error } = useAnnualDashboard({
 *   companyId: 123,
 *   year: 2024,
 * })
 * ```
 */
export function useAnnualDashboard({
  companyId,
  year,
  locationId,
  enabled = true,
}: UseAnnualDashboardOptions): UseQueryResult<AnnualDashboardData, Error> {
  return useQuery({
    queryKey: ['annual-dashboard', companyId, year, locationId],
    queryFn: async () => {
      if (!companyId) {
        throw new Error('Company ID is required')
      }
      const response = await getAnnualDashboardData(companyId, year, locationId)
      return response.data
    },
    enabled: enabled && !!companyId,
    staleTime: 5 * 60 * 1000, // 5 minutes - data is considered fresh
    gcTime: 30 * 60 * 1000, // 30 minutes - keep in cache (formerly cacheTime)
    refetchOnWindowFocus: true,
    retry: 2,
  })
}

/**
 * Get cache key for annual dashboard data
 * Useful for cache invalidation
 */
export function getAnnualDashboardQueryKey(
  companyId: number,
  year?: number,
  locationId?: number | null
): (string | number | null | undefined)[] {
  return ['annual-dashboard', companyId, year, locationId]
}
