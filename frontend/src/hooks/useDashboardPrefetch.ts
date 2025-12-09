/**
 * Dashboard Prefetch Hook
 * Story 5.8: Dashboard Performance Optimization (Task 6)
 *
 * Prefetches dashboard data to warm the cache after login.
 * AC#7: Cache warmup on login
 *
 * Usage:
 * - Call `prefetchDashboard(companyId)` after successful login
 * - Non-blocking: doesn't delay login redirect
 * - Prefetches current year annual dashboard and current month dashboard
 */

import { useQueryClient } from '@tanstack/react-query'
import { useCallback } from 'react'
import { getAnnualDashboardData, getMonthlyDashboardData } from '../api/analytics'
import { getAnnualDashboardQueryKey } from './useAnnualDashboard'
import { getMonthlyDashboardQueryKey } from './useMonthlyDashboard'

/**
 * Hook for prefetching dashboard data
 * Story 5.8 AC#7: Cache warmup on login
 */
export function useDashboardPrefetch() {
  const queryClient = useQueryClient()

  /**
   * Prefetch dashboard data for a company (non-blocking)
   * Called after successful login to warm the cache
   *
   * @param companyId - Company ID to prefetch dashboard for
   * @param locationId - Optional location ID for filtered view
   */
  const prefetchDashboard = useCallback(
    (companyId: number, locationId?: number | null) => {
      const currentYear = new Date().getFullYear()
      const currentMonth = new Date().getMonth() + 1

      // Prefetch annual dashboard (non-blocking)
      queryClient.prefetchQuery({
        queryKey: getAnnualDashboardQueryKey(companyId, currentYear, locationId),
        queryFn: async () => {
          const response = await getAnnualDashboardData(companyId, currentYear, locationId)
          return response.data
        },
        staleTime: 5 * 60 * 1000, // 5 minutes
      })

      // Prefetch current month dashboard (non-blocking)
      queryClient.prefetchQuery({
        queryKey: getMonthlyDashboardQueryKey(companyId, currentYear, currentMonth, locationId),
        queryFn: async () => {
          const response = await getMonthlyDashboardData(
            companyId,
            currentYear,
            currentMonth,
            locationId
          )
          return response.data
        },
        staleTime: 5 * 60 * 1000, // 5 minutes
      })
    },
    [queryClient]
  )

  /**
   * Invalidate all dashboard caches for a company
   * Called after data upload to refresh stale data
   */
  const invalidateDashboardCaches = useCallback(
    (companyId: number) => {
      // Invalidate all annual dashboard queries for this company
      queryClient.invalidateQueries({
        queryKey: ['annual-dashboard', companyId],
      })

      // Invalidate all monthly dashboard queries for this company
      queryClient.invalidateQueries({
        queryKey: ['monthly-dashboard', companyId],
      })
    },
    [queryClient]
  )

  return {
    prefetchDashboard,
    invalidateDashboardCaches,
  }
}

export default useDashboardPrefetch
