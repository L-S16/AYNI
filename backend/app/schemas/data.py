"""
Data upload and preview schemas.

Story 4.1 - Task 5.4: CSV upload preview endpoint (AC#5)
Story 4.2 - Task 7.5: Column mapping suggestion schemas (AC#7)
"""

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class ConfidenceLevel(str, Enum):
    """Confidence score for auto-detected mappings"""

    HIGH = "high"  # >90% confidence
    MEDIUM = "medium"  # 70-90%
    LOW = "low"  # <70%


class SystemColumn(str, Enum):
    """System column names for mapping"""

    # Required columns
    IN_DT = "in_dt"
    IN_TRANS_ID = "in_trans_id"
    IN_PRODUCT_ID = "in_product_id"
    IN_QUANTITY = "in_quantity"
    IN_PRICE_TOTAL = "in_price_total"
    # Optional columns
    IN_TRANS_TYPE = "in_trans_type"
    IN_CUSTOMER_ID = "in_customer_id"
    IN_DESCRIPTION = "in_description"
    IN_CATEGORY = "in_category"
    IN_UNIT_TYPE = "in_unit_type"
    IN_STOCK = "in_stock"
    # Inferable columns
    IN_COST_UNIT = "in_cost_unit"
    IN_COST_TOTAL = "in_cost_total"
    IN_PRICE_UNIT = "in_price_unit"
    IN_DISCOUNT_TOTAL = "in_discount_total"
    IN_COMMISSION_TOTAL = "in_commission_total"
    IN_MARGIN = "in_margin"


class ColumnMappingSuggestion(BaseModel):
    """
    Auto-detected column mapping suggestion with confidence score.
    Story 4.2 - AC#2, AC#7
    """

    csv_column: str = Field(..., description="Original CSV column name")
    system_column: SystemColumn = Field(
        ..., description="Suggested system column mapping"
    )
    confidence: ConfidenceLevel = Field(
        ..., description="Confidence level for suggestion"
    )
    sample_values: list[str] = Field(
        ...,
        max_length=3,
        description="First 3 sample values from this column",
    )
    reason: str = Field(..., description="Why this mapping was suggested")


class FormatDetectionResult(BaseModel):
    """
    Detected number/date formats and Chilean POS system.
    Story 4.2 - AC#7
    """

    number_format: str = Field(
        ...,
        description="Detected number format: 'chilean' (1.234,56) or 'us' (1,234.56)",
    )
    number_confidence: ConfidenceLevel = Field(
        ..., description="Confidence in number format detection"
    )
    date_format: str = Field(
        ...,
        description="Detected date format: 'DD/MM/YYYY', 'YYYY-MM-DD', or 'MM/DD/YYYY'",
    )
    date_confidence: ConfidenceLevel = Field(
        ..., description="Confidence in date format detection"
    )
    detected_pos_system: str | None = Field(
        None,
        description="Detected Chilean POS system: Defontana, Buk, Nubox, Siigo, or generic",
    )
    pos_badge_eligible: bool = Field(
        ..., description="Whether to show 'Chilean POS Verified' badge"
    )


class UploadPreviewResponse(BaseModel):
    """
    Response schema for POST /api/v1/data/preview endpoint.
    Story 4.1 - AC#5: Basic preview
    Story 4.2 - AC#7: Column mapping suggestions and format detection
    """

    columns: list[str] = Field(
        ..., description="Array of detected column names from CSV headers"
    )
    preview_rows: list[dict[str, str]] = Field(
        ..., description="First 10 data rows as key-value dicts"
    )
    row_count: int = Field(
        ..., description="Total estimated row count (excluding header)"
    )
    file_size_mb: float = Field(..., description="File size in megabytes")
    # Story 4.2 additions (AC#2, AC#7)
    mapping_suggestions: list[ColumnMappingSuggestion] = Field(
        default_factory=list,
        description="Auto-detected column mapping suggestions with confidence scores",
    )
    format_detection: FormatDetectionResult | None = Field(
        None, description="Detected number/date formats and POS system"
    )
    # Smart-sampled rows for format detection (includes unambiguous dates)
    sampled_date_rows: list[dict[str, str]] = Field(
        default_factory=list,
        description="Rows with unambiguous dates (day>12) for format detection. "
        "Falls back to first 10 rows if no unambiguous dates found.",
    )


class UploadPreviewResponseWrapped(BaseModel):
    """Wrapped API response format for preview endpoint"""

    status: str = "success"
    data: UploadPreviewResponse
    message: str | None = None


class ColumnValidationRequest(BaseModel):
    """
    Request to validate a specific CSV column against a system column type.
    Story 4.2 - Dynamic Validation Enhancement
    """

    system_column: SystemColumn = Field(
        ..., description="The system column type to validate against"
    )
    sample_values: list[str] = Field(
        ...,
        min_length=1,
        max_length=10,
        description="Sample values from the CSV column to validate",
    )


class ColumnValidationResult(BaseModel):
    """
    Result of validating CSV data against a system column type.
    Story 4.2 - Dynamic Validation Enhancement
    """

    confidence: ConfidenceLevel | None = Field(
        ...,
        description="Confidence that CSV data matches expected format (None = validation error)",
    )
    reason: str = Field(..., description="Explanation of validation result")
    expected_format: str = Field(
        ..., description="Expected format for this system column"
    )
    expected_example: str = Field(..., description="Example of expected format")
    is_valid: bool = Field(
        ..., description="Whether the validation passed (confidence not None)"
    )


class ColumnValidationResponseWrapped(BaseModel):
    """Wrapped API response for validation endpoint"""

    status: str = "success"
    data: ColumnValidationResult
    message: str | None = None


# ============================================================================
# Mapping Template Schemas (Story 4.2 - AC#16)
# ============================================================================


class MappingTemplateCreate(BaseModel):
    """Request schema for creating a mapping template"""

    name: str = Field(..., min_length=1, max_length=255, description="Template name")
    mapping_config: dict[str, str] = Field(
        ..., description="Column mappings: {csv_column -> system_column}"
    )
    format_config: dict[str, str] = Field(
        ...,
        description="Format settings: number_format, date_format, detected_pos_system",
    )
    detected_pos_system: str | None = Field(
        default=None,
        description="Detected POS system: defontana, buk, nubox, siigo, generic",
    )
    location_id: int | None = Field(
        default=None, description="Optional location ID to scope template"
    )
    is_default: bool = Field(
        default=False, description="Set as default template for location"
    )


class MappingTemplateUpdate(BaseModel):
    """Request schema for updating a mapping template"""

    name: str | None = Field(
        default=None, min_length=1, max_length=255, description="Template name"
    )
    mapping_config: dict[str, str] | None = Field(
        default=None, description="Column mappings: {csv_column -> system_column}"
    )
    format_config: dict[str, str] | None = Field(
        default=None,
        description="Format settings: number_format, date_format, detected_pos_system",
    )
    detected_pos_system: str | None = Field(
        default=None,
        description="Detected POS system: defontana, buk, nubox, siigo, generic",
    )
    is_default: bool | None = Field(
        default=None, description="Set as default template for location"
    )


class MappingTemplateResponse(BaseModel):
    """Response schema for mapping template"""

    id: int
    company_id: int
    location_id: int | None
    name: str
    mapping_config: dict[str, str]
    format_config: dict[str, str]
    detected_pos_system: str | None
    is_default: bool
    last_used_at: str | None
    created_at: str
    updated_at: str


class MappingTemplateResponseWrapped(BaseModel):
    """Wrapped API response for mapping template endpoint"""

    status: str = "success"
    data: MappingTemplateResponse
    message: str | None = None


class MappingTemplateListResponseWrapped(BaseModel):
    """Wrapped API response for mapping templates list endpoint"""

    status: str = "success"
    data: list[MappingTemplateResponse]
    message: str | None = None


class FormatDetectionRequest(BaseModel):
    """
    Request schema for POST /api/v1/data/detect-format endpoint.
    Story 4.3 - Task 6.2 (AC#7)
    """

    sample_data: list[dict[str, str]] = Field(
        ...,
        min_length=1,
        max_length=100,
        description="First 100 rows of CSV data for format detection",
    )
    column_name: str = Field(
        ..., min_length=1, description="Column name to detect format for"
    )


class SampleParseResult(BaseModel):
    """
    Result of parsing a sample value.
    Story 4.3 - Task 6.3 (AC#7)
    """

    original: str = Field(..., description="Original string value")
    parsed: float | str | None = Field(
        ..., description="Parsed value (number or ISO date string)"
    )
    success: bool = Field(..., description="Whether parsing succeeded")


class FormatWarning(BaseModel):
    """
    Warning about format inconsistencies.
    Story 4.3 - Task 6.3 (AC#5, AC#7)
    """

    type: str = Field(..., description="Warning type (e.g., 'mixed_format')")
    column: str = Field(..., description="Column name")
    rows: list[int] = Field(..., description="Affected row numbers")
    message: str = Field(..., description="Warning message")


class FormatDetectionResponse(BaseModel):
    """
    Response schema for POST /api/v1/data/detect-format endpoint.
    Story 4.3 - Task 6.3 (AC#7)
    """

    number_format: str = Field(
        ..., description="Detected number format: 'chilean', 'us', or 'ambiguous'"
    )
    number_confidence: ConfidenceLevel = Field(
        ..., description="Confidence in number format detection"
    )
    date_format: str = Field(
        ...,
        description="Detected date format: 'DD/MM/YYYY', 'YYYY-MM-DD', 'MM/DD/YYYY', or 'ambiguous'",
    )
    date_confidence: ConfidenceLevel = Field(
        ..., description="Confidence in date format detection"
    )
    sample_parses: list[SampleParseResult] = Field(
        default_factory=list,
        description="Example values with parsed results for preview",
    )
    warnings: list[FormatWarning] = Field(
        default_factory=list, description="List of detected issues (mixed formats, etc)"
    )


class FormatDetectionResponseWrapped(BaseModel):
    """Wrapped API response for format detection endpoint"""

    status: str = "success"
    data: FormatDetectionResponse
    message: str | None = None


class ReparseRequest(BaseModel):
    """
    Request schema for POST /api/v1/data/reparse-samples endpoint.
    Story 4.3 - Dynamic format preview when user changes format selection.
    """

    sample_values: list[str] = Field(
        ...,
        min_length=1,
        max_length=20,
        description="Original sample values to reparse",
    )
    number_format: str = Field(
        ..., description="Number format to use: 'chilean' or 'us'"
    )
    date_format: str = Field(
        ...,
        description="Date format to use: 'DD/MM/YYYY', 'YYYY-MM-DD', or 'MM/DD/YYYY'",
    )
    data_type: str = Field(
        ...,
        description="Data type hint: 'number', 'integer', 'date', or 'text'",
    )


class ReparseResponse(BaseModel):
    """
    Response schema for POST /api/v1/data/reparse-samples endpoint.
    Story 4.3 - Dynamic format preview.
    """

    sample_parses: list[SampleParseResult] = Field(
        ..., description="Parsed results for each sample value"
    )


class ReparseResponseWrapped(BaseModel):
    """Wrapped API response for reparse endpoint"""

    status: str = "success"
    data: ReparseResponse
    message: str | None = None


# ============================================================================
# Validation Schemas (Story 4.4 - AC#2, AC#9)
# ============================================================================


class UploadMode(str, Enum):
    """Upload mode for CSV validation.

    NOTE: Values are UPPERCASE to match PostgreSQL native enum and model enums.
    """

    REPLACE = "REPLACE"
    APPEND = "APPEND"


class ValidationError(BaseModel):
    """
    Validation error for a specific row/column.
    Story 4.4 - Task 8.1 (AC#2, AC#9)
    """

    row_number: int = Field(
        ..., description="Row number where error occurred (1-indexed)"
    )
    column: str = Field(..., description="Column name with error")
    value: str = Field(..., description="Value that failed validation")
    error_type: str = Field(
        ...,
        description="Error type: invalid_date, invalid_number, missing_required, duplicate, range_error, format_error",
    )
    message: str = Field(
        ..., description="Spanish error message describing the problem"
    )
    suggested_fix: str | None = Field(
        None, description="Actionable suggestion to fix the error"
    )


class ValidationResult(BaseModel):
    """
    Result of CSV validation with errors and warnings.
    Story 4.4 - Task 8.2 (AC#9)
    """

    is_valid: bool = Field(..., description="Whether validation passed (zero errors)")
    total_rows: int = Field(..., description="Total rows in CSV (excluding header)")
    valid_rows: int = Field(..., description="Number of valid rows")
    error_count: int = Field(..., description="Number of validation errors (blocking)")
    warning_count: int = Field(
        ..., description="Number of warnings (non-blocking, optional fields)"
    )
    errors: list[ValidationError] = Field(
        default_factory=list, description="List of validation errors"
    )
    warnings: list[ValidationError] = Field(
        default_factory=list, description="List of validation warnings"
    )


class ValidationResultWrapped(BaseModel):
    """Wrapped API response for validation endpoint"""

    status: str = "success"
    data: ValidationResult
    message: str | None = None


# ============================================================================
# Upload & Processing Schemas (Story 4.5 - CSV Background Processing)
# ============================================================================


class UploadStatus(str, Enum):
    """Upload processing status.

    NOTE: Values are UPPERCASE to match PostgreSQL native enum and model enums.

    Status Flow:
        PENDING → VALIDATING → PROCESSING → COMPLETED
        → ENRICHING → ENRICHED → AGGREGATING → COMPLETED
        Any stage can transition to FAILED or ENRICHMENT_FAILED
    """

    PENDING = "PENDING"
    VALIDATING = "VALIDATING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    # Story 4.5-5: Enrichment pipeline statuses
    ENRICHING = "ENRICHING"
    ENRICHED = "ENRICHED"
    ENRICHMENT_FAILED = "ENRICHMENT_FAILED"
    # Story 4.6: Aggregation statuses
    AGGREGATING = "AGGREGATING"
    FAILED = "FAILED"


class QualityScore(str, Enum):
    """Data quality score after processing.

    NOTE: Values are UPPERCASE to match PostgreSQL native enum and model enums.
    """

    EXCELLENT = "EXCELLENT"  # >95%
    GOOD = "GOOD"  # 85-95%
    FAIR = "FAIR"  # 70-85%
    POOR = "POOR"  # <70%


class UploadRequest(BaseModel):
    """
    Request schema for POST /api/v1/data/upload endpoint.
    Story 4.5 - Task 4 (AC#1)
    """

    location_id: int = Field(..., description="Location ID for this upload")
    mode: UploadMode = Field(..., description="Upload mode: replace or append")
    mapping_config: dict[str, str] = Field(
        ..., description="Column mappings: {csv_column -> system_column}"
    )
    format_config: dict[str, str] = Field(
        ...,
        description="Format settings: number_format, date_format",
    )
    save_template: bool = Field(
        default=False, description="Save mapping as template for future uploads"
    )
    template_name: str | None = Field(
        default=None, description="Template name if save_template=true"
    )


class UploadResponse(BaseModel):
    """
    Response schema for POST /api/v1/data/upload endpoint.
    Story 4.5 - Task 4 (AC#1)
    """

    upload_id: int = Field(..., description="Upload record ID for status polling")
    task_id: str = Field(..., description="Celery task ID for background processing")
    status: UploadStatus = Field(..., description="Initial status (pending)")
    message: str = Field(..., description="Success message with upload details")


class UploadResponseWrapped(BaseModel):
    """Wrapped API response for upload endpoint"""

    status: str = "success"
    data: UploadResponse
    message: str | None = None


class ProcessingStatusResponse(BaseModel):
    """
    Response schema for GET /api/v1/data/status/{upload_id} endpoint.
    Story 4.5 - Task 5 (AC#3)
    """

    upload_id: int = Field(..., description="Upload record ID")
    status: UploadStatus = Field(..., description="Current processing status")
    progress_pct: float | None = Field(None, description="Progress percentage (0-100)")
    rows_processed: int | None = Field(
        None, description="Number of rows processed so far"
    )
    rows_total: int | None = Field(None, description="Total rows to process")
    estimated_remaining_seconds: int | None = Field(
        None, description="Estimated seconds until completion"
    )
    errors: list[str] = Field(
        default_factory=list, description="List of error messages if failed"
    )
    quality_score: QualityScore | None = Field(
        None, description="Data quality score (only available when completed)"
    )
    completeness_score: float | None = Field(
        None, description="Percentage of optional fields populated"
    )
    processing_time_ms: int | None = Field(
        None, description="Total processing time in milliseconds (when completed)"
    )
    # Story 4-10: Chilean POS Detection Badge (AC#6)
    detected_pos_system: str | None = Field(
        None,
        description="Detected POS system: defontana, buk, nubox, siigo, generic_chilean, or null",
    )


class ProcessingStatusResponseWrapped(BaseModel):
    """Wrapped API response for status polling endpoint"""

    status: str = "success"
    data: ProcessingStatusResponse
    message: str | None = None


class UploadListItem(BaseModel):
    """
    Single upload item for listing uploads.
    Story 4.5 - Upload History Page
    Story 4.7 - CSV File Retention (can_download, file_deleted_at)
    Story 4.8 - Added uploaded_by field (AC#1)
    """

    id: int = Field(..., description="Upload record ID")
    filename: str = Field(..., description="Original filename")
    status: UploadStatus = Field(..., description="Current processing status")
    mode: UploadMode = Field(..., description="Upload mode (upsert, skip, replace)")
    rows_total: int | None = Field(None, description="Total rows in file")
    rows_processed: int | None = Field(None, description="Rows processed successfully")
    rows_rejected: int | None = Field(None, description="Rows rejected due to errors")
    quality_score: QualityScore | None = Field(
        None, description="Data quality score (when completed)"
    )
    processing_time_ms: int | None = Field(
        None, description="Processing time in milliseconds"
    )
    created_at: datetime = Field(..., description="Upload timestamp")
    location_id: int = Field(..., description="Location ID for this upload")
    location_name: str | None = Field(None, description="Location name for display")
    data_date_min: datetime | None = Field(
        None, description="Earliest transaction date in uploaded data"
    )
    data_date_max: datetime | None = Field(
        None, description="Latest transaction date in uploaded data"
    )
    # Story 4.7: CSV File Retention fields (AC#4, AC#5)
    can_download: bool = Field(
        default=True,
        description="Whether CSV file is still available for download (False after 15-day retention)",
    )
    file_deleted_at: datetime | None = Field(
        None,
        description="When the CSV file was deleted (null = file still exists)",
    )
    # Story 4.8: User info (AC#1)
    uploaded_by: str | None = Field(
        None,
        description="Name of the user who uploaded the file",
    )
    uploaded_by_id: str | None = Field(
        None,
        description="UUID of the user who uploaded the file",
    )
    # Story 4-10: Chilean POS Detection Badge (AC#3)
    detected_pos_system: str | None = Field(
        None,
        description="Detected POS system: defontana, buk, nubox, siigo, generic_chilean, or null",
    )


class UploadListResponse(BaseModel):
    """Response schema for GET /api/v1/data/uploads endpoint."""

    uploads: list[UploadListItem] = Field(..., description="List of uploads")
    total: int = Field(..., description="Total number of uploads")
    page: int = Field(..., description="Current page number (1-indexed)")
    page_size: int = Field(..., description="Number of items per page")


class UploadListResponseWrapped(BaseModel):
    """Wrapped API response for upload list endpoint"""

    status: str = "success"
    data: UploadListResponse
    message: str | None = None


# ============================================================================
# Upload Detail Schemas (Story 4.8 - Upload History & Data Lineage)
# ============================================================================


class ValidationSummary(BaseModel):
    """
    Summary of validation results for an upload.
    Story 4.8 - AC#3: Validation results summary
    """

    valid_rows: int = Field(0, description="Number of valid rows processed")
    rejected_rows: int = Field(0, description="Number of rows rejected due to errors")
    warning_rows: int = Field(0, description="Number of rows with warnings")


class DataLineage(BaseModel):
    """
    Data lineage information showing the pipeline flow.
    Story 4.8 - AC#6: Data lineage visualization
    """

    transactions_count: int = Field(0, description="Number of transactions created")
    aggregation_status: str = Field(
        "pending", description="Aggregation status (pending/completed/failed)"
    )
    affected_periods: list[str] = Field(
        default_factory=list, description="List of affected periods (YYYY-MM)"
    )


class UploadDetailResponse(BaseModel):
    """
    Detailed upload information for the detail view.
    Story 4.8 - AC#3, AC#4, AC#6
    """

    id: int = Field(..., description="Upload record ID")
    filename: str = Field(..., description="Original filename")
    file_size_bytes: int | None = Field(None, description="Original file size in bytes")
    status: UploadStatus = Field(..., description="Current processing status")
    mode: UploadMode = Field(..., description="Upload mode (REPLACE/APPEND)")
    rows_total: int | None = Field(None, description="Total rows in file")
    rows_processed: int | None = Field(None, description="Rows processed successfully")
    rows_rejected: int | None = Field(None, description="Rows rejected due to errors")
    quality_score: QualityScore | None = Field(
        None, description="Data quality score (when completed)"
    )
    processing_time_ms: int | None = Field(
        None, description="Processing time in milliseconds"
    )
    created_at: datetime = Field(..., description="Upload timestamp")
    completed_at: datetime | None = Field(
        None, description="Processing completion time"
    )

    # Location info
    location_id: int = Field(..., description="Location ID for this upload")
    location_name: str | None = Field(None, description="Location name for display")

    # User info
    uploaded_by: str | None = Field(None, description="Name of the user who uploaded")
    uploaded_by_id: str | None = Field(None, description="UUID of user who uploaded")

    # Data date range (AC#3)
    data_date_min: datetime | None = Field(
        None, description="Earliest transaction date in uploaded data"
    )
    data_date_max: datetime | None = Field(
        None, description="Latest transaction date in uploaded data"
    )

    # Mapping template info (AC#3)
    mapping_template_id: int | None = Field(
        None, description="ID of mapping template used"
    )
    mapping_template_name: str | None = Field(
        None, description="Name of mapping template used"
    )
    mapping_config: dict | None = Field(
        None, description="Column mapping configuration used"
    )
    format_config: dict | None = Field(
        None, description="Format configuration used (date/number formats)"
    )

    # Validation summary (AC#3)
    validation_summary: ValidationSummary = Field(
        default_factory=ValidationSummary, description="Validation results summary"
    )

    # Error details for failed uploads (AC#4)
    error_type: str | None = Field(None, description="Error type for failed uploads")
    error_message: str | None = Field(
        None, description="Error message in Spanish for failed uploads"
    )
    error_log: list[dict] | None = Field(None, description="Detailed error log entries")

    # File retention (AC#5)
    can_download: bool = Field(
        default=True, description="Whether CSV file is available for download"
    )
    file_deleted_at: datetime | None = Field(
        None, description="When the CSV file was deleted"
    )

    # Data lineage (AC#6)
    data_lineage: DataLineage = Field(
        default_factory=DataLineage, description="Data lineage information"
    )

    # Story 4-10: Chilean POS Detection Badge (AC#3)
    detected_pos_system: str | None = Field(
        None,
        description="Detected POS system: defontana, buk, nubox, siigo, generic_chilean, or null",
    )


class UploadDetailResponseWrapped(BaseModel):
    """Wrapped API response for upload detail endpoint"""

    status: str = "success"
    data: UploadDetailResponse
    message: str | None = None


# ============================================================================
# Data Deletion Schemas (Story 4.5.1 - Data Deletion by Time Period)
# ============================================================================


class DeletionType(str, Enum):
    """Deletion granularity type.

    Story 4.5.1 - AC#1: Select deletion by month or day
    """

    MONTH = "month"  # Delete entire month (e.g., 2024-01)
    DAY = "day"  # Delete specific day (e.g., 2024-01-15)


class AvailablePeriod(BaseModel):
    """
    Available period for deletion with transaction count.
    Story 4.5.1 - AC#2: Show available months/days with counts
    """

    period: str = Field(
        ...,
        description="Period identifier: YYYY-MM for months, YYYY-MM-DD for days",
    )
    label: str = Field(
        ...,
        description="Spanish display label: 'Enero 2024' or '15 de Enero, 2024'",
    )
    transaction_count: int = Field(..., description="Number of transactions in period")
    revenue_total: float = Field(
        ..., description="Total revenue in period (for confirmation display)"
    )


class AvailablePeriodsResponse(BaseModel):
    """
    Response schema for GET /api/v1/data/locations/{id}/available-periods.
    Story 4.5.1 - AC#2: List available periods for deletion
    """

    location_id: int = Field(..., description="Location ID")
    location_name: str = Field(..., description="Location name for display")
    months: list[AvailablePeriod] = Field(
        default_factory=list,
        description="Available months with transaction counts (most recent first)",
    )
    days: list[AvailablePeriod] = Field(
        default_factory=list,
        description="Available days within selected month (most recent first)",
    )
    selected_month: str | None = Field(
        None,
        description="Currently selected month (for day filtering)",
    )


class AvailablePeriodsResponseWrapped(BaseModel):
    """Wrapped API response for available periods endpoint"""

    status: str = "success"
    data: AvailablePeriodsResponse
    message: str | None = None


class DeletionPreviewRequest(BaseModel):
    """
    Request schema for POST /api/v1/data/locations/{id}/deletion-preview.
    Story 4.5.1 - AC#3: Preview before delete
    """

    deletion_type: DeletionType = Field(..., description="Delete by month or day")
    period: str = Field(
        ...,
        description="Period to delete: YYYY-MM for month, YYYY-MM-DD for day",
    )


class DeletionPreviewResponse(BaseModel):
    """
    Response schema for POST /api/v1/data/locations/{id}/deletion-preview.
    Story 4.5.1 - AC#3, AC#4: Preview data before deletion
    """

    location_id: int = Field(..., description="Location ID")
    location_name: str = Field(..., description="Location name for display")
    deletion_type: DeletionType = Field(..., description="Deletion type requested")
    period: str = Field(..., description="Period to be deleted")
    period_label: str = Field(..., description="Spanish display label for period")
    transaction_count: int = Field(
        ..., description="Number of transactions to be deleted"
    )
    revenue_total: float = Field(..., description="Total revenue that will be deleted")
    date_range: str = Field(
        ...,
        description="Human-readable date range: '1-31 Enero 2024' or '15 Enero 2024'",
    )
    warning_message: str = Field(
        ...,
        description="Spanish warning about permanent deletion",
    )


class DeletionPreviewResponseWrapped(BaseModel):
    """Wrapped API response for deletion preview endpoint"""

    status: str = "success"
    data: DeletionPreviewResponse
    message: str | None = None


class DeletionConfirmRequest(BaseModel):
    """
    Request schema for DELETE /api/v1/data/locations/{id}/transactions.
    Story 4.5.1 - AC#5, AC#6: Two-step confirmation delete
    """

    deletion_type: DeletionType = Field(..., description="Delete by month or day")
    period: str = Field(
        ...,
        description="Period to delete: YYYY-MM for month, YYYY-MM-DD for day",
    )
    confirmation_text: str = Field(
        ...,
        description="User must type 'ELIMINAR' to confirm deletion (AC#5)",
    )


class DeletionResultResponse(BaseModel):
    """
    Response schema for DELETE /api/v1/data/locations/{id}/transactions.
    Story 4.5.1 - AC#6, AC#7: Deletion result with audit
    """

    success: bool = Field(..., description="Whether deletion was successful")
    location_id: int = Field(..., description="Location ID")
    deletion_type: DeletionType = Field(..., description="Deletion type executed")
    period: str = Field(..., description="Period that was deleted")
    rows_deleted: int = Field(..., description="Number of transactions deleted")
    audit_log_id: int = Field(..., description="Audit log record ID for compliance")
    message: str = Field(
        ...,
        description="Spanish success message with deletion summary",
    )


class DeletionResultResponseWrapped(BaseModel):
    """Wrapped API response for deletion endpoint"""

    status: str = "success"
    data: DeletionResultResponse
    message: str | None = None


class AuditLogEntry(BaseModel):
    """
    Audit log entry for deletion history display.
    Story 4.5.1 - AC#7: Audit trail visibility
    """

    id: int = Field(..., description="Audit log ID")
    action: str = Field(..., description="Action type (data_deletion)")
    user_email: str | None = Field(
        None, description="Email of user who performed action"
    )
    location_name: str | None = Field(None, description="Location name")
    deletion_type: str = Field(..., description="Type of deletion (month/day)")
    period: str = Field(..., description="Period that was deleted")
    rows_deleted: int = Field(..., description="Number of rows deleted")
    created_at: datetime = Field(..., description="When deletion occurred")


class DeletionHistoryResponse(BaseModel):
    """
    Response schema for GET /api/v1/data/locations/{id}/deletion-history.
    Story 4.5.1 - AC#7: View deletion history
    """

    location_id: int = Field(..., description="Location ID")
    entries: list[AuditLogEntry] = Field(
        default_factory=list,
        description="Deletion history entries (most recent first)",
    )
    total: int = Field(..., description="Total number of entries")


class DeletionHistoryResponseWrapped(BaseModel):
    """Wrapped API response for deletion history endpoint"""

    status: str = "success"
    data: DeletionHistoryResponse
    message: str | None = None


# =============================================================================
# Upload Deletion Schemas (Revert an upload by deleting its transactions)
# =============================================================================


class UploadDeletionPreviewResponse(BaseModel):
    """
    Response schema for GET /api/v1/data/uploads/{upload_id}/deletion-preview.
    Preview impact before deleting transactions loaded by a specific upload.
    """

    upload_id: int = Field(..., description="Upload ID")
    filename: str = Field(..., description="Original filename")
    location_name: str | None = Field(None, description="Location name")
    status: str = Field(..., description="Upload status")
    transaction_count: int = Field(
        ..., description="Number of transactions that will be deleted"
    )
    revenue_total: float = Field(..., description="Total revenue that will be deleted")
    data_date_range: str | None = Field(
        None, description="Date range of data: 'Jan 1 - Jan 31, 2024'"
    )
    uploaded_at: datetime = Field(..., description="When the upload was created")
    warning_message: str = Field(
        ..., description="Spanish warning about permanent deletion"
    )


class UploadDeletionPreviewResponseWrapped(BaseModel):
    """Wrapped API response for upload deletion preview"""

    status: str = "success"
    data: UploadDeletionPreviewResponse
    message: str | None = None


class UploadDeletionConfirmRequest(BaseModel):
    """
    Request schema for DELETE /api/v1/data/uploads/{upload_id}.
    Requires confirmation text to prevent accidental deletion.
    """

    confirmation_text: str = Field(
        ...,
        description="User must type 'ELIMINAR' to confirm deletion",
    )


class UploadDeletionResultResponse(BaseModel):
    """
    Response schema for DELETE /api/v1/data/uploads/{upload_id}.
    Result after deleting transactions from an upload.
    """

    success: bool = Field(..., description="Whether deletion was successful")
    upload_id: int = Field(..., description="Upload ID")
    filename: str = Field(..., description="Original filename")
    rows_deleted: int = Field(..., description="Number of transactions deleted")
    upload_removed: bool = Field(
        ..., description="Whether the upload record was also removed"
    )
    message: str = Field(
        ..., description="Spanish success message with deletion summary"
    )


class UploadDeletionResultResponseWrapped(BaseModel):
    """Wrapped API response for upload deletion"""

    status: str = "success"
    data: UploadDeletionResultResponse
    message: str | None = None
