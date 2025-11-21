/**
 * API client for demo company endpoints (Story 3.2)
 */

import { apiClient } from './client'
import type { CompanyCreateResponse } from './companies'

export interface DemoStatusResponse {
  status: string
  data: {
    demo_created: boolean
    has_companies: boolean
  }
}

export type DemoCreateResponse = CompanyCreateResponse

/**
 * Get demo creation status for current user
 * Used to determine if industry modal should be shown
 */
export async function getDemoStatus(): Promise<DemoStatusResponse> {
  const response = await apiClient.get<DemoStatusResponse>('/demo/demo-status')
  return response.data
}

/**
 * Create demo company with selected industry
 * @param industry - One of: Restaurant, Distributor, Clothing, Electronics, Medical
 */
export async function createDemoCompany(
  industry: string
): Promise<DemoCreateResponse> {
  const response = await apiClient.post<DemoCreateResponse>(
    `/demo/create?industry=${industry}`
  )
  return response.data
}
