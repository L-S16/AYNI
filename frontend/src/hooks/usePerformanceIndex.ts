/**
 * React Query hook for performance index data
 * Story 6-4: Performance Index Historical Trends
 *
 * Provides data fetching with caching for the Performance Index card.
 * - Stale time: 5 minutes (data is considered fresh)
 * - Cache time: 30 minutes (data is kept in cache)
 * - Auto refetch on window focus
 */

import { useQuery } from '@tanstack/react-query'
import type { UseQueryResult } from '@tanstack/react-query'
import { getPerformanceIndexData } from '../api/analytics'
import type { PerformanceIndexData, PerformanceIndexNotAvailable } from '../types/performance'

export interface UsePerformanceIndexOptions {
  companyId: number | undefined
  enabled?: boolean
}

/**
 * Result type for the performance index hook
 * Contains both data (when available) and notAvailable (when data cannot be shown)
 */
export interface PerformanceIndexResult {
  data: PerformanceIndexData | null
  notAvailable: PerformanceIndexNotAvailable | null
}

/**
 * Hook for fetching performance index data (Story 6-4 AC#1-4)
 *
 * @param options - Hook options with companyId
 * @returns React Query result with performance index data
 *
 * @example
 * ```tsx
 * const { data, isLoading, error } = usePerformanceIndex({
 *   companyId: 123,
 * })
 *
 * if (data?.data) {
 *   console.log(data.data.score, data.data.tier, data.data.history)
 * } else if (data?.notAvailable) {
 *   console.log(data.notAvailable.message_es)
 * }
 * ```
 */
export function usePerformanceIndex({
  companyId,
  enabled = true,
}: UsePerformanceIndexOptions): UseQueryResult<PerformanceIndexResult, Error> {
  return useQuery({
    queryKey: ['performance-index', companyId],
    queryFn: async () => {
      if (!companyId) {
        throw new Error('Company ID is required')
      }
      const response = await getPerformanceIndexData(companyId)
      return {
        data: response.data,
        notAvailable: response.not_available,
      }
    },
    enabled: enabled && !!companyId,
    staleTime: 5 * 60 * 1000, // 5 minutes - data is considered fresh
    gcTime: 30 * 60 * 1000, // 30 minutes - keep in cache
    refetchOnWindowFocus: true,
    retry: 2,
  })
}

/**
 * Get cache key for performance index data
 * Useful for cache invalidation
 */
export function getPerformanceIndexQueryKey(
  companyId: number
): (string | number)[] {
  return ['performance-index', companyId]
}
