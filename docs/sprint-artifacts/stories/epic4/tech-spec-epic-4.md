# Epic Technical Specification: CSV Upload & Transaction Processing Pipeline

Date: 2025-11-25
Author: Gabe
Epic ID: 4
Status: Draft

---

## Overview

Epic 4 delivers the complete data ingestion pipeline that transforms raw CSV files into actionable business intelligence. This is the critical bridge between users' existing POS systems and the platform's analytics capabilities, featuring intelligent Chilean POS format detection, smart column mapping with auto-detection, comprehensive validation, and the multi-temporal aggregation engine that powers all dashboards.

This epic implements FR3.1-3.30 from the PRD, covering:
- **CSV Upload UI** with drag-and-drop interface (FR3.1-3.3)
- **Smart Column Mapping** with Chilean POS pattern recognition (FR3.4-3.7, FR3.19-3.22)
- **Format Detection & Normalization** for Chilean/US number and date formats (FR3.23-3.27)
- **Chilean POS Validation Badges** for recognized systems (FR3.28-3.30)
- **Comprehensive Validation** with detailed error reporting (FR3.8-3.13)
- **Background Processing** via Celery for large files (async architecture)
- **Multi-Temporal Aggregation Pipeline** - the "moat" feature (FR3.14-3.17)
- **Mapping Template Management** for recurring uploads (FR3.12)
- **Data Quality Metrics** and upload history tracking (FR3.18-3.21)

Additionally, this epic includes infrastructure stories from the Epic 3 retrospective:
- **Story 4-0-1:** Celery task monitoring and improved error handling
- **Story 4-0-2:** Database connection pool optimization
- **Story 4-0-3:** API response time monitoring dashboards

## Objectives and Scope

**In Scope:**
- CSV file upload via drag-and-drop or file picker (max 10MB, .csv extension)
- Client-side preview (first 10 rows) with column detection
- Upload mode selection: Replace (overwrite) vs Append (add to existing)
- Location tagging for multi-location companies
- Smart column mapping interface with Chilean POS auto-detection
- Required columns mapping: in_dt, in_trans_id, in_product_id, in_quantity, in_price_total
- Optional columns mapping: in_trans_type, in_customer_id, in_description, in_category, etc.
- Inferable columns calculation: in_cost_unit, in_cost_total, in_price_unit, in_margin
- Chilean POS format detection: Defontana, Buk, Nubox, Siigo patterns
- Number format detection: Chilean (1.234,56) vs US (1,234.56)
- Date format detection: DD/MM/YYYY vs YYYY-MM-DD vs MM/DD/YYYY
- Confidence scores for auto-detected mappings
- Comprehensive validation with row-level error reporting
- Background Celery processing with progress tracking
- gabeda_core integration for transaction processing
- Multi-temporal aggregation: hourly, daily, weekly, monthly, quarterly, yearly
- Aggregation metrics: sum, average, min, max, count per dimension
- Mapping template CRUD (save, load, edit, delete templates)
- Upload history with data lineage tracking
- Data quality metrics and scoring (Excellent/Good/Fair/Poor)
- 15-day CSV file retention with scheduled deletion
- Infrastructure monitoring improvements (from retrospective)

**Out of Scope:**
- Real-time streaming data ingestion (batch CSV only)
- Direct POS system API integrations (CSV export from POS, then upload)
- Excel file support (.xlsx) - deferred to post-MVP
- Google Sheets integration - deferred to post-MVP
- Dashboard rendering (Epic 5)
- Benchmarking calculations (Epic 6)
- Multi-file batch upload (single file at a time)

## System Architecture Alignment

This epic aligns with the data processing architecture established in ADR-003 (Asynchronous Processing with Celery) and implements the multi-temporal aggregation strategy from ADR-005.

**Architecture Components:**
- **Backend API Layer:** FastAPI endpoints under `/api/v1/data/` for upload, preview, validation, processing, and status tracking
- **Message Queue:** Redis as Celery broker for async CSV processing tasks
- **Background Workers:** Celery workers process CSV files with gabeda_core engine, execute aggregation pipeline
- **File Storage:** Local filesystem (development) / S3-compatible (production) for temporary CSV storage
- **Database:** PostgreSQL with transactions table, 6 aggregation tables (hourly through yearly), mapping_templates, uploads tables
- **Cache Layer:** Redis for upload status caching, aggregation result caching (1h TTL)
- **Frontend:** React components (CSVUploadZone, ColumnMapper, FormatDetector, ProcessingStatus) with React Query for server state

**Data Flow:**
```
User → Frontend → API → File Storage → Celery Queue → Worker → gabeda_core → Database
                                                        ↓
                                                  Aggregation Pipeline
                                                        ↓
                                                  Redis Cache
```

**Constraints:**
- CSV files MUST be deleted within 15 days of upload (Chilean Data Protection Law compliance)
- gabeda_core processes transactions in single-loop execution (batch-optimized)
- RLS context MUST be set before any query to transactions or aggregates tables
- Demo companies (is_demo=TRUE) blocked from CSV upload
- File size limit: 10MB per file, 1M transactions maximum per upload
- Aggregation must complete within 5 minutes for 1M transactions (NFR1.6)

## Detailed Design

### Services and Modules

| Service/Module | Responsibility | Inputs | Outputs | Owner |
|----------------|----------------|--------|---------|-------|
| **CSVUploadService** | Handle file upload, storage, preview generation | File bytes, company_id, location_id | Upload record, file path, preview data | Backend |
| **ColumnMappingService** | Auto-detect column mappings, validate mapping configuration | CSV headers, sample rows | Mapping suggestions with confidence scores | Backend |
| **ChileanPOSDetector** | Identify Chilean POS system patterns (Defontana, Buk, Nubox, Siigo) | CSV headers, sample data | POS system name, confidence, badge eligibility | Backend |
| **FormatDetector** | Auto-detect number/date formats (Chilean vs US) | Sample column values | Format type, confidence, parsing config | Backend |
| **DataValidator** | Validate CSV data against mapping, report errors | Mapped CSV data, validation rules | ValidationResult with errors[], warnings[] | Backend |
| **CSVProcessingTask** | Celery task for async CSV processing with gabeda_core | file_path, mapping_id, company_id | Processed transaction count, errors | Backend (Celery) |
| **AggregationPipeline** | Calculate multi-temporal aggregations (6 dimensions) | company_id, location_id, date_range | Aggregated metrics in 6 tables | Backend (Celery) |
| **MappingTemplateService** | CRUD for saved column mapping templates | Template data, company_id | Template record | Backend |
| **UploadHistoryService** | Track upload history, data lineage, quality metrics | Upload metadata, processing results | Upload history record | Backend |
| **FileCleanupTask** | Scheduled task to delete CSV files older than 15 days | N/A (scheduled) | Deleted file count | Backend (Celery Beat) |
| **CSVUploadZone.tsx** | Drag-and-drop upload UI with preview | User file selection | File object, preview table | Frontend |
| **ColumnMapper.tsx** | Column mapping interface with drag-drop | CSV columns, system columns | Mapping configuration | Frontend |
| **FormatDetector.tsx** | Display detected formats with override options | Format detection results | User-confirmed format config | Frontend |
| **ProcessingStatus.tsx** | Real-time processing status with progress | task_id | Status updates, completion state | Frontend |
| **MappingTemplateSelector.tsx** | Dropdown to select/manage saved templates | Template list | Selected template | Frontend |
| **UploadHistory.tsx** | Upload history list with filters | Upload records | History display, detail modals | Frontend |
| **DataQualityReport.tsx** | Quality metrics visualization | Quality scores, trends | Charts, recommendations | Frontend |

### Data Models and Contracts

**Database Schema:**

```sql
-- Transactions table (core data storage)
CREATE TABLE transactions (
    id BIGSERIAL PRIMARY KEY,
    company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    location_id INTEGER NOT NULL REFERENCES locations(id) ON DELETE CASCADE,
    upload_id INTEGER NOT NULL REFERENCES uploads(id) ON DELETE CASCADE,

    -- Required fields (from CSV mapping)
    transaction_dt TIMESTAMP NOT NULL,
    transaction_id VARCHAR(255) NOT NULL,
    product_id VARCHAR(255) NOT NULL,
    quantity DECIMAL(15, 4) NOT NULL,
    price_total DECIMAL(15, 2) NOT NULL,

    -- Optional fields
    trans_type VARCHAR(100),
    customer_id VARCHAR(255),
    description TEXT,
    category VARCHAR(255),
    unit_type VARCHAR(50),
    stock_level INTEGER,

    -- Inferable/calculated fields
    cost_unit DECIMAL(15, 4),
    cost_total DECIMAL(15, 2),
    price_unit DECIMAL(15, 4),
    discount_total DECIMAL(15, 2) DEFAULT 0,
    commission_total DECIMAL(15, 2) DEFAULT 0,
    margin DECIMAL(15, 4),

    -- Metadata
    created_at TIMESTAMP DEFAULT NOW(),

    -- Composite unique constraint per company
    UNIQUE(company_id, transaction_id, transaction_dt)
);

-- Indexes for query performance
CREATE INDEX idx_transactions_company_location ON transactions(company_id, location_id);
CREATE INDEX idx_transactions_dt ON transactions(company_id, transaction_dt DESC);
CREATE INDEX idx_transactions_product ON transactions(company_id, product_id);

-- RLS policy
ALTER TABLE transactions ENABLE ROW LEVEL SECURITY;
CREATE POLICY tenant_isolation_policy ON transactions
    USING (company_id = current_setting('app.current_tenant', TRUE)::INTEGER);

-- Uploads table (data lineage tracking)
CREATE TABLE uploads (
    id SERIAL PRIMARY KEY,
    company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    location_id INTEGER NOT NULL REFERENCES locations(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id),
    mapping_template_id INTEGER REFERENCES mapping_templates(id),

    -- File info
    file_name VARCHAR(500) NOT NULL,
    file_size_bytes BIGINT NOT NULL,
    file_path VARCHAR(1000), -- NULL after 15-day deletion

    -- Processing info
    mode VARCHAR(10) NOT NULL CHECK (mode IN ('replace', 'append')),
    status VARCHAR(20) NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'validating', 'processing', 'aggregating', 'completed', 'failed')),
    task_id VARCHAR(100), -- Celery task ID

    -- Results
    rows_total INTEGER,
    rows_processed INTEGER,
    rows_rejected INTEGER,
    rejection_rate DECIMAL(5, 2),
    processing_time_ms INTEGER,
    error_log TEXT,

    -- Quality metrics
    completeness_score DECIMAL(5, 2), -- % of optional fields populated
    anomaly_count INTEGER DEFAULT 0,
    quality_score VARCHAR(20) CHECK (quality_score IN ('excellent', 'good', 'fair', 'poor')),

    -- Timestamps
    uploaded_at TIMESTAMP DEFAULT NOW(),
    validated_at TIMESTAMP,
    processed_at TIMESTAMP,
    aggregated_at TIMESTAMP,
    file_deleted_at TIMESTAMP,

    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- RLS for uploads
ALTER TABLE uploads ENABLE ROW LEVEL SECURITY;
CREATE POLICY tenant_isolation_policy ON uploads
    USING (company_id = current_setting('app.current_tenant', TRUE)::INTEGER);

-- Mapping templates table
CREATE TABLE mapping_templates (
    id SERIAL PRIMARY KEY,
    company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    location_id INTEGER REFERENCES locations(id) ON DELETE SET NULL, -- NULL = company-wide

    name VARCHAR(255) NOT NULL,
    mapping_config JSONB NOT NULL, -- Column mappings
    format_config JSONB NOT NULL, -- Date/number format settings
    detected_pos_system VARCHAR(100), -- Defontana, Buk, Nubox, etc.

    is_default BOOLEAN DEFAULT FALSE,
    last_used_at TIMESTAMP,

    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),

    UNIQUE(company_id, name)
);

-- RLS for mapping_templates
ALTER TABLE mapping_templates ENABLE ROW LEVEL SECURITY;
CREATE POLICY tenant_isolation_policy ON mapping_templates
    USING (company_id = current_setting('app.current_tenant', TRUE)::INTEGER);

-- Aggregation tables (6 time dimensions)
-- Each table has same structure, partitioned by company_id and location_id

CREATE TABLE aggregates_hourly (
    id BIGSERIAL PRIMARY KEY,
    company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    location_id INTEGER NOT NULL REFERENCES locations(id) ON DELETE CASCADE,
    period_start TIMESTAMP NOT NULL,

    -- Metrics
    revenue_sum DECIMAL(15, 2) NOT NULL,
    revenue_avg DECIMAL(15, 2),
    transaction_count INTEGER NOT NULL,
    quantity_sum DECIMAL(15, 4),
    cost_sum DECIMAL(15, 2),
    margin_avg DECIMAL(15, 4),

    -- Growth metrics (vs previous period)
    revenue_growth_pct DECIMAL(8, 4),
    transaction_growth_pct DECIMAL(8, 4),

    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),

    UNIQUE(company_id, location_id, period_start)
);

-- Create same structure for other time dimensions
CREATE TABLE aggregates_daily (LIKE aggregates_hourly INCLUDING ALL);
CREATE TABLE aggregates_weekly (LIKE aggregates_hourly INCLUDING ALL);
CREATE TABLE aggregates_monthly (LIKE aggregates_hourly INCLUDING ALL);
CREATE TABLE aggregates_quarterly (LIKE aggregates_hourly INCLUDING ALL);
CREATE TABLE aggregates_yearly (LIKE aggregates_hourly INCLUDING ALL);

-- RLS policies for all aggregate tables
ALTER TABLE aggregates_hourly ENABLE ROW LEVEL SECURITY;
ALTER TABLE aggregates_daily ENABLE ROW LEVEL SECURITY;
ALTER TABLE aggregates_weekly ENABLE ROW LEVEL SECURITY;
ALTER TABLE aggregates_monthly ENABLE ROW LEVEL SECURITY;
ALTER TABLE aggregates_quarterly ENABLE ROW LEVEL SECURITY;
ALTER TABLE aggregates_yearly ENABLE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation_policy ON aggregates_hourly
    USING (company_id = current_setting('app.current_tenant', TRUE)::INTEGER);
CREATE POLICY tenant_isolation_policy ON aggregates_daily
    USING (company_id = current_setting('app.current_tenant', TRUE)::INTEGER);
CREATE POLICY tenant_isolation_policy ON aggregates_weekly
    USING (company_id = current_setting('app.current_tenant', TRUE)::INTEGER);
CREATE POLICY tenant_isolation_policy ON aggregates_monthly
    USING (company_id = current_setting('app.current_tenant', TRUE)::INTEGER);
CREATE POLICY tenant_isolation_policy ON aggregates_quarterly
    USING (company_id = current_setting('app.current_tenant', TRUE)::INTEGER);
CREATE POLICY tenant_isolation_policy ON aggregates_yearly
    USING (company_id = current_setting('app.current_tenant', TRUE)::INTEGER);

-- Indexes for dashboard queries
CREATE INDEX idx_agg_hourly_lookup ON aggregates_hourly(company_id, location_id, period_start DESC);
CREATE INDEX idx_agg_daily_lookup ON aggregates_daily(company_id, location_id, period_start DESC);
CREATE INDEX idx_agg_weekly_lookup ON aggregates_weekly(company_id, location_id, period_start DESC);
CREATE INDEX idx_agg_monthly_lookup ON aggregates_monthly(company_id, location_id, period_start DESC);
CREATE INDEX idx_agg_quarterly_lookup ON aggregates_quarterly(company_id, location_id, period_start DESC);
CREATE INDEX idx_agg_yearly_lookup ON aggregates_yearly(company_id, location_id, period_start DESC);
```

**Pydantic Models (Backend):**

```python
from pydantic import BaseModel, Field, validator
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum

class UploadMode(str, Enum):
    REPLACE = "replace"
    APPEND = "append"

class UploadStatus(str, Enum):
    PENDING = "pending"
    VALIDATING = "validating"
    PROCESSING = "processing"
    AGGREGATING = "aggregating"
    COMPLETED = "completed"
    FAILED = "failed"

class QualityScore(str, Enum):
    EXCELLENT = "excellent"  # >95%
    GOOD = "good"           # 85-95%
    FAIR = "fair"           # 70-85%
    POOR = "poor"           # <70%

class ConfidenceLevel(str, Enum):
    HIGH = "high"       # >90% confidence
    MEDIUM = "medium"   # 70-90%
    LOW = "low"         # <70%

# Column mapping types
class SystemColumn(str, Enum):
    # Required
    IN_DT = "in_dt"
    IN_TRANS_ID = "in_trans_id"
    IN_PRODUCT_ID = "in_product_id"
    IN_QUANTITY = "in_quantity"
    IN_PRICE_TOTAL = "in_price_total"
    # Optional
    IN_TRANS_TYPE = "in_trans_type"
    IN_CUSTOMER_ID = "in_customer_id"
    IN_DESCRIPTION = "in_description"
    IN_CATEGORY = "in_category"
    IN_UNIT_TYPE = "in_unit_type"
    IN_STOCK = "in_stock"
    # Inferable
    IN_COST_UNIT = "in_cost_unit"
    IN_COST_TOTAL = "in_cost_total"
    IN_PRICE_UNIT = "in_price_unit"
    IN_DISCOUNT_TOTAL = "in_discount_total"
    IN_COMMISSION_TOTAL = "in_commission_total"
    IN_MARGIN = "in_margin"

class ColumnMappingSuggestion(BaseModel):
    csv_column: str
    system_column: SystemColumn
    confidence: ConfidenceLevel
    sample_values: List[str] = Field(max_length=3)
    reason: str  # Why this mapping was suggested

class FormatDetectionResult(BaseModel):
    number_format: str  # "chilean" (1.234,56) or "us" (1,234.56)
    number_confidence: ConfidenceLevel
    date_format: str  # "DD/MM/YYYY", "YYYY-MM-DD", "MM/DD/YYYY"
    date_confidence: ConfidenceLevel
    detected_pos_system: Optional[str]  # Defontana, Buk, Nubox, Siigo, generic
    pos_badge_eligible: bool

class MappingConfig(BaseModel):
    column_mappings: Dict[str, SystemColumn]  # csv_col -> system_col
    format_config: FormatDetectionResult
    unmapped_columns: List[str] = []

class UploadPreviewRequest(BaseModel):
    file_name: str
    content_base64: str  # First 100KB for preview

class UploadPreviewResponse(BaseModel):
    columns: List[str]
    preview_rows: List[Dict[str, Any]]  # First 10 rows
    row_count_estimate: int
    file_size_mb: float
    mapping_suggestions: List[ColumnMappingSuggestion]
    format_detection: FormatDetectionResult

class UploadRequest(BaseModel):
    location_id: int
    mode: UploadMode
    mapping_config: MappingConfig
    save_template: bool = False
    template_name: Optional[str] = None

class ValidationError(BaseModel):
    row_number: int
    column: str
    value: str
    error_type: str  # "invalid_date", "invalid_number", "missing_required", "duplicate"
    message: str
    suggested_fix: Optional[str]

class ValidationResult(BaseModel):
    is_valid: bool
    total_rows: int
    valid_rows: int
    error_count: int
    warning_count: int
    errors: List[ValidationError]
    warnings: List[ValidationError]

class UploadResponse(BaseModel):
    upload_id: int
    task_id: str
    status: UploadStatus
    message: str

class ProcessingStatusResponse(BaseModel):
    upload_id: int
    status: UploadStatus
    progress_pct: Optional[float]
    rows_processed: Optional[int]
    rows_total: Optional[int]
    estimated_remaining_seconds: Optional[int]
    errors: List[ValidationError] = []
    quality_score: Optional[QualityScore]

class MappingTemplateCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    location_id: Optional[int] = None
    mapping_config: MappingConfig
    is_default: bool = False

class MappingTemplateResponse(BaseModel):
    id: int
    company_id: int
    location_id: Optional[int]
    name: str
    mapping_config: MappingConfig
    detected_pos_system: Optional[str]
    is_default: bool
    last_used_at: Optional[datetime]
    created_at: datetime

class UploadHistoryItem(BaseModel):
    id: int
    file_name: str
    location_name: str
    mode: UploadMode
    status: UploadStatus
    rows_processed: Optional[int]
    quality_score: Optional[QualityScore]
    uploaded_by: str
    uploaded_at: datetime
    can_download: bool  # True if within 15-day retention

class DataQualityMetrics(BaseModel):
    upload_id: int
    total_rows: int
    clean_rows: int
    rejected_rows: int
    rejection_rate_pct: float
    completeness_score_pct: float  # % of optional fields populated
    anomaly_count: int
    quality_score: QualityScore
    recommendations: List[str]
```

**TypeScript Interfaces (Frontend):**

```typescript
// Enums
type UploadMode = 'replace' | 'append';
type UploadStatus = 'pending' | 'validating' | 'processing' | 'aggregating' | 'completed' | 'failed';
type QualityScore = 'excellent' | 'good' | 'fair' | 'poor';
type ConfidenceLevel = 'high' | 'medium' | 'low';

type SystemColumn =
  | 'in_dt' | 'in_trans_id' | 'in_product_id' | 'in_quantity' | 'in_price_total'
  | 'in_trans_type' | 'in_customer_id' | 'in_description' | 'in_category'
  | 'in_unit_type' | 'in_stock' | 'in_cost_unit' | 'in_cost_total'
  | 'in_price_unit' | 'in_discount_total' | 'in_commission_total' | 'in_margin';

// Column Mapping
interface ColumnMappingSuggestion {
  csv_column: string;
  system_column: SystemColumn;
  confidence: ConfidenceLevel;
  sample_values: string[];
  reason: string;
}

interface FormatDetectionResult {
  number_format: 'chilean' | 'us';
  number_confidence: ConfidenceLevel;
  date_format: 'DD/MM/YYYY' | 'YYYY-MM-DD' | 'MM/DD/YYYY';
  date_confidence: ConfidenceLevel;
  detected_pos_system?: string;
  pos_badge_eligible: boolean;
}

interface MappingConfig {
  column_mappings: Record<string, SystemColumn>;
  format_config: FormatDetectionResult;
  unmapped_columns: string[];
}

// Upload Preview
interface UploadPreviewResponse {
  columns: string[];
  preview_rows: Record<string, unknown>[];
  row_count_estimate: number;
  file_size_mb: number;
  mapping_suggestions: ColumnMappingSuggestion[];
  format_detection: FormatDetectionResult;
}

// Upload Request/Response
interface UploadRequest {
  location_id: number;
  mode: UploadMode;
  mapping_config: MappingConfig;
  save_template: boolean;
  template_name?: string;
}

interface UploadResponse {
  upload_id: number;
  task_id: string;
  status: UploadStatus;
  message: string;
}

// Validation
interface ValidationError {
  row_number: number;
  column: string;
  value: string;
  error_type: string;
  message: string;
  suggested_fix?: string;
}

// Processing Status
interface ProcessingStatusResponse {
  upload_id: number;
  status: UploadStatus;
  progress_pct?: number;
  rows_processed?: number;
  rows_total?: number;
  estimated_remaining_seconds?: number;
  errors: ValidationError[];
  quality_score?: QualityScore;
}

// Mapping Templates
interface MappingTemplate {
  id: number;
  company_id: number;
  location_id?: number;
  name: string;
  mapping_config: MappingConfig;
  detected_pos_system?: string;
  is_default: boolean;
  last_used_at?: string;
  created_at: string;
}

// Upload History
interface UploadHistoryItem {
  id: number;
  file_name: string;
  location_name: string;
  mode: UploadMode;
  status: UploadStatus;
  rows_processed?: number;
  quality_score?: QualityScore;
  uploaded_by: string;
  uploaded_at: string;
  can_download: boolean;
}

// Data Quality
interface DataQualityMetrics {
  upload_id: number;
  total_rows: number;
  clean_rows: number;
  rejected_rows: number;
  rejection_rate_pct: number;
  completeness_score_pct: number;
  anomaly_count: number;
  quality_score: QualityScore;
  recommendations: string[];
}
```

### APIs and Interfaces

**Upload Endpoints:**

```python
# POST /api/v1/data/preview - Generate upload preview with auto-detection
@router.post("/data/preview", response_model=UploadPreviewResponse)
async def preview_upload(
    file: UploadFile,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> UploadPreviewResponse:
    """
    Parse first 10 rows of CSV, detect columns, suggest mappings.

    Flow:
    1. Validate file extension (.csv) and size (<10MB)
    2. Parse CSV headers and first 10 rows
    3. Run ChileanPOSDetector on headers
    4. Run FormatDetector on sample values
    5. Generate ColumnMappingSuggestions with confidence scores
    6. Return preview data for UI display

    Errors:
    - 400: Invalid file type, file too large
    - 422: CSV parsing error
    """

# POST /api/v1/data/upload - Upload and process CSV file
@router.post("/data/upload", response_model=UploadResponse)
async def upload_csv(
    file: UploadFile,
    request: UploadRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> UploadResponse:
    """
    Upload CSV file and queue for background processing.

    Flow:
    1. Check if demo company (block with 400: "This is a demo account")
    2. Validate file and mapping configuration
    3. Save file to storage (local/S3)
    4. Create upload record with status="pending"
    5. Queue Celery task: process_csv_task.delay(upload_id)
    6. If save_template=True, create/update mapping template
    7. Return upload_id and task_id for status polling

    Errors:
    - 400: Demo company, invalid file, missing required mappings
    - 422: Validation error
    """

# GET /api/v1/data/status/{upload_id} - Get processing status
@router.get("/data/status/{upload_id}", response_model=ProcessingStatusResponse)
async def get_upload_status(
    upload_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> ProcessingStatusResponse:
    """
    Get current processing status for upload.

    Returns:
    - Status: pending/validating/processing/aggregating/completed/failed
    - Progress percentage (if processing)
    - Rows processed / total
    - Errors (if any)
    - Quality score (if completed)

    Used by frontend for polling during upload.
    """

# POST /api/v1/data/validate - Validate CSV without processing
@router.post("/data/validate", response_model=ValidationResult)
async def validate_csv(
    file: UploadFile,
    mapping_config: MappingConfig,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> ValidationResult:
    """
    Validate entire CSV file against mapping configuration.

    Returns detailed error report without actually processing data.
    Useful for "dry run" before committing to upload.
    """

# GET /api/v1/data/uploads/{upload_id}/rejected - Download rejected rows
@router.get("/data/uploads/{upload_id}/rejected")
async def download_rejected_rows(
    upload_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> FileResponse:
    """
    Download CSV with rejected rows and error reasons.

    Columns: original data + error_reason + suggested_fix
    """

# GET /api/v1/data/uploads/{upload_id}/original - Download original CSV
@router.get("/data/uploads/{upload_id}/original")
async def download_original_csv(
    upload_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> FileResponse:
    """
    Download original uploaded CSV file.

    Only available within 15-day retention period.

    Errors:
    - 404: File deleted (past retention period)
    """
```

**Mapping Template Endpoints:**

```python
# GET /api/v1/mapping-templates - List all templates for company
@router.get("/mapping-templates", response_model=List[MappingTemplateResponse])
async def list_mapping_templates(
    location_id: Optional[int] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> List[MappingTemplateResponse]:
    """
    List all mapping templates for current company.
    Optionally filter by location_id.
    """

# POST /api/v1/mapping-templates - Create new template
@router.post("/mapping-templates", response_model=MappingTemplateResponse)
async def create_mapping_template(
    template: MappingTemplateCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> MappingTemplateResponse:
    """
    Create new mapping template.
    If is_default=True, unset previous default for location.
    """

# PUT /api/v1/mapping-templates/{template_id} - Update template
@router.put("/mapping-templates/{template_id}", response_model=MappingTemplateResponse)
async def update_mapping_template(
    template_id: int,
    template: MappingTemplateCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> MappingTemplateResponse:
    """Update existing mapping template."""

# DELETE /api/v1/mapping-templates/{template_id} - Delete template
@router.delete("/mapping-templates/{template_id}", status_code=204)
async def delete_mapping_template(
    template_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete mapping template. Confirm if it's the default template."""
```

**Upload History Endpoints:**

```python
# GET /api/v1/data/uploads - List upload history
@router.get("/data/uploads", response_model=List[UploadHistoryItem])
async def list_uploads(
    location_id: Optional[int] = None,
    status: Optional[UploadStatus] = None,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    limit: int = 50,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> List[UploadHistoryItem]:
    """List upload history with optional filters."""

# GET /api/v1/data/uploads/{upload_id} - Get upload details
@router.get("/data/uploads/{upload_id}")
async def get_upload_detail(
    upload_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get detailed upload info including:
    - File info, processing results
    - Mapping template used
    - Quality metrics
    - Error log (if failed)
    """

# GET /api/v1/data/uploads/{upload_id}/quality - Get data quality report
@router.get("/data/uploads/{upload_id}/quality", response_model=DataQualityMetrics)
async def get_quality_report(
    upload_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> DataQualityMetrics:
    """Get detailed data quality metrics and recommendations."""
```

**Format Detection Endpoint:**

```python
# POST /api/v1/data/detect-format - Detect number/date formats
@router.post("/data/detect-format", response_model=FormatDetectionResult)
async def detect_format(
    sample_data: List[Dict[str, str]],  # First 100 rows
    current_user: User = Depends(get_current_user)
) -> FormatDetectionResult:
    """
    Analyze sample data to detect:
    - Number format (Chilean 1.234,56 vs US 1,234.56)
    - Date format (DD/MM/YYYY, YYYY-MM-DD, MM/DD/YYYY)
    - Chilean POS system (Defontana, Buk, Nubox, Siigo)

    Returns confidence scores for each detection.
    """
```

### Workflows and Sequencing

**Workflow 1: Complete CSV Upload Flow**

```
User → Frontend → Backend → Celery → Database

1. User navigates to /upload page
2. User drags CSV file onto CSVUploadZone component
3. Frontend:
   a. Validate file extension (.csv), size (<10MB)
   b. Parse first 10 rows with papaparse.js
   c. Display UploadPreview component with columns and sample data

4. POST /api/v1/data/preview with file
5. Backend:
   a. Parse CSV headers and first 100 rows
   b. ChileanPOSDetector.detect(headers, sample_rows)
      - Check for Defontana patterns: "Fecha Venta", "Total Neto", "RUT Cliente"
      - Check for Buk patterns: "fecha_transaccion", "monto_total"
      - Check for Nubox patterns: "FECHA", "MONTO", "PRODUCTO"
      - Return: {system: "Defontana", confidence: HIGH, badge_eligible: true}
   c. FormatDetector.detect(sample_values)
      - Analyze numeric columns for decimal separator
      - Analyze date columns for format patterns
      - Return: {number_format: "chilean", date_format: "DD/MM/YYYY", confidence: HIGH}
   d. ColumnMappingService.suggest_mappings(headers, sample_rows, pos_system)
      - Match headers to SystemColumn enum using keyword patterns
      - Return list of ColumnMappingSuggestion with confidence scores
   e. Return UploadPreviewResponse

6. Frontend displays ColumnMapper component:
   a. Show detected mappings with confidence indicators
   b. Show format detection result with override option
   c. Show "Chilean POS Tested ✅" badge if eligible
   d. User confirms/adjusts mappings

7. User selects:
   a. Upload mode: Replace or Append
   b. Location (if 2+ locations)
   c. Optionally: "Save as template" checkbox + template name

8. User clicks "Upload & Process"
9. POST /api/v1/data/upload with file + UploadRequest
10. Backend:
    a. Check company.is_demo → 400 if true
    b. Validate MappingConfig (required columns mapped)
    c. Save file to storage: /uploads/{company_id}/{timestamp}_{filename}.csv
    d. Create upload record with status="pending"
    e. If save_template: Create/update MappingTemplate
    f. Queue Celery task: process_csv_task.delay(upload_id)
    g. Return UploadResponse with upload_id, task_id

11. Frontend shows ProcessingStatus component
12. Frontend polls GET /api/v1/data/status/{upload_id} every 2 seconds

13. Celery Worker executes process_csv_task(upload_id):
    a. Update status → "validating"
    b. Load file from storage
    c. DataValidator.validate_all(csv_data, mapping_config)
       - Check required columns present
       - Parse dates with detected format
       - Parse numbers with detected format
       - Check for duplicate transaction_ids
       - Detect outliers (>3 std deviations)
    d. If validation fails: Update status → "failed", store errors, return
    e. Update status → "processing"
    f. If mode="replace": DELETE FROM transactions WHERE location_id
    g. Process with gabeda_core:
       - Parse CSV with mapping configuration
       - Calculate inferable fields (margin, unit prices)
       - Batch insert into transactions (1000 rows/batch)
       - Update progress in Redis cache
    h. Update status → "aggregating"
    i. Trigger AggregationPipeline.run(company_id, location_id, date_range)
    j. Calculate quality metrics
    k. Update status → "completed", store results

14. AggregationPipeline.run():
    a. Calculate hourly aggregates (last 7 days only)
    b. Calculate daily aggregates (last 90 days)
    c. Calculate weekly aggregates (last 52 weeks)
    d. Calculate monthly aggregates (all time)
    e. Calculate quarterly aggregates (all time)
    f. Calculate yearly aggregates (all time)
    g. Each calculation: SUM(revenue), AVG(revenue), COUNT(*), growth %
    h. UPSERT into respective aggregates_* tables
    i. Invalidate Redis cache for dashboard queries

15. Frontend receives status="completed"
16. Show success message: "✓ 3,421 transactions processed"
17. Show DataQualityReport with quality score
18. "View Dashboard →" button redirects to /dashboard
```

**Workflow 2: Chilean POS Detection Algorithm**

```python
CHILEAN_POS_PATTERNS = {
    "defontana": {
        "keywords": ["fecha venta", "total neto", "rut cliente", "folio", "sucursal"],
        "column_patterns": {
            "fecha": ["fecha", "fecha_venta", "date"],
            "total": ["total", "total_neto", "monto"],
            "producto": ["producto", "item", "descripcion"],
        }
    },
    "buk": {
        "keywords": ["fecha_transaccion", "monto_total", "rut_trabajador"],
        "column_patterns": {...}
    },
    "nubox": {
        "keywords": ["FECHA", "MONTO", "DOCUMENTO", "RUT"],
        "column_patterns": {...}
    },
    "siigo": {
        "keywords": ["fecha_documento", "valor_total", "nit"],
        "column_patterns": {...}
    }
}

def detect_chilean_pos(headers: List[str], sample_rows: List[dict]) -> POSDetectionResult:
    """Detect Chilean POS system from CSV headers and data patterns."""

    headers_lower = [h.lower().strip() for h in headers]

    for system, patterns in CHILEAN_POS_PATTERNS.items():
        keyword_matches = sum(1 for kw in patterns["keywords"]
                            if any(kw in h for h in headers_lower))

        if keyword_matches >= 2:  # At least 2 keyword matches
            confidence = HIGH if keyword_matches >= 3 else MEDIUM
            return POSDetectionResult(
                system=system,
                confidence=confidence,
                badge_eligible=True,
                matched_patterns=patterns["column_patterns"]
            )

    # Generic Chilean format detection (number/date patterns)
    if _detect_chilean_number_format(sample_rows):
        return POSDetectionResult(
            system="generic_chilean",
            confidence=MEDIUM,
            badge_eligible=False,
            matched_patterns={}
        )

    return POSDetectionResult(system=None, confidence=LOW, badge_eligible=False)
```

**Workflow 3: Multi-Temporal Aggregation Pipeline**

```python
@celery_app.task(bind=True, max_retries=3)
def trigger_aggregation(self, company_id: int, location_id: int,
                        start_date: datetime, end_date: datetime):
    """
    Calculate aggregates for all 6 time dimensions.

    Execution order:
    1. Hourly (fastest, most granular)
    2. Daily (uses hourly as source for optimization)
    3. Weekly (uses daily)
    4. Monthly (uses daily)
    5. Quarterly (uses monthly)
    6. Yearly (uses monthly)
    """
    try:
        with get_db_session() as db:
            # Set RLS context
            db.execute(text(f"SELECT set_config('app.current_tenant', '{company_id}', false)"))

            # 1. Hourly aggregates (raw transactions → hourly)
            _aggregate_hourly(db, company_id, location_id, start_date, end_date)

            # 2. Daily aggregates (transactions → daily)
            _aggregate_daily(db, company_id, location_id, start_date, end_date)

            # 3. Weekly aggregates (daily → weekly)
            _aggregate_weekly(db, company_id, location_id, start_date, end_date)

            # 4. Monthly aggregates (daily → monthly)
            _aggregate_monthly(db, company_id, location_id, start_date, end_date)

            # 5. Quarterly aggregates (monthly → quarterly)
            _aggregate_quarterly(db, company_id, location_id, start_date, end_date)

            # 6. Yearly aggregates (monthly → yearly)
            _aggregate_yearly(db, company_id, location_id, start_date, end_date)

            # Invalidate Redis cache
            _invalidate_dashboard_cache(company_id, location_id)

    except Exception as e:
        logger.error(f"Aggregation failed: {e}")
        raise self.retry(exc=e, countdown=60)  # Retry in 60 seconds

def _aggregate_monthly(db, company_id, location_id, start_date, end_date):
    """
    SQL for monthly aggregation with growth calculation.
    """
    sql = text("""
        INSERT INTO aggregates_monthly
            (company_id, location_id, period_start, revenue_sum, revenue_avg,
             transaction_count, quantity_sum, cost_sum, margin_avg,
             revenue_growth_pct, transaction_growth_pct)
        SELECT
            company_id,
            location_id,
            DATE_TRUNC('month', transaction_dt) as period_start,
            SUM(price_total) as revenue_sum,
            AVG(price_total) as revenue_avg,
            COUNT(*) as transaction_count,
            SUM(quantity) as quantity_sum,
            SUM(cost_total) as cost_sum,
            AVG(margin) as margin_avg,
            -- Growth vs previous month
            (SUM(price_total) - LAG(SUM(price_total)) OVER (
                PARTITION BY company_id, location_id
                ORDER BY DATE_TRUNC('month', transaction_dt)
            )) / NULLIF(LAG(SUM(price_total)) OVER (
                PARTITION BY company_id, location_id
                ORDER BY DATE_TRUNC('month', transaction_dt)
            ), 0) * 100 as revenue_growth_pct,
            -- Same for transaction count
            (COUNT(*) - LAG(COUNT(*)) OVER (...)) / NULLIF(LAG(COUNT(*)) OVER (...), 0) * 100
        FROM transactions
        WHERE company_id = :company_id
          AND location_id = :location_id
          AND transaction_dt BETWEEN :start_date AND :end_date
        GROUP BY company_id, location_id, DATE_TRUNC('month', transaction_dt)
        ON CONFLICT (company_id, location_id, period_start)
        DO UPDATE SET
            revenue_sum = EXCLUDED.revenue_sum,
            revenue_avg = EXCLUDED.revenue_avg,
            transaction_count = EXCLUDED.transaction_count,
            quantity_sum = EXCLUDED.quantity_sum,
            cost_sum = EXCLUDED.cost_sum,
            margin_avg = EXCLUDED.margin_avg,
            revenue_growth_pct = EXCLUDED.revenue_growth_pct,
            transaction_growth_pct = EXCLUDED.transaction_growth_pct,
            updated_at = NOW()
    """)
    db.execute(sql, {
        "company_id": company_id,
        "location_id": location_id,
        "start_date": start_date,
        "end_date": end_date
    })
```

**Workflow 4: File Cleanup Scheduled Task**

```python
@celery_app.task
def cleanup_expired_csv_files():
    """
    Scheduled task (runs nightly at 3 AM) to delete CSV files older than 15 days.

    Chilean Data Protection Law 19.628 compliance.
    """
    retention_days = 15
    cutoff_date = datetime.now() - timedelta(days=retention_days)

    with get_db_session() as db:
        # Find uploads with files older than 15 days
        expired_uploads = db.execute(text("""
            SELECT id, file_path
            FROM uploads
            WHERE file_path IS NOT NULL
              AND uploaded_at < :cutoff_date
              AND file_deleted_at IS NULL
        """), {"cutoff_date": cutoff_date}).fetchall()

        deleted_count = 0
        for upload in expired_uploads:
            try:
                # Delete physical file
                if os.path.exists(upload.file_path):
                    os.remove(upload.file_path)

                # Mark as deleted in database
                db.execute(text("""
                    UPDATE uploads
                    SET file_path = NULL, file_deleted_at = NOW()
                    WHERE id = :upload_id
                """), {"upload_id": upload.id})

                deleted_count += 1

            except Exception as e:
                logger.error(f"Failed to delete file {upload.file_path}: {e}")

        db.commit()
        logger.info(f"Cleaned up {deleted_count} expired CSV files")

        return {"deleted_count": deleted_count}

# Celery Beat schedule (in celery_app.py)
CELERY_BEAT_SCHEDULE = {
    'cleanup-expired-csv-files': {
        'task': 'app.workers.tasks.cleanup_expired_csv_files',
        'schedule': crontab(hour=3, minute=0),  # Daily at 3 AM
    },
}
```

**Workflow 5: Replace vs Append Mode**

```
Replace Mode:
1. User selects "Replace (overwrite all data for this location)"
2. Frontend shows confirmation: "This will delete all existing transactions for [Location]. Continue?"
3. User confirms
4. Backend:
   a. BEGIN TRANSACTION
   b. DELETE FROM transactions WHERE company_id AND location_id
   c. DELETE affected rows from all aggregates_* tables
   d. Process new CSV data
   e. INSERT new transactions
   f. Recalculate ALL aggregates (full history)
   g. COMMIT TRANSACTION
5. Dashboard shows fresh data

Append Mode:
1. User selects "Append (add to existing data)"
2. Backend:
   a. Validate no duplicate transaction_ids exist
   b. If duplicates found: Return error with duplicate rows
   c. INSERT new transactions only
   d. Recalculate aggregates only for affected date range:
      - Find MIN(new_transaction_date)
      - Recalculate aggregates from that date forward
5. Dashboard shows combined data
```

## Non-Functional Requirements

### Performance

- **File Upload:** <5 seconds for 10MB file upload to storage
- **Preview Generation:** <3 seconds for first 10 rows + format detection
- **Validation:** <30 seconds for 100K row CSV validation
- **Processing:** <2 minutes for 100K transactions (batch insert 1,000 rows/batch)
- **Aggregation:** <5 minutes for 1M transactions across 6 time dimensions (NFR1.6)
- **Status Polling:** <200ms response time for GET /data/status endpoint
- **Dashboard Query:** <500ms for any aggregation query (uses pre-calculated tables)
- **Concurrent Uploads:** Support 10 simultaneous uploads per company without degradation

Performance targets align with NFR1.6 from PRD (aggregation <5 min for 1M transactions) and NFR1.8 (API response <500ms p95).

### Security

- **Multi-Tenant Isolation (CRITICAL):**
  - All data tables (transactions, uploads, mapping_templates, aggregates_*) have RLS policies
  - `app.current_tenant` context set from JWT `tenant_id` claim only
  - Celery tasks receive `company_id` as parameter, set RLS context before any query
  - File paths include `company_id` prefix to prevent cross-tenant file access
  - Log all cross-tenant access attempts as security incidents

- **Demo Company Block:**
  - Upload endpoint checks `company.is_demo` flag
  - Returns 400: "This is a demo account" if demo company
  - Prevents synthetic data pollution in production

- **File Upload Security:**
  - Validate file extension (.csv only)
  - Validate MIME type (text/csv, application/csv)
  - Scan for malicious content (no executable code in CSV)
  - Limit file size to 10MB
  - Store files outside web root, use signed URLs for download

- **Input Validation:**
  - Sanitize all CSV column names (prevent injection)
  - Validate mapping configuration against allowed SystemColumn enum
  - Parameterized queries for all database operations
  - No raw SQL string concatenation

- **Authorization:**
  - Upload endpoints: Owner, Manager, Analyst roles (not Viewer)
  - Template management: Owner, Manager roles only
  - Upload history: All roles can view own company data
  - Original file download: Owner, Manager only

### Reliability/Availability

- **Celery Task Reliability:**
  - Tasks use `acks_late=True` for at-least-once delivery
  - Max retries: 3 with exponential backoff (60s, 120s, 240s)
  - Failed tasks logged with full stack trace
  - Dead letter queue for unrecoverable failures

- **Transaction Safety:**
  - CSV processing uses database transactions (ACID)
  - Replace mode: Full transaction with rollback on failure
  - Append mode: Batch inserts with checkpoint recovery
  - Partial uploads not allowed (all or nothing)

- **File Storage:**
  - Local storage in development: `/var/uploads/masmecrece/`
  - Production: S3-compatible storage with redundancy
  - Backup before deletion (15-day retention)

- **Graceful Degradation:**
  - If Celery unavailable: Queue uploads for later processing
  - If Redis unavailable: Direct database queries (slower)
  - If format detection fails: Allow manual configuration

- **Idempotency:**
  - Duplicate upload detection via file hash
  - Transaction deduplication via unique constraint on (company_id, transaction_id, transaction_dt)

### Observability

- **Logging:**
  - Log all upload events: user_id, company_id, file_name, file_size, status
  - Log processing milestones: validation_start, processing_start, aggregation_start, completed
  - Log errors with row numbers and sample data
  - Log format detection results: detected_format, confidence, pos_system
  - Log file cleanup: files_deleted, retention_days

- **Metrics:**
  - Counter: `uploads_total` (labels: company_id, status, mode)
  - Counter: `rows_processed_total` (labels: company_id)
  - Histogram: `upload_processing_duration_seconds`
  - Histogram: `aggregation_duration_seconds` (labels: dimension)
  - Gauge: `pending_uploads_count`
  - Gauge: `celery_worker_count`
  - Counter: `format_detection_total` (labels: format_type, confidence)
  - Counter: `pos_system_detected_total` (labels: system)

- **Tracing:**
  - Distributed tracing for upload flow (span: upload → validate → process → aggregate)
  - Celery task tracing with correlation IDs
  - Database query tracing with execution time

- **Alerts:**
  - Alert if processing queue depth > 50 (backlog)
  - Alert if upload failure rate > 10%
  - Alert if aggregation takes > 10 minutes
  - Alert if Celery workers down
  - Alert if file cleanup task fails

- **Dashboards (Story 4-0-3):**
  - Grafana dashboard: Upload volume, processing time, error rates
  - Celery Flower: Task monitoring, worker status
  - Redis metrics: Queue depth, memory usage

## Dependencies and Integrations

**Backend Dependencies:**
- **FastAPI** (>=0.114.2): REST API framework for upload endpoints
- **SQLModel** (>=0.0.21): ORM for transactions, uploads, mapping_templates, aggregates tables
- **Alembic** (>=1.12.1): Database migrations for new schema
- **asyncpg** (>=0.29.0): PostgreSQL async driver
- **Celery[redis]** (5.5.3): Background task processing for CSV processing and aggregation
- **Redis** (>=5.0.0): Message broker and cache layer
- **Flower** (>=2.0.1): Celery monitoring dashboard
- **python-multipart** (>=0.0.7): File upload handling
- **aiofiles**: Async file operations
- **boto3**: S3 storage integration (production)
- **gabeda_core** (GitHub): Transaction processing engine (custom library)

**Frontend Dependencies:**
- **React** (19.2.0): UI components
- **React Query** (@tanstack/react-query 5.90.7): Server state, polling, cache invalidation
- **papaparse**: Client-side CSV parsing for preview
- **react-dropzone**: Drag-and-drop file upload zone
- **React Hook Form** (7.66.1): Form handling for mapping configuration
- **Zod** (4.1.12): Schema validation
- **Recharts** (3.4.1): Data quality charts
- **date-fns** (4.1.0): Date parsing and formatting
- **react-hot-toast** (2.6.0): Upload progress notifications
- **Tailwind CSS**: Styling for upload components

**External Integrations:**
- **PostgreSQL 15+**: Database with RLS support
- **Redis**: Celery broker, result backend, cache
- **S3/MinIO**: Production file storage (optional, can use local filesystem)

**Internal Service Dependencies:**
- **Authentication Service** (Epic 2): JWT validation, user context
- **RBAC Service** (Epic 2): Role-based authorization (Owner/Manager/Analyst)
- **Company Service** (Epic 3): Company/location lookup, demo check
- **Dashboard Service** (Epic 5): Consumes aggregated data

**gabeda_core Integration:**
```python
from gabeda_core import DataProcessor, ValidationEngine

# Process CSV with gabeda_core
processor = DataProcessor(mapping_config)
result = processor.process_file(file_path, batch_size=1000)

# Validate with gabeda_core
validator = ValidationEngine(rules=VALIDATION_RULES)
validation_result = validator.validate(csv_data)
```

## Acceptance Criteria (Authoritative)

Derived from Epic 4 stories in epics.md:

### AC1: CSV Upload UI (Story 4.1)
1. User can navigate to /upload page and see upload zone
2. User can drag CSV file onto zone OR click "Select File" to browse
3. File validation: .csv extension required, max 10MB size
4. On file selection, frontend displays preview: column names, first 10 rows, file info (name, size, row count estimate)
5. User sees mode selector: "Replace (overwrite existing)" or "Append (add to existing)"
6. User sees location selector dropdown (if 2+ locations exist)
7. "Continue to Mapping →" button navigates to column mapping step
8. If validation fails (wrong type, too large), show error with retry option

### AC2: Smart Column Mapping (Story 4.2)
9. User sees column mapping interface with CSV columns on left, system columns on right
10. System auto-detects likely mappings using Chilean POS patterns with confidence scores (High/Medium/Low)
11. Auto-detected mappings show: "Fecha" → in_dt (High confidence)
12. User can confirm auto-mapping or override with dropdowns
13. Each system column shows: data type, format selector, first 3 sample values
14. Validation shows: required fields mapped (green), optional (blue), unmapped (gray)
15. Required columns must be mapped: in_dt, in_trans_id, in_product_id, in_quantity, in_price_total
16. User can save mapping as template with custom name

### AC3: Chilean POS Format Detection (Story 4.3)
17. System auto-detects number format: Chilean (1.234,56) vs US (1,234.56)
18. System auto-detects date format: DD/MM/YYYY, YYYY-MM-DD, MM/DD/YYYY
19. Format detection shows confidence and preview: "Detected Chilean format (1.234,56) ✅"
20. User can manually override detected format
21. System recognizes Defontana, Buk, Nubox, Siigo export patterns
22. Recognized systems show badge: "Chilean POS Tested ✅"
23. Unrecognized formats show: "Custom format - please map carefully"
24. Format settings save with mapping template

### AC4: CSV Validation (Story 4.4)
25. After mapping, user clicks "Upload & Process" to trigger validation
26. Phase 1 validation: required columns present, data types match, no duplicate IDs, row count < 1M
27. Validation errors show: error type, affected column, row numbers, sample values, suggested fix
28. User can download rejected rows CSV with error reasons
29. User can fix issues and retry upload with same mapping
30. If validation succeeds, show summary: "✓ 3,421 rows validated"

### AC5: Background Processing (Story 4.5)
31. After validation, processing starts as Celery background task
32. User sees: "Processing 3,421 transactions...", progress indicator, estimated time, cancel button
33. User can poll status via /api/v1/data/status/{upload_id}
34. Status returns: processing/completed/failed, progress_pct, rows_processed, errors[]
35. When complete: "✓ Data uploaded successfully!", "3,421 transactions processed", "View Dashboard →" button
36. If failed: error details, download error report, retry button

### AC6: Mapping Template Management (Story 4.6)
37. When saving mapping, user sees dialog: template name, "Set as default" checkbox
38. Template stores: column mappings, format settings, location_id (if location-specific), is_default
39. Next upload auto-loads default template for location (if exists)
40. User can view templates in Settings → Data Templates
41. Template list shows: name, location, last used date, edit/delete actions
42. User can edit template: update mappings, rename, change default status

### AC7: Multi-Temporal Aggregation (Story 4.7)
43. After transaction processing, aggregation pipeline triggers automatically
44. Pipeline calculates 6 dimensions: hourly (7 days), daily (90 days), weekly (52 weeks), monthly/quarterly/yearly (all time)
45. Each dimension calculates: revenue (sum), transaction count, average value, growth %
46. Aggregates stored in 6 separate tables, partitioned by company_id and location_id
47. Aggregation completes within 5 minutes for 1M transactions
48. Dashboard queries use pre-calculated aggregates (not raw transactions)
49. Redis caches aggregate results (1h TTL)

### AC8: Upload History (Story 4.8)
50. User can view upload history at Data → Upload History
51. List shows: upload date/time, file name, location, rows processed, status, uploaded by
52. User can filter by: date range, location, status, user
53. Click upload to view details: file info, processing time, mapping used, errors
54. For failed uploads: error details, rejected rows download, retry button
55. Original CSV download available within 15-day retention period
56. Data lineage shows: CSV → transactions → aggregates pipeline

### AC9: Data Quality Metrics (Story 4.9)
57. After processing, user sees data quality report
58. Report shows: total rows, clean rows, rejected rows, rejection rate %
59. Data completeness: % of optional fields populated
60. Anomalies detected: outliers, suspicious values
61. Quality score: Excellent (>95%), Good (85-95%), Fair (70-85%), Poor (<70%)
62. Quality trends chart: score per upload over time
63. Recommendations shown: "23% missing cost data - add in_cost_total column"

### AC10: Replace vs Append Modes (Story 4.10)
64. Replace mode: Confirmation dialog "This will delete all existing transactions for [Location]"
65. Replace mode: Deletes existing transactions, inserts new, recalculates all aggregates
66. Append mode: Validates no duplicate transaction IDs, appends new rows
67. Append mode: Updates aggregates incrementally (only affected date ranges)
68. Upload history shows mode used: "Replace" or "Append" badge

### AC11: Infrastructure Stories (4-0-1, 4-0-2, 4-0-3)
69. Celery Flower dashboard accessible for task monitoring
70. Task retry with exponential backoff (3 retries max)
71. Database connection pool optimized for concurrent uploads
72. API response time monitoring in Grafana
73. Alerts configured for processing queue depth and failure rate

## Traceability Mapping

| AC# | Spec Section(s) | Component(s)/API(s) | Test Idea |
|-----|-----------------|---------------------|-----------|
| AC1-8 | Services (CSVUploadService), APIs (POST /data/preview, /data/upload) | CSVUploadZone.tsx, UploadPreview.tsx | E2E: Drag file → preview → validate file type/size |
| AC9-16 | Services (ColumnMappingService), Workflows (Mapping) | ColumnMapper.tsx | Integration: Auto-detect Defontana patterns; Unit: Mapping suggestion algorithm |
| AC17-24 | Services (FormatDetector, ChileanPOSDetector), Workflows (Detection) | FormatDetector.tsx | Unit: Parse "1.234,56" as Chilean; Integration: Detect Buk export |
| AC25-30 | Services (DataValidator), APIs (POST /data/validate) | ValidationErrorReport.tsx | Unit: Detect duplicate IDs; Integration: Full file validation |
| AC31-36 | Services (CSVProcessingTask), APIs (GET /data/status) | ProcessingStatus.tsx | Integration: Process 1000 rows via Celery; E2E: Poll status until complete |
| AC37-42 | Services (MappingTemplateService), APIs (/mapping-templates CRUD) | MappingTemplateSelector.tsx | Integration: Save template, reload on new upload |
| AC43-49 | Services (AggregationPipeline), Data Models (aggregates_* tables) | N/A (backend only) | Performance: 1M rows in <5 min; Unit: Growth % calculation |
| AC50-56 | Services (UploadHistoryService), APIs (GET /data/uploads) | UploadHistory.tsx | Integration: List with filters; E2E: Download original CSV |
| AC57-63 | Services (DataValidator quality), APIs (GET /quality) | DataQualityReport.tsx | Unit: Quality score calculation; Integration: Anomaly detection |
| AC64-68 | Workflows (Replace vs Append), APIs (POST /data/upload) | UploadModeSelector.tsx | Integration: Replace deletes existing; Append validates duplicates |
| AC69-73 | NFR (Observability), Services (Infrastructure) | Flower, Grafana | Load test: 10 concurrent uploads; Alert trigger test |
| NFR: Performance | Performance section | All services | Load: 100K rows in <2 min; Aggregation: 1M in <5 min |
| NFR: Security | Security section | All endpoints | Security: Demo company blocked; RLS cross-tenant test |

## Risks, Assumptions, Open Questions

### Risks

**RISK-1: gabeda_core Integration Complexity (HIGH)**
- **Description:** gabeda_core is external library; version changes could break processing
- **Mitigation:**
  - Pin gabeda_core version in requirements
  - Comprehensive integration tests with mock data
  - Fallback to native Python processing if gabeda_core unavailable
  - Document gabeda_core API contract
- **Owner:** Backend team

**RISK-2: Large File Processing Timeouts (MEDIUM)**
- **Description:** Files approaching 10MB/1M rows could timeout or OOM
- **Mitigation:**
  - Streaming CSV parsing (don't load entire file in memory)
  - Batch inserts (1,000 rows/batch)
  - Progress checkpointing for resume on failure
  - Celery task timeout set to 10 minutes
- **Owner:** Backend team

**RISK-3: Chilean POS Detection False Positives (MEDIUM)**
- **Description:** Auto-detection could misidentify format, causing parse errors
- **Mitigation:**
  - Always show preview of parsed values for user confirmation
  - Allow manual override with clear UI
  - Log detection accuracy for monitoring
  - Iterate on pattern matching based on real user data
- **Owner:** Backend team + Data team

**RISK-4: Aggregation Performance Degradation (MEDIUM)**
- **Description:** As data grows, aggregation could exceed 5-minute target
- **Mitigation:**
  - Incremental aggregation for Append mode
  - Parallel aggregation tasks per time dimension
  - Consider TimescaleDB for time-series optimization
  - Monitor aggregation duration, alert if degrading
- **Owner:** Backend team + DBA

**RISK-5: File Storage Costs (LOW)**
- **Description:** 15-day CSV retention could accumulate significant storage
- **Mitigation:**
  - Cleanup task runs daily
  - Monitor storage usage
  - Consider compression for stored files
  - Archive to cold storage if needed
- **Owner:** DevOps

**RISK-6: Celery Worker Saturation (MEDIUM)**
- **Description:** Many concurrent uploads could overwhelm workers
- **Mitigation:**
  - Rate limit uploads per company (5/hour)
  - Queue prioritization (small files first)
  - Auto-scale workers based on queue depth
  - Alert on queue depth > 50
- **Owner:** DevOps

### Assumptions

**ASSUMPTION-1:** Users upload CSV files from POS systems weekly/monthly
- Validation: Track upload frequency, adjust if daily uploads common
- If violated: Consider real-time ingestion or scheduled sync

**ASSUMPTION-2:** Most Chilean users use Defontana, Buk, Nubox, or Siigo
- Validation: Log detected POS systems, expand patterns if others common
- If violated: Add detection patterns for additional systems

**ASSUMPTION-3:** 10MB file size limit covers 99% of use cases
- Validation: Monitor rejected uploads due to size
- If violated: Increase limit, implement chunked upload

**ASSUMPTION-4:** Mapping templates significantly reduce repeat upload time
- Validation: Track template usage rate, A/B test onboarding
- If violated: Simplify mapping UI, improve auto-detection

**ASSUMPTION-5:** Aggregation at 6 time dimensions covers all dashboard needs
- Validation: Ensure Epic 5 dashboards only query aggregate tables
- If violated: Add additional dimensions as needed

**ASSUMPTION-6:** gabeda_core handles transaction processing correctly
- Validation: Integration tests with edge cases
- If violated: Implement fallback or fork library

### Open Questions

**QUESTION-1:** Should we support multi-file upload (zip archive)?
- Current spec: Single file per upload
- Consideration: Users with multiple CSVs from different periods
- Options: (a) Keep single file, (b) Support .zip with multiple CSVs, (c) Batch upload UI
- Decision: Defer to post-MVP based on user feedback

**QUESTION-2:** How to handle timezone for transaction timestamps?
- Current spec: Parse dates as-is, assume company timezone
- Consideration: POS exports might use different timezone
- Options: (a) Always use company timezone, (b) Add timezone selector in mapping, (c) Auto-detect from patterns
- Recommendation: Default to company timezone, add selector in mapping UI

**QUESTION-3:** Should we allow re-processing of failed uploads?
- Current spec: User can retry with same mapping
- Consideration: If file modified, should we re-validate?
- Options: (a) Always re-validate, (b) Skip validation if file hash unchanged, (c) Prompt user to choose
- Recommendation: Always re-validate for data integrity

**QUESTION-4:** What's the retention policy for processed transactions?
- Current spec: CSV deleted after 15 days, transactions retained indefinitely
- Consideration: Storage costs, GDPR deletion requests
- Options: (a) Keep indefinitely, (b) Archive after 3 years, (c) Allow user-requested deletion
- Decision: Per PRD FR2.22, retain processed data indefinitely; user can delete via company deletion (Story 3.7)

**QUESTION-5:** How to handle duplicate transaction IDs in Append mode?
- Current spec: Reject entire upload if duplicates found
- Consideration: User might have overlapping date ranges
- Options: (a) Reject upload, (b) Skip duplicates silently, (c) Update existing with new values
- Recommendation: Option (a) with clear error message showing which IDs duplicate

## Test Strategy Summary

### Unit Tests (Backend)

**Format Detection:**
- Test Chilean number parsing: "1.234,56" → 1234.56
- Test US number parsing: "1,234.56" → 1234.56
- Test date parsing: "15/11/2025" (DD/MM/YYYY) → 2025-11-15
- Test edge cases: "0,50", "1.000", empty strings, null values
- Coverage: 100% of FormatDetector functions

**Chilean POS Detection:**
- Test Defontana patterns: ["Fecha Venta", "Total Neto"] → Defontana, HIGH confidence
- Test Buk patterns: ["fecha_transaccion", "monto_total"] → Buk, HIGH confidence
- Test generic Chilean: Chilean number format but no keyword matches → generic, MEDIUM confidence
- Test US format: No Chilean patterns → None, LOW confidence
- Coverage: All CHILEAN_POS_PATTERNS entries

**Column Mapping:**
- Test auto-suggestion: "Fecha" → in_dt, "Total" → in_price_total
- Test case insensitivity: "FECHA", "fecha", "Fecha" all match
- Test multiple matches: Return highest confidence
- Test no match: Return unmapped
- Coverage: Mapping suggestion algorithm

**Validation:**
- Test required columns: Missing in_dt → error
- Test data types: "invalid" as date → error with row number
- Test duplicate IDs: Same transaction_id twice → error
- Test outliers: Price 10000x average → warning
- Test completeness: Missing optional fields → lower completeness score
- Coverage: All ValidationEngine rules

**Aggregation:**
- Test hourly rollup: Sum transactions by hour
- Test growth calculation: (current - previous) / previous * 100
- Test edge cases: First period (no growth), zero previous (null growth)
- Coverage: All 6 aggregation dimensions

### Integration Tests (Backend)

**Upload Flow:**
- POST /data/preview: Valid CSV → preview with mapping suggestions
- POST /data/preview: Invalid file type → 400 error
- POST /data/upload: Valid request → upload_id, task queued
- POST /data/upload: Demo company → 400 "This is a demo account"
- GET /data/status: Pending → Processing → Completed status flow

**Celery Processing:**
- Queue task → Worker picks up within 5 seconds
- 1000-row CSV → All rows inserted, aggregates calculated
- Failed validation → Task marked failed, errors stored
- Task retry on transient error (3 attempts)

**Multi-Tenant Isolation:**
- Upload to Company A, query from Company B → 0 results
- RLS context correctly set in Celery task
- File paths isolated by company_id

**Mapping Templates:**
- Create template → Load on next upload for same location
- Update default → Previous default unset
- Delete template → Confirm dialog for default

### Frontend Tests (Vitest + React Testing Library)

**CSVUploadZone:**
- Render drop zone with instructions
- File selection triggers preview parse
- Invalid file type shows error toast
- Large file (>10MB) shows error

**ColumnMapper:**
- Render all CSV columns with suggestions
- Drag column to system column → mapping updated
- Required columns highlighted
- Save button disabled until required mapped

**FormatDetector:**
- Display detected format with confidence badge
- Chilean format shows "1.234,56" example
- Override dropdown changes selected format
- POS badge shown when eligible

**ProcessingStatus:**
- Display progress bar during processing
- Update on polling interval
- Show success animation on complete
- Show error details on failure

### E2E Tests (Playwright)

**Critical Path 1: First Upload with Defontana CSV**
1. Login as user with real company
2. Navigate to /upload
3. Upload sample Defontana CSV file
4. Verify "Chilean POS Tested ✅" badge appears
5. Verify auto-detected mappings shown with HIGH confidence
6. Confirm mapping and select "Replace" mode
7. Click "Upload & Process"
8. Wait for processing to complete (<30 seconds for 100 rows)
9. Verify success message and quality score
10. Navigate to dashboard, verify data appears

**Critical Path 2: Mapping Template Reuse**
1. Upload CSV with custom mapping
2. Save as template "Monthly POS Export"
3. Start new upload
4. Verify template auto-loaded
5. Verify mappings pre-filled correctly
6. Complete upload successfully

**Critical Path 3: Append Mode with Duplicate Detection**
1. Upload CSV with 100 transactions (Replace mode)
2. Upload same CSV again (Append mode)
3. Verify error: "Duplicate transaction IDs detected"
4. Upload new CSV with different transaction IDs (Append mode)
5. Verify success, total transactions = 200

**Critical Path 4: Upload Error Handling**
1. Upload CSV with invalid date format in row 15
2. Verify validation error shown with row number
3. Download rejected rows CSV
4. Verify error_reason column populated
5. Fix CSV and retry with same mapping
6. Verify successful upload

**Security Test: Demo Company Block**
1. Login as user with only demo company
2. Navigate to /upload
3. Attempt to upload CSV
4. Verify 400 error: "This is a demo account"
5. Verify upload form disabled

### Performance Tests

**Load Test: Upload Processing**
- 100 concurrent users uploading 1000-row CSVs
- Target: All complete within 2 minutes
- Measure: Celery queue depth, worker CPU, database connections

**Load Test: Aggregation**
- Company with 1M transactions
- Trigger full aggregation (6 dimensions)
- Target: Complete within 5 minutes
- Measure: Database CPU, memory, query time

**Stress Test: File Upload**
- 10MB file upload
- Measure: Upload time, memory usage
- Target: <5 seconds upload, <100MB memory spike

**Endurance Test: Concurrent Uploads**
- 10 uploads/minute sustained for 1 hour
- Measure: Queue depth stability, error rate
- Target: <1% error rate, queue depth < 20

### Accessibility Tests
- Upload zone keyboard navigable (Tab to focus, Enter to open file picker)
- Screen reader announces file selection, processing status
- Error messages have ARIA live regions
- Color not sole indicator (badges have text + color)

### Localization Tests
- All Spanish labels display correctly: "Subir archivo", "Procesar"
- Chilean POS badge in Spanish: "POS Chileno Verificado ✅"
- Error messages in Spanish: "Formato de fecha inválido en fila 15"
- Number format preview uses Chilean locale: "1.234.567,89"

---

**Test Coverage Goals:**
- Backend: 80% code coverage (pytest-cov)
- Frontend: 70% code coverage (vitest coverage)
- E2E: All critical paths (4 scenarios minimum)
- Security: Demo block verified, RLS verified
- Performance: All targets met (processing <2min for 100K, aggregation <5min for 1M)
