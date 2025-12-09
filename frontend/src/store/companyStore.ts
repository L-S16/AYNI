/**
 * Company Store - Zustand store for managing multi-company state
 *
 * Story 3.4: Company Switcher for Multi-Company Users
 *
 * Features:
 * - Tracks selected company ID with localStorage persistence (AC#4)
 * - Stores list of user's companies for switcher dropdown (AC#2)
 * - Handles company switching with token refresh (AC#3)
 */

import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import { apiClient } from '../api/client'
import { QueryClient } from '@tanstack/react-query'

export interface Company {
  id: number
  name: string
  role: string
  location_count: number
  is_demo: boolean
}

// Module-level queryClient reference (set by app initialization)
let queryClient: QueryClient | null = null

export const setCompanyStoreQueryClient = (client: QueryClient) => {
  queryClient = client
}

interface CompanyState {
  // State
  selectedCompanyId: number | null
  companies: Company[]
  isLoading: boolean
  error: string | null

  // Actions
  setSelectedCompanyId: (id: number | null) => void
  setCompanies: (companies: Company[]) => void
  loadCompanies: () => Promise<void>
  switchCompany: (companyId: number) => Promise<boolean>
  clearCompanyState: () => void
}

export const useCompanyStore = create<CompanyState>()(
  persist(
    (set, get) => ({
      // Initial state
      selectedCompanyId: null,
      companies: [],
      isLoading: false,
      error: null,

      // Set selected company ID (AC#4: persisted to localStorage)
      setSelectedCompanyId: (id) => set({ selectedCompanyId: id }),

      // Set companies list
      setCompanies: (companies) => set({ companies }),

      // Load companies from API (AC#2: list all user's companies)
      loadCompanies: async () => {
        set({ isLoading: true, error: null })
        try {
          const response = await apiClient.get<{
            status: string
            data: Company[]
          }>('/companies/my-companies')

          const companies = response.data.data
          set({ companies, isLoading: false })

          // Validate selectedCompanyId - reset if not in user's company list
          const currentId = get().selectedCompanyId
          const companyIds = companies.map((c) => c.id)

          if (!currentId || !companyIds.includes(currentId)) {
            // No company selected OR selected company not accessible - select first available
            if (companies.length > 0) {
              set({ selectedCompanyId: companies[0].id })
            } else {
              set({ selectedCompanyId: null })
            }
          }
        } catch (error) {
          console.error('Failed to load companies:', error)
          set({ error: 'Failed to load companies', isLoading: false })
        }
      },

      // Switch to a different company (AC#3: token refresh + cache invalidation)
      switchCompany: async (companyId: number) => {
        set({ isLoading: true, error: null })
        try {
          const response = await apiClient.post<{
            status: string
            data: {
              access_token: string
              refresh_token: string
              token_type: string
              expires_in: number
            }
            message: string
          }>('/companies/switch', { company_id: companyId })

          const { access_token, refresh_token } = response.data.data

          // TODO: Security improvement needed - migrate to httpOnly cookies
          // See: docs/technical-debt/jwt-token-storage-migration.md
          // Current: localStorage (vulnerable to XSS)
          // Target: Phase 1 - httpOnly cookies for refresh_token, Phase 2 - memory-only for access_token
          localStorage.setItem('access_token', access_token)
          if (refresh_token) {
            localStorage.setItem('refresh_token', refresh_token)
          }

          // Update selected company
          set({ selectedCompanyId: companyId, isLoading: false })

          // Invalidate all React Query caches to fetch fresh data for new company
          if (queryClient) {
            queryClient.invalidateQueries()
          }

          return true
        } catch (error) {
          console.error('Failed to switch company:', error)
          set({ error: 'Failed to switch company', isLoading: false })
          return false
        }
      },

      // Clear company state (for logout)
      clearCompanyState: () =>
        set({
          selectedCompanyId: null,
          companies: [],
          isLoading: false,
          error: null,
        }),
    }),
    {
      name: 'company-storage', // localStorage key
      partialize: (state) => ({
        selectedCompanyId: state.selectedCompanyId,
      }),
    }
  )
)

/**
 * Get currently selected company from store
 */
export const useSelectedCompany = () => {
  const { selectedCompanyId, companies } = useCompanyStore()
  return companies.find((c) => c.id === selectedCompanyId) || null
}
