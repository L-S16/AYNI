/**
 * API client for location management endpoints
 * Story 3.3: Multi-Location Management (Progressive Enhancement)
 */

import { apiClient } from './client'

export interface Location {
  id: number
  company_id: number
  name: string
  address: string | null
  website: string | null
  is_primary: boolean
  created_at: string
  updated_at: string
}

export interface LocationListResponse {
  status: string
  data: Location[]
}

export interface LocationSingleResponse {
  status: string
  data: Location
  message?: string
}

export interface LocationCreateData {
  name: string
  address?: string | null
  website?: string | null
}

export interface LocationUpdateData {
  name?: string
  address?: string | null
  website?: string | null
}

/**
 * List all locations for a company (AC#1)
 *
 * @param companyId - ID of the company
 * @returns List of locations ordered by is_primary DESC, created_at ASC
 */
export async function listLocations(companyId: number): Promise<Location[]> {
  const response = await apiClient.get<LocationListResponse>(
    `/companies/${companyId}/locations`
  )
  return response.data.data
}

/**
 * Get a single location by ID
 *
 * @param locationId - ID of the location
 * @returns Location details
 */
export async function getLocation(locationId: number): Promise<Location> {
  const response = await apiClient.get<LocationSingleResponse>(
    `/locations/${locationId}`
  )
  return response.data.data
}

/**
 * Create a new location for a company (AC#2, AC#3)
 *
 * @param companyId - ID of the company
 * @param data - Location creation data
 * @returns Created location
 */
export async function createLocation(
  companyId: number,
  data: LocationCreateData
): Promise<LocationSingleResponse> {
  const response = await apiClient.post<LocationSingleResponse>(
    `/companies/${companyId}/locations`,
    data
  )
  return response.data
}

/**
 * Update a location (AC#4)
 *
 * @param locationId - ID of the location to update
 * @param data - Location update data
 * @returns Updated location
 */
export async function updateLocation(
  locationId: number,
  data: LocationUpdateData
): Promise<LocationSingleResponse> {
  const response = await apiClient.put<LocationSingleResponse>(
    `/locations/${locationId}`,
    data
  )
  return response.data
}

/**
 * Delete a location (AC#5, AC#6)
 *
 * @param locationId - ID of the location to delete
 * @throws Error if this is the last location
 */
export async function deleteLocation(locationId: number): Promise<void> {
  await apiClient.delete(`/locations/${locationId}`)
}

/**
 * Set a location as the primary location (AC#7)
 *
 * @param locationId - ID of the location to make primary
 * @returns Updated location (now primary)
 */
export async function setPrimaryLocation(
  locationId: number
): Promise<LocationSingleResponse> {
  const response = await apiClient.post<LocationSingleResponse>(
    `/locations/${locationId}/set-primary`
  )
  return response.data
}
