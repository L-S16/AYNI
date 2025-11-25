/**
 * Data API Client - CSV upload and preview endpoints
 * Story 4.1 - Task 7.1: CSV preview
 * Story 4.2 - Task 7.7: Enhanced preview with column mapping analysis
 * Story 4.2 - Dynamic Validation: Column validation endpoint
 */

import { apiClient } from './client'
import type {
  UploadPreviewData,
  ColumnValidationRequest,
  ColumnValidationResult,
} from '../types/column-mapping'

export type UploadPreviewResponse = UploadPreviewData

/**
 * Preview CSV file before upload (AC#5, AC#7)
 * POST /api/v1/data/preview
 * Story 4.2: Now includes mapping suggestions and format detection
 */
export async function previewCSV(file: File): Promise<UploadPreviewResponse> {
  const formData = new FormData()
  formData.append('file', file)

  const response = await apiClient.post<{
    status: string
    data: UploadPreviewResponse
  }>('/data/preview', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  })

  return response.data.data
}

/**
 * Validate column mapping against CSV data (Story 4.2 - Dynamic Validation)
 * POST /api/v1/data/validate-column
 *
 * Called when user changes column mappings to provide real-time validation feedback
 */
export async function validateColumnMapping(
  request: ColumnValidationRequest
): Promise<ColumnValidationResult> {
  const response = await apiClient.post<{
    status: string
    data: ColumnValidationResult
  }>('/data/validate-column', request)

  return response.data.data
}
