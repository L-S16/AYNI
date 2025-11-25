"""
Data upload and preview schemas.

Story 4.1 - Task 5.4: CSV upload preview endpoint (AC#5)
Story 4.2 - Task 7.5: Column mapping suggestion schemas (AC#7)
"""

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
