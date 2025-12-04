/**
 * Data deletion types for Story 4.5.1
 * Delete transactions by time period (month or day)
 */

// Deletion granularity type
export type DeletionType = 'month' | 'day'

// Available period with transaction count
export interface AvailablePeriod {
  period: string // YYYY-MM for months, YYYY-MM-DD for days
  label: string // Spanish display label: 'Enero 2024' or '15 de Enero, 2024'
  transaction_count: number
  revenue_total: number
}

// Response for available periods endpoint
export interface AvailablePeriodsResponse {
  location_id: number
  location_name: string
  months: AvailablePeriod[]
  days: AvailablePeriod[]
  selected_month: string | null
}

// Request for deletion preview
export interface DeletionPreviewRequest {
  deletion_type: DeletionType
  period: string
}

// Response for deletion preview
export interface DeletionPreviewResponse {
  location_id: number
  location_name: string
  deletion_type: DeletionType
  period: string
  period_label: string
  transaction_count: number
  revenue_total: number
  date_range: string
  warning_message: string
}

// Request for deletion confirmation
export interface DeletionConfirmRequest {
  deletion_type: DeletionType
  period: string
  confirmation_text: string
}

// Response for deletion execution
export interface DeletionResultResponse {
  success: boolean
  location_id: number
  deletion_type: DeletionType
  period: string
  rows_deleted: number
  audit_log_id: number
  message: string
}

// Audit log entry for deletion history
export interface AuditLogEntry {
  id: number
  action: string
  user_email: string | null
  location_name: string | null
  deletion_type: string
  period: string
  rows_deleted: number
  created_at: string
}

// Response for deletion history
export interface DeletionHistoryResponse {
  location_id: number
  entries: AuditLogEntry[]
  total: number
}

// Wrapped API responses (standard API envelope)
export interface AvailablePeriodsResponseWrapped {
  status: string
  data: AvailablePeriodsResponse
  message?: string
}

export interface DeletionPreviewResponseWrapped {
  status: string
  data: DeletionPreviewResponse
  message?: string
}

export interface DeletionResultResponseWrapped {
  status: string
  data: DeletionResultResponse
  message?: string
}

export interface DeletionHistoryResponseWrapped {
  status: string
  data: DeletionHistoryResponse
  message?: string
}
