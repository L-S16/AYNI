/**
 * Upload and processing status types for CSV background processing
 * Story 4.5 - Task 14
 */

// Upload status enum (matches backend - uppercase values)
// Status flow: PENDING → VALIDATING → PROCESSING → COMPLETED
//            → ENRICHING → ENRICHED → AGGREGATING → COMPLETED
//            Any stage can transition to FAILED or ENRICHMENT_FAILED
export type UploadStatus =
  | 'PENDING'
  | 'VALIDATING'
  | 'PROCESSING'
  | 'COMPLETED'
  // Story 4.5-5: Enrichment pipeline statuses
  | 'ENRICHING'
  | 'ENRICHED'
  | 'ENRICHMENT_FAILED'
  // Story 4.6: Aggregation statuses
  | 'AGGREGATING'
  | 'FAILED'

// Quality score enum (matches backend - uppercase values)
export type QualityScore = 'EXCELLENT' | 'GOOD' | 'FAIR' | 'POOR'

// Upload mode (matches backend - uppercase values)
export type UploadMode = 'REPLACE' | 'APPEND'

// Upload record from backend
export interface Upload {
  id: number
  company_id: number
  location_id: number
  user_id: string
  file_path: string
  file_name: string
  file_size_bytes: number
  rows_total: number | null
  rows_processed: number | null
  status: UploadStatus
  upload_mode: UploadMode
  mapping_config: Record<string, string> | null
  format_config: {
    number_format: 'chilean' | 'us'
    date_format: 'DD/MM/YYYY' | 'YYYY-MM-DD' | 'MM/DD/YYYY'
  } | null
  quality_score: QualityScore | null
  completeness_pct: number | null
  error_log: string | null
  created_at: string
  validated_at: string | null
  processed_at: string | null
  aggregated_at: string | null
}

// Upload status response with progress info (from Redis + DB)
export interface UploadStatusResponse {
  upload_id: number
  status: UploadStatus
  progress_pct: number | null
  rows_processed: number | null
  rows_total: number | null
  estimated_remaining_seconds: number | null
  quality_score: QualityScore | null
  completeness_pct: number | null
  error_log: string | null
  processing_time_ms: number | null
  // Story 4-10: Chilean POS Detection Badge (AC#6)
  detected_pos_system: string | null
}

// Upload creation request
export interface UploadCreateRequest {
  location_id: number
  upload_mode: UploadMode
  mapping_config: Record<string, string>
  format_config: {
    number_format: 'chilean' | 'us'
    date_format: 'DD/MM/YYYY' | 'YYYY-MM-DD' | 'MM/DD/YYYY'
  }
}

// Upload creation response
export interface UploadCreateResponse {
  upload_id: number
  task_id: string
  status: UploadStatus
  message: string
}
