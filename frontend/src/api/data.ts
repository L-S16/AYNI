/**
 * Data API Client - CSV upload and preview endpoints
 * Story 4.1 - Task 7.1: CSV preview
 * Story 4.2 - Task 7.7: Enhanced preview with column mapping analysis
 * Story 4.2 - Dynamic Validation: Column validation endpoint
 * Story 4.4 - CSV Validation: Full CSV validation endpoint
 * Story 4.5 - Background Processing: Upload and status endpoints
 * Story 4.5.1 - Data Deletion: Delete transactions by time period
 */

import { apiClient } from './client'
import type {
  UploadPreviewData,
  ColumnValidationRequest,
  ColumnValidationResult,
  ValidationResult,
  ValidationRequest,
} from '../types/column-mapping'
import type {
  UploadCreateRequest,
  UploadCreateResponse,
  UploadStatusResponse,
} from '../types/upload'
import type {
  AvailablePeriodsResponse,
  DeletionPreviewRequest,
  DeletionPreviewResponse,
  DeletionConfirmRequest,
  DeletionResultResponse,
  DeletionHistoryResponse,
} from '../types/data-deletion'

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

/**
 * Validate CSV file with column mappings (Story 4.4 - AC#2, AC#9)
 * POST /api/v1/data/validate
 *
 * Full validation of CSV file before processing:
 * - Required columns check
 * - Date/number format validation
 * - Duplicate detection (in append mode)
 * - Range validation (negative values)
 *
 * @param file - The CSV file to validate
 * @param request - Validation configuration (mappings, format, mode)
 * @returns ValidationResult with errors and warnings
 */
export async function validateCSV(
  file: File,
  request: ValidationRequest
): Promise<ValidationResult> {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('mapping_config', JSON.stringify(request.mapping_config))
  formData.append('format_config', JSON.stringify(request.format_config))
  formData.append('mode', request.upload_mode.toUpperCase())  // Backend expects UPPERCASE: 'REPLACE' | 'APPEND'
  formData.append('location_id', request.location_id.toString())

  const response = await apiClient.post<{
    status: string
    data: ValidationResult
  }>('/data/validate', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  })

  return response.data.data
}

/**
 * Download rejected rows CSV (Story 4.4 - AC#12)
 * POST /api/v1/data/rejected-rows
 *
 * Generates and downloads a CSV containing only the rows that failed validation
 */
export async function downloadRejectedRows(
  file: File,
  request: ValidationRequest
): Promise<Blob> {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('mapping_config', JSON.stringify(request.mapping_config))
  formData.append('format_config', JSON.stringify(request.format_config))
  formData.append('mode', request.upload_mode.toUpperCase())  // Backend expects UPPERCASE: 'REPLACE' | 'APPEND'
  formData.append('location_id', request.location_id.toString())

  const response = await apiClient.post('/data/rejected-rows', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
    responseType: 'blob',
  })

  return response.data
}

/**
 * Upload CSV file for background processing (Story 4.5 - AC#1)
 * POST /api/v1/data/upload
 *
 * Queues a Celery task to process the CSV file in the background.
 * Returns immediately with upload_id and task_id.
 *
 * @param file - The CSV file to upload
 * @param request - Upload configuration (mappings, format, mode, location)
 * @returns UploadCreateResponse with upload_id and task_id
 */
export async function uploadCSV(
  file: File,
  request: UploadCreateRequest
): Promise<UploadCreateResponse> {
  const formData = new FormData()
  formData.append('file', file)

  // Backend expects upload_request as a JSON string containing all config
  const uploadRequest = {
    location_id: request.location_id,
    mode: request.upload_mode.toUpperCase(),  // Backend expects UPPERCASE: 'REPLACE' | 'APPEND'
    mapping_config: request.mapping_config,
    format_config: request.format_config,
  }
  formData.append('upload_request', JSON.stringify(uploadRequest))

  const response = await apiClient.post<{
    status: string
    data: UploadCreateResponse
  }>('/data/upload', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  })

  return response.data.data
}

/**
 * Get upload processing status (Story 4.5 - AC#3)
 * GET /api/v1/data/status/{upload_id}
 *
 * Polls the status of a background CSV processing task.
 * Returns real-time progress from Redis cache + database.
 *
 * @param uploadId - The upload ID to check status for
 * @returns UploadStatusResponse with progress, status, and quality metrics
 */
export async function getUploadStatus(
  uploadId: number
): Promise<UploadStatusResponse> {
  const response = await apiClient.get<{
    status: string
    data: UploadStatusResponse
  }>(`/data/status/${uploadId}`)

  return response.data.data
}

/**
 * Upload list item for history page
 * Story 4.5 - Upload History
 * Story 4.7 - CSV File Retention (can_download, file_deleted_at)
 * Story 4.8 - Added uploaded_by (AC#1)
 */
export interface UploadListItem {
  id: number
  filename: string
  status: 'PENDING' | 'VALIDATING' | 'PROCESSING' | 'AGGREGATING' | 'COMPLETED' | 'FAILED'
  mode: 'REPLACE' | 'APPEND'
  rows_total: number | null
  rows_processed: number | null
  rows_rejected: number | null
  quality_score: 'EXCELLENT' | 'GOOD' | 'FAIR' | 'POOR' | null
  processing_time_ms: number | null
  created_at: string
  location_id: number
  location_name: string | null
  data_date_min: string | null
  data_date_max: string | null
  // Story 4.7: CSV File Retention fields (AC#4, AC#5)
  can_download: boolean  // Whether CSV file is still available for download
  file_deleted_at: string | null  // When the CSV file was deleted (null = still exists)
  // Story 4.8: User info (AC#1)
  uploaded_by: string | null  // Name of user who uploaded
  uploaded_by_id: string | null  // User ID
  // Story 4-10: Chilean POS Detection Badge (AC#3)
  detected_pos_system: string | null  // Detected POS system: defontana, softland, nubox, siigo, generic_chilean
}

export interface UploadListResponse {
  uploads: UploadListItem[]
  total: number
  page: number
  page_size: number
}

/**
 * Filter parameters for listing uploads
 * Story 4.8 - AC#2: History Filtering
 * Story 4-10 - AC#7: POS System Filtering
 */
export interface UploadListFilters {
  location_id?: number
  status?: string
  date_from?: string
  date_to?: string
  user_id?: string
  // Story 4-10: POS System Filtering (AC#7)
  pos_system?: string
}

/**
 * Validation summary for upload detail
 * Story 4.8 - AC#3
 */
export interface ValidationSummary {
  valid_rows: number
  rejected_rows: number
  warning_rows: number
}

/**
 * Data lineage info for upload detail
 * Story 4.8 - AC#6
 */
export interface DataLineage {
  transactions_count: number
  aggregation_status: 'pending' | 'completed' | 'failed'
  affected_periods: string[]
}

/**
 * Upload detail response
 * Story 4.8 - AC#3, AC#4, AC#6
 */
export interface UploadDetailResponse {
  id: number
  filename: string
  file_size_bytes: number | null
  status: 'PENDING' | 'VALIDATING' | 'PROCESSING' | 'AGGREGATING' | 'COMPLETED' | 'FAILED'
  mode: 'REPLACE' | 'APPEND'
  rows_total: number | null
  rows_processed: number | null
  rows_rejected: number | null
  quality_score: 'EXCELLENT' | 'GOOD' | 'FAIR' | 'POOR' | null
  completeness_pct: number | null
  processing_time_ms: number | null
  created_at: string
  completed_at: string | null
  location_id: number
  location_name: string | null
  uploaded_by: string | null
  uploaded_by_id: string | null
  data_date_min: string | null
  data_date_max: string | null
  mapping_template_id: number | null
  mapping_template_name: string | null
  mapping_config: Record<string, string> | null
  format_config: Record<string, string> | null
  validation_summary: ValidationSummary
  error_type: string | null
  error_message: string | null
  error_log: Record<string, unknown>[] | null
  can_download: boolean
  file_deleted_at: string | null
  data_lineage: DataLineage
  // Story 4-10: Chilean POS Detection Badge (AC#3)
  detected_pos_system: string | null
}

/**
 * GET /api/v1/data/uploads
 * Story 4.5 - Upload History
 * Story 4.8 - AC#2: History Filtering
 *
 * Lists all uploads for the current user's company with optional filters.
 *
 * @param page - Page number (1-indexed)
 * @param pageSize - Items per page
 * @param filters - Optional filters (location, status, date range, user)
 * @returns Paginated list of uploads
 */
export async function listUploads(
  page: number = 1,
  pageSize: number = 20,
  filters?: UploadListFilters
): Promise<UploadListResponse> {
  const params: Record<string, string | number> = {
    page,
    page_size: pageSize,
  }

  // Add filters if provided (Story 4.8 - AC#2, Story 4-10 - AC#7)
  if (filters) {
    if (filters.location_id !== undefined) {
      params.location_id = filters.location_id
    }
    if (filters.status) {
      params.status = filters.status
    }
    if (filters.date_from) {
      params.date_from = filters.date_from
    }
    if (filters.date_to) {
      params.date_to = filters.date_to
    }
    if (filters.user_id) {
      params.user_id = filters.user_id
    }
    // Story 4-10: POS System Filtering (AC#7)
    if (filters.pos_system) {
      params.pos_system = filters.pos_system
    }
  }

  const response = await apiClient.get<{
    status: string
    data: UploadListResponse
  }>('/data/uploads', { params })

  return response.data.data
}

/**
 * GET /api/v1/data/uploads/{uploadId}
 * Story 4.8 - AC#3: Upload Details View
 *
 * Get detailed information about a specific upload.
 *
 * @param uploadId - Upload ID to get details for
 * @returns Detailed upload information
 */
export async function getUploadDetail(
  uploadId: number
): Promise<UploadDetailResponse> {
  const response = await apiClient.get<{
    status: string
    data: UploadDetailResponse
  }>(`/data/uploads/${uploadId}`)

  return response.data.data
}

// ============================================================================
// CSV File Download API (Story 4.7 - AC#4)
// ============================================================================

/**
 * GET /api/v1/data/uploads/{uploadId}/download
 *
 * Download the original CSV file for an upload.
 * Story 4.7 - AC#4: Download blocking for deleted files
 *
 * Returns the CSV file as a blob for download, or throws an error
 * if the file has been deleted (past 15-day retention period).
 *
 * @param uploadId - Upload ID to download
 * @returns Blob of the CSV file
 * @throws Error with Spanish message if file is deleted
 */
export async function downloadUploadCSV(uploadId: number): Promise<Blob> {
  const response = await apiClient.get(`/data/uploads/${uploadId}/download`, {
    responseType: 'blob',
  })

  return response.data
}

// ============================================================================
// Mapping Templates API (Story 4.2 - AC#16)
// ============================================================================

/**
 * Mapping template for saving/loading column configurations
 */
export interface MappingTemplate {
  id: number
  company_id: number
  location_id: number | null
  name: string
  mapping_config: Record<string, string>
  format_config: Record<string, string>
  detected_pos_system: string | null
  is_default: boolean
  last_used_at: string | null
  created_at: string
  updated_at: string
}

/**
 * Request to create a new mapping template
 */
export interface MappingTemplateCreateRequest {
  name: string
  mapping_config: Record<string, string>
  format_config: Record<string, string>
  detected_pos_system?: string | null
  location_id?: number | null
  is_default?: boolean
}

/**
 * GET /api/v1/data/mapping-templates
 *
 * Get all mapping templates for the current company.
 * Optionally filter by location_id.
 * Templates with is_default=true are returned first.
 *
 * @param locationId - Optional location ID to filter templates
 * @returns List of mapping templates
 */
export async function getMappingTemplates(
  locationId?: number
): Promise<MappingTemplate[]> {
  const params: Record<string, number> = {}
  if (locationId !== undefined) {
    params.location_id = locationId
  }

  const response = await apiClient.get<{
    status: string
    data: MappingTemplate[]
  }>('/data/mapping-templates', { params })

  return response.data.data
}

/**
 * POST /api/v1/data/mapping-templates
 *
 * Save a column mapping configuration as a reusable template.
 *
 * @param request - Template data to save
 * @returns Created mapping template
 */
export async function createMappingTemplate(
  request: MappingTemplateCreateRequest
): Promise<MappingTemplate> {
  const response = await apiClient.post<{
    status: string
    data: MappingTemplate
    message: string | null
  }>('/data/mapping-templates', request)

  return response.data.data
}

/**
 * Request to update an existing mapping template
 */
export interface MappingTemplateUpdateRequest {
  name?: string
  mapping_config?: Record<string, string>
  format_config?: Record<string, string>
  detected_pos_system?: string | null
  is_default?: boolean
}

/**
 * PUT /api/v1/data/mapping-templates/{templateId}
 *
 * Update an existing column mapping template.
 *
 * @param templateId - ID of the template to update
 * @param request - Fields to update
 * @returns Updated mapping template
 */
export async function updateMappingTemplate(
  templateId: number,
  request: MappingTemplateUpdateRequest
): Promise<MappingTemplate> {
  const response = await apiClient.put<{
    status: string
    data: MappingTemplate
    message: string | null
  }>(`/data/mapping-templates/${templateId}`, request)

  return response.data.data
}

/**
 * GET /api/v1/data/mapping-templates/{templateId}
 * Story 4.9 - AC#4: Load saved templates for uploads
 *
 * Get a specific mapping template by ID.
 *
 * @param templateId - ID of the template to retrieve
 * @returns Mapping template details
 */
export async function getMappingTemplate(
  templateId: number
): Promise<MappingTemplate> {
  const response = await apiClient.get<{
    status: string
    data: MappingTemplate
    message: string | null
  }>(`/data/mapping-templates/${templateId}`)

  return response.data.data
}

/**
 * DELETE /api/v1/data/mapping-templates/{templateId}
 * Story 4.9 - AC#6: Delete templates from Settings page
 *
 * Delete a mapping template. Only owner/manager roles allowed.
 *
 * @param templateId - ID of the template to delete
 * @returns Success message
 */
export async function deleteMappingTemplate(
  templateId: number
): Promise<{ message: string }> {
  const response = await apiClient.delete<{
    status: string
    data: null
    message: string
  }>(`/data/mapping-templates/${templateId}`)

  return { message: response.data.message }
}

// ============================================================================
// Data Deletion API (Story 4.5.1 - Data Deletion by Time Period)
// ============================================================================

/**
 * GET /api/v1/data/locations/{locationId}/available-periods
 *
 * Get available months and days with transaction data for deletion.
 * Story 4.5.1 - AC#2: Show list of months/days that have data
 *
 * @param locationId - Location ID to get available periods for
 * @param month - Optional YYYY-MM to get days within that month
 * @returns Available periods with transaction counts
 */
export async function getAvailablePeriods(
  locationId: number,
  month?: string
): Promise<AvailablePeriodsResponse> {
  const params: Record<string, string> = {}
  if (month) {
    params.month = month
  }

  const response = await apiClient.get<{
    status: string
    data: AvailablePeriodsResponse
  }>(`/data/locations/${locationId}/available-periods`, { params })

  return response.data.data
}

/**
 * POST /api/v1/data/locations/{locationId}/deletion-preview
 *
 * Preview data that will be deleted without actually deleting.
 * Story 4.5.1 - AC#3, AC#4: Preview before delete with impact summary
 *
 * @param locationId - Location ID
 * @param request - Deletion type and period
 * @returns Preview of deletion impact (transaction count, revenue total)
 */
export async function previewDeletion(
  locationId: number,
  request: DeletionPreviewRequest
): Promise<DeletionPreviewResponse> {
  const response = await apiClient.post<{
    status: string
    data: DeletionPreviewResponse
  }>(`/data/locations/${locationId}/deletion-preview`, request)

  return response.data.data
}

/**
 * DELETE /api/v1/data/locations/{locationId}/transactions
 *
 * Delete transactions for a period with confirmation.
 * Story 4.5.1 - AC#5, AC#6, AC#7: Two-step confirmation, execute deletion, audit log
 *
 * Requirements:
 * - User must include confirmation_text='ELIMINAR' (AC#5)
 * - Only owner/manager roles allowed (AC#1)
 * - Creates audit log entry (AC#7)
 *
 * @param locationId - Location ID
 * @param request - Deletion type, period, and confirmation text
 * @returns Deletion result with rows deleted count
 */
export async function deleteTransactions(
  locationId: number,
  request: DeletionConfirmRequest
): Promise<DeletionResultResponse> {
  const response = await apiClient.delete<{
    status: string
    data: DeletionResultResponse
  }>(`/data/locations/${locationId}/transactions`, { data: request })

  return response.data.data
}

/**
 * GET /api/v1/data/locations/{locationId}/deletion-history
 *
 * Get deletion history for a location.
 * Story 4.5.1 - AC#7: View audit trail of deletions
 *
 * @param locationId - Location ID
 * @param limit - Maximum entries to return (default 50)
 * @returns Deletion history with audit log entries
 */
export async function getDeletionHistory(
  locationId: number,
  limit: number = 50
): Promise<DeletionHistoryResponse> {
  const response = await apiClient.get<{
    status: string
    data: DeletionHistoryResponse
  }>(`/data/locations/${locationId}/deletion-history`, {
    params: { limit },
  })

  return response.data.data
}

// ============================================================================
// Upload Deletion API (Story 4.5 - Revert/Delete Upload)
// ============================================================================

/**
 * Upload deletion preview response
 */
export interface UploadDeletionPreviewResponse {
  upload_id: number
  filename: string
  location_name: string | null
  status: string
  transaction_count: number
  revenue_total: number
  data_date_range: string | null
  uploaded_at: string
  warning_message: string
}

/**
 * Upload deletion result response
 */
export interface UploadDeletionResultResponse {
  success: boolean
  upload_id: number
  filename: string
  rows_deleted: number
  upload_removed: boolean
  message: string
}

/**
 * GET /api/v1/data/uploads/{uploadId}/deletion-preview
 *
 * Preview impact of deleting an upload (all transactions loaded by it).
 *
 * @param uploadId - Upload ID to preview deletion for
 * @returns Preview with transaction count, revenue total, warning message
 */
export async function previewUploadDeletion(
  uploadId: number
): Promise<UploadDeletionPreviewResponse> {
  const response = await apiClient.get<{
    status: string
    data: UploadDeletionPreviewResponse
  }>(`/data/uploads/${uploadId}/deletion-preview`)

  return response.data.data
}

/**
 * DELETE /api/v1/data/uploads/{uploadId}
 *
 * Delete all transactions loaded by a specific upload.
 * Requires confirmation_text='ELIMINAR' as query parameter to proceed.
 *
 * @param uploadId - Upload ID to delete
 * @param confirmationText - Must be 'ELIMINAR' to confirm
 * @returns Deletion result with rows deleted count
 */
export async function deleteUpload(
  uploadId: number,
  confirmationText: string
): Promise<UploadDeletionResultResponse> {
  // Use query parameter instead of body (axios DELETE body issues)
  const response = await apiClient.delete<{
    status: string
    data: UploadDeletionResultResponse
  }>(`/data/uploads/${uploadId}`, {
    params: { confirmation_text: confirmationText },
  })

  return response.data.data
}
