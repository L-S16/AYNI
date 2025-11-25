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
  currency: string // Story 3.5
  fiscal_year_start: number // Story 3.5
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
 * @param companyId - Optional company ID to fetch specific company
 * @returns Current user's company or null if no company
 */
export async function getMyCompany(companyId?: number): Promise<CompanyWithLocations | null> {
  try {
    const url = companyId ? `/companies/me?company_id=${companyId}` : '/companies/me'
    const response = await apiClient.get<CompanyWithLocations>(url)
    return response.data
  } catch (error: unknown) {
    const axiosError = error as { response?: { status?: number } }
    if (axiosError.response?.status === 404) {
      return null
    }
    throw error
  }
}

/**
 * Export company data as a ZIP file (Story 3.7: AC#3)
 *
 * Downloads a ZIP file containing:
 * - company.json: Company information
 * - locations.json: All locations
 * - transactions.json: All transactions
 * - aggregates.json: Analytics data
 *
 * @param companyId - Company ID to export
 * @throws Error if export fails or user is not owner
 */
export async function exportCompanyData(companyId: number): Promise<void> {
  try {
    const response = await apiClient.get(`/companies/${companyId}/export`, {
      responseType: 'blob',
    })

    // Create blob from response
    const blob = new Blob([response.data], { type: 'application/zip' })

    // Extract filename from Content-Disposition header
    const contentDisposition = response.headers['content-disposition']
    let filename = `company-${companyId}-export.zip`
    if (contentDisposition) {
      const filenameMatch = contentDisposition.match(/filename="?(.+)"?/)
      if (filenameMatch) {
        filename = filenameMatch[1]
      }
    }

    // Create download link and trigger download
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = filename
    document.body.appendChild(link)
    link.click()

    // Cleanup
    window.URL.revokeObjectURL(url)
    document.body.removeChild(link)
  } catch (error: unknown) {
    const axiosError = error as { response?: { status?: number; data?: { detail?: string } } }
    if (axiosError.response?.status === 403) {
      throw new Error('No tienes permisos para exportar esta empresa. Solo el Owner puede exportar datos.')
    }
    throw new Error('Error al exportar los datos. Por favor, intenta nuevamente.')
  }
}

/**
 * Delete a company (soft delete) (Story 3.7: AC#4)
 *
 * Requires:
 * - User must be Owner role
 * - Confirmation name must match company name exactly
 *
 * @param companyId - Company ID to delete
 * @param confirmationName - Exact company name for confirmation
 * @throws Error if deletion fails or user is not owner
 */
export async function deleteCompany(
  companyId: number,
  confirmationName: string
): Promise<void> {
  try {
    await apiClient.delete(`/companies/${companyId}`, {
      data: { confirmation_name: confirmationName },
    })
  } catch (error: unknown) {
    const axiosError = error as {
      response?: { status?: number; data?: { detail?: string } }
    }

    if (axiosError.response?.status === 400) {
      const detail = axiosError.response.data?.detail || ''
      throw new Error(detail || 'El nombre de confirmación no coincide.')
    }

    if (axiosError.response?.status === 403) {
      throw new Error('No tienes permisos para eliminar esta empresa. Solo el Owner puede eliminar empresas.')
    }

    throw new Error('Error al eliminar la empresa. Por favor, intenta nuevamente.')
  }
}
