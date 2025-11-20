/**
 * API client for company management endpoints
 */

import { apiClient } from './client'
import type { CompanyCreateFormData } from '../utils/validation'

export interface Location {
  id: number
  name: string
  is_primary: boolean
  address?: string
  website?: string
}

export interface Company {
  id: number
  name: string
  country: string
  identifier: string | null
  industry: string | null
  timezone: string
  opt_in_benchmarking: boolean
  is_demo: boolean
  created_at: string
  updated_at: string
}

export interface CompanyWithLocations extends Company {
  locations: Location[]
}

export interface CompanyCreateResponse {
  status: string
  data: {
    id: number
    name: string
    country: string
    identifier: string | null
    industry: string | null
    timezone: string
    opt_in_benchmarking: boolean
    is_demo: boolean
    locations: Location[]
    role: string
    created_at: string
  }
  message: string
  access_token: string
  refresh_token: string
}

/**
 * Create a new company with automatic primary location
 *
 * @param data - Company creation data
 * @returns Created company with locations and role
 */
export async function createCompany(
  data: CompanyCreateFormData
): Promise<CompanyCreateResponse> {
  const response = await apiClient.post<CompanyCreateResponse>('/companies', data)
  return response.data
}

/**
 * Get current user's company with locations
 *
 * @returns Current user's company or null if no company
 */
export async function getMyCompany(): Promise<CompanyWithLocations | null> {
  try {
    const response = await apiClient.get<CompanyWithLocations>('/companies/me')
    return response.data
  } catch (error: unknown) {
    const axiosError = error as { response?: { status?: number } }
    if (axiosError.response?.status === 404) {
      return null
    }
    throw error
  }
}
