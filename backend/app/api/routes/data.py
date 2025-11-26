"""
Data upload and CSV processing endpoints.

Story 4.1 - Task 5: CSV preview (AC#5, AC#6)
Story 4.2 - Task 7: Column mapping analysis (AC#2, AC#7)
Story 4.4 - Task 2: CSV validation (AC#9)
Story 4.5 - Task 12: Redis progress tracking (AC#3)
"""

import csv
import io
import json
import logging
import re
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any

import redis
from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile, status
from sqlmodel import select

from app.api.deps import CurrentUser, SessionDep, set_tenant_context
from app.core.config import settings
from app.core.rate_limit import company_rate_limit, conditional_limit
from app.models import MappingTemplate, Upload
from app.schemas.data import (
    ColumnValidationRequest,
    ColumnValidationResponseWrapped,
    ColumnValidationResult,
    FormatDetectionRequest,
    FormatDetectionResponse,
    FormatDetectionResponseWrapped,
    FormatDetectionResult,
    MappingTemplateCreate,
    MappingTemplateResponse,
    MappingTemplateResponseWrapped,
    ReparseRequest,
    ReparseResponse,
    ReparseResponseWrapped,
    UploadMode,
    UploadPreviewResponse,
    UploadPreviewResponseWrapped,
    UploadRequest,
    UploadResponseWrapped,
    UploadStatus,
    ValidationResultWrapped,
)
from app.services.column_mapper import ColumnMappingService
from app.services.column_validator import ColumnValidator
from app.services.data_validator import DataValidator
from app.services.format_detector import FormatDetector
from app.services.pos_detector import ChileanPOSDetector

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/data", tags=["data"])

# Initialize Redis client for progress tracking (Story 4.5 - Task 12)
redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)

# Constants
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB in bytes
PREVIEW_ROWS = 10  # Number of rows to return in preview


@router.post(
    "/preview",
    response_model=UploadPreviewResponseWrapped,
    status_code=status.HTTP_200_OK,
)
@conditional_limit(
    "10 per hour"
)  # Task 5.6: Rate limiting (disabled when RATE_LIMIT_ENABLED=False)
async def preview_csv_upload(
    request: Request,  # Required for rate limiting  # noqa: ARG001
    *,
    session: SessionDep,
    current_user: CurrentUser,
    file: UploadFile = File(...),
) -> dict[str, Any]:
    """
    Generate CSV preview with column detection and sample rows.

    AC#5: Returns columns[], preview_rows[], row_count, file_size_mb
    AC#6: RLS tenant isolation enforced via CurrentUser dependency

    ## Business Logic:
    1. Validates file extension (.csv) and size (<10MB)
    2. Parses CSV headers and first 10 rows
    3. Returns preview data for UI display

    ## Returns:
    - Wrapped API response with preview data

    ## Errors:
    - 400: Invalid file type, file too large, no headers, no data rows
    - 422: CSV parsing error
    """
    # AC#6: Set tenant context for RLS (CurrentUser already ensures auth)
    await set_tenant_context(session, current_user.tenant_id)

    # Validate file extension (AC#1 requirement)
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El archivo debe ser formato CSV (.csv)",
        )

    # Read file content
    try:
        contents = await file.read()
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error al leer el archivo: {str(e)}",
        )

    # Validate file size (AC#1 requirement: max 10MB)
    file_size_bytes = len(contents)
    if file_size_bytes > MAX_FILE_SIZE:
        file_size_mb = file_size_bytes / (1024 * 1024)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"El archivo es demasiado grande ({file_size_mb:.2f} MB). Máximo 10 MB.",
        )

    # Parse CSV (AC#4 requirement: validate file is readable, has headers, has data)
    try:
        # Decode contents (try UTF-8, fall back to Latin-1)
        try:
            text_content = contents.decode("utf-8")
        except UnicodeDecodeError:
            text_content = contents.decode("latin-1")

        # Parse CSV
        csv_file = io.StringIO(text_content)
        csv_reader = csv.DictReader(csv_file)

        # Get column names (AC#4: file has headers)
        if not csv_reader.fieldnames:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se detectaron columnas. Verifica que el archivo tenga encabezados.",
            )

        columns = list(csv_reader.fieldnames)

        # Read first PREVIEW_ROWS rows
        preview_rows: list[dict[str, str]] = []
        total_row_count = 0

        for row in csv_reader:
            total_row_count += 1
            if len(preview_rows) < PREVIEW_ROWS:
                # Convert row to dict with string values
                preview_rows.append({k: str(v) for k, v in row.items()})

        # AC#4: file has data rows (at least 1 row after headers)
        if total_row_count == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se encontraron filas de datos después de los encabezados.",
            )

        # Calculate file size in MB
        file_size_mb = file_size_bytes / (1024 * 1024)

        # Story 4.2 - Task 7: Perform intelligent analysis (AC#2, AC#7)
        # Use stratified sampling to get representative rows from throughout the file
        # This helps find unambiguous dates (day > 12) that may appear later in the file
        csv_file.seek(0)  # Reset to beginning
        csv_reader = csv.DictReader(csv_file)

        # Read all rows into memory for stratified sampling (for files up to 10MB this is fine)
        all_rows = [{k: str(v) for k, v in row.items()} for row in csv_reader]

        # Stratified sampling: take rows from 10 different positions (0%, 10%, 20%, ..., 90%)
        # Plus some extra rows around each position for better coverage
        sample_rows = []
        if len(all_rows) <= 100:
            # Small file: use all rows
            sample_rows = all_rows
        else:
            # Large file: stratified sampling
            # Take ~10 rows from each of 10 segments (100 rows total)
            segment_size = len(all_rows) // 10
            for segment in range(10):
                start_idx = segment * segment_size
                # Take up to 10 rows from each segment
                for i in range(min(10, segment_size)):
                    idx = start_idx + i
                    if idx < len(all_rows):
                        sample_rows.append(all_rows[idx])

        # 1. Detect Chilean POS system (AC#7)
        pos_detector = ChileanPOSDetector()
        pos_result = pos_detector.detect(columns, sample_rows)

        # 2. Suggest column mappings (AC#2, AC#7)
        column_mapper = ColumnMappingService()
        mapping_suggestions = column_mapper.suggest_mappings(
            columns, sample_rows, pos_result.system
        )

        # 3. Detect number and date formats (AC#7)
        format_detector = FormatDetector()

        # Collect all numeric values for format detection
        numeric_samples = []
        date_samples = []
        for row in sample_rows:
            for value in row.values():
                # Heuristic: values with digits and separators are numeric
                if value and any(c.isdigit() for c in value):
                    if any(sep in value for sep in [",", "."]):
                        numeric_samples.append(value)
                    # Heuristic: values with date separators are dates
                    if any(sep in value for sep in ["/", "-"]) and len(value) >= 8:
                        date_samples.append(value)

        number_format, number_confidence = format_detector.detect_number_format(
            numeric_samples
        )
        date_format, date_confidence = format_detector.detect_date_format(date_samples)

        format_detection = FormatDetectionResult(
            number_format=number_format,
            number_confidence=number_confidence,
            date_format=date_format,
            date_confidence=date_confidence,
            detected_pos_system=pos_result.system,
            pos_badge_eligible=pos_result.badge_eligible,
        )

        # 4. Smart-sample rows with unambiguous dates for format detection
        # An unambiguous date has day > 12 (e.g., 13/01/2024 is clearly DD/MM)
        # or month > 12 (e.g., 01/13/2024 is clearly MM/DD)
        # Search through ALL rows using stratified sampling to find unambiguous dates
        sampled_date_rows: list[dict[str, str]] = []
        unambiguous_rows: list[dict[str, str]] = []

        date_pattern = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{4})")

        def has_unambiguous_date(row: dict[str, str]) -> bool:
            """Check if a row contains any unambiguous date (day or month > 12)."""
            for value in row.values():
                if value:
                    # Strip time component if present
                    date_part = value.strip().split(" ")[0]
                    match = date_pattern.match(date_part)
                    if match:
                        first = int(match.group(1))
                        second = int(match.group(2))
                        # If either part > 12, this date is unambiguous
                        if first > 12 or second > 12:
                            return True
            return False

        # Search for unambiguous dates using stratified sampling across the entire file
        # This ensures we check rows from beginning, middle, and end of file
        if len(all_rows) <= 100:
            # Small file: check all rows
            rows_to_check = all_rows
        else:
            # Large file: stratified sampling - check 1 row from each 1% of file
            # This gives us 100 check points spread evenly throughout the file
            step = max(1, len(all_rows) // 100)
            rows_to_check = [all_rows[i] for i in range(0, len(all_rows), step)]

        for row in rows_to_check:
            if has_unambiguous_date(row):
                unambiguous_rows.append(row)
                if len(unambiguous_rows) >= 10:  # Cap at 10 rows
                    break

        # Use unambiguous rows if found, otherwise fall back to preview rows
        if unambiguous_rows:
            sampled_date_rows = unambiguous_rows
        else:
            sampled_date_rows = preview_rows[:10]

        # AC#5: Return enhanced preview response with analysis
        preview_data = UploadPreviewResponse(
            columns=columns,
            preview_rows=preview_rows,
            row_count=total_row_count,
            file_size_mb=round(file_size_mb, 2),
            # Story 4.2 additions
            mapping_suggestions=mapping_suggestions,
            format_detection=format_detection,
            # Smart-sampled rows for date format detection
            sampled_date_rows=sampled_date_rows,
        )

        return {
            "status": "success",
            "data": preview_data,
            "message": None,
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Error al procesar el archivo CSV: {str(e)}",
        )


@router.post(
    "/validate-column",
    response_model=ColumnValidationResponseWrapped,
    status_code=status.HTTP_200_OK,
)
@conditional_limit(
    "30 per minute"
)  # More frequent than preview since used during mapping (disabled when RATE_LIMIT_ENABLED=False)
async def validate_column_mapping(
    request: Request,  # Required for rate limiting  # noqa: ARG001
    *,
    session: SessionDep,
    current_user: CurrentUser,
    validation_request: ColumnValidationRequest,
) -> dict[str, Any]:
    """
    Validate CSV column data against selected system column type.

    Story 4.2 - Dynamic Validation Enhancement
    This endpoint is called when users change column mappings in the UI
    to provide real-time feedback on whether the CSV data matches the
    expected format for the selected system column.

    ## Business Logic:
    1. Validates sample CSV values against the expected format of the system column
    2. Returns confidence level (HIGH/MEDIUM/LOW/None)
    3. Provides explanation of validation result
    4. Shows expected format and example

    ## Returns:
    - Wrapped API response with validation result

    ## Errors:
    - 400: Invalid request
    """
    # Set tenant context for RLS
    await set_tenant_context(session, current_user.tenant_id)

    try:
        # Validate column data
        validator = ColumnValidator()
        confidence, reason = validator.validate_column(
            validation_request.system_column, validation_request.sample_values
        )

        # Get expected format info
        expected_info = validator.get_expected_format(validation_request.system_column)

        # Build result
        result = ColumnValidationResult(
            confidence=confidence,
            reason=reason,
            expected_format=expected_info["format"],
            expected_example=expected_info["example"],
            is_valid=confidence is not None,
        )

        return {
            "status": "success",
            "data": result,
            "message": None,
        }

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error al validar columna: {str(e)}",
        )


@router.post(
    "/mapping-templates",
    response_model=MappingTemplateResponseWrapped,
    status_code=status.HTTP_201_CREATED,
)
async def create_mapping_template(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    template_data: MappingTemplateCreate,
) -> dict[str, Any]:
    """
    Save a column mapping configuration as a reusable template.

    AC#16: User can save mapping as template with custom name

    ## Business Logic:
    1. Validates template name is unique for company
    2. Creates mapping template record scoped to user's company
    3. Optionally scopes to location_id
    4. Can mark as default template for location

    ## Returns:
    - Wrapped API response with saved template data

    ## Errors:
    - 400: Template name already exists for this company
    - 403: User doesn't have access to specified location
    """
    # Set tenant context for RLS
    await set_tenant_context(session, current_user.tenant_id)

    # Get user's company_id from current_user
    # Note: current_user.tenant_id maps to a company via the tenant relationship
    # We need to get the company_id for the currently selected company
    from app.models import UserCompany

    result = await session.execute(
        select(UserCompany).where(
            UserCompany.user_id == current_user.id,
        )
    )
    user_company_record = result.scalars().first()

    if not user_company_record:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tiene acceso a ninguna empresa",
        )

    company_id = user_company_record.company_id

    # Check if template name already exists for this company
    existing_result = await session.execute(
        select(MappingTemplate).where(
            MappingTemplate.company_id == company_id,
            MappingTemplate.name == template_data.name,
        )
    )
    if existing_result.scalars().first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Ya existe una plantilla con el nombre '{template_data.name}'",
        )

    # If location_id specified, verify user has access to that location
    if template_data.location_id:
        from app.models import Location

        location = await session.get(Location, template_data.location_id)
        if not location or location.company_id != company_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tiene acceso a esta ubicación",
            )

    # If marking as default, unset other defaults for this location
    if template_data.is_default and template_data.location_id:
        defaults_result = await session.execute(
            select(MappingTemplate).where(
                MappingTemplate.company_id == company_id,
                MappingTemplate.location_id == template_data.location_id,
                MappingTemplate.is_default == True,  # noqa: E712
            )
        )
        for other_template in defaults_result.scalars():
            other_template.is_default = False
            session.add(other_template)

    # Create new mapping template
    new_template = MappingTemplate(
        company_id=company_id,
        location_id=template_data.location_id,
        name=template_data.name,
        mapping_config=template_data.mapping_config,
        format_config=template_data.format_config,
        detected_pos_system=template_data.detected_pos_system,
        is_default=template_data.is_default,
        last_used_at=None,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )

    session.add(new_template)
    await session.commit()
    await session.refresh(new_template)

    # Build response
    response_data = MappingTemplateResponse(
        id=new_template.id,
        company_id=new_template.company_id,
        location_id=new_template.location_id,
        name=new_template.name,
        mapping_config=new_template.mapping_config,
        format_config=new_template.format_config,
        detected_pos_system=new_template.detected_pos_system,
        is_default=new_template.is_default,
        last_used_at=new_template.last_used_at.isoformat()
        if new_template.last_used_at
        else None,
        created_at=new_template.created_at.isoformat(),
        updated_at=new_template.updated_at.isoformat(),
    )

    return {
        "status": "success",
        "data": response_data,
        "message": "Plantilla de mapeo guardada exitosamente",
    }


@router.post(
    "/detect-format",
    response_model=FormatDetectionResponseWrapped,
    status_code=status.HTTP_200_OK,
)
@conditional_limit(
    "10 per hour"
)  # Story 4.3 - Task 6.5: Rate limiting (disabled when RATE_LIMIT_ENABLED=False)
async def detect_format(
    request: Request,  # Required for rate limiting  # noqa: ARG001
    *,
    session: SessionDep,
    current_user: CurrentUser,
    req_data: FormatDetectionRequest,
) -> dict[str, Any]:
    """
    Detect number and date formats from CSV sample data.

    Story 4.3 - Task 6.4 (AC#7)

    Analyzes sample data to detect:
    - Number format (Chilean 1.234,56 vs US 1,234.56)
    - Date format (DD/MM/YYYY, YYYY-MM-DD, MM/DD/YYYY)
    - Mixed format warnings

    ## Returns:
    - FormatDetectionResponse with detected formats, confidence scores,
      sample parses, and warnings

    ## Errors:
    - 400: Invalid request data
    - 422: Validation error
    """
    # Story 4.3 - Task 6.5: Set tenant context for RLS
    await set_tenant_context(session, current_user.tenant_id)

    # Extract column values from sample data
    column_values = [row.get(req_data.column_name, "") for row in req_data.sample_data]

    # Initialize services
    detector = FormatDetector()

    # Detect number format (AC#1)
    number_format, number_confidence = detector.detect_number_format(column_values)

    # Detect date format (AC#2)
    date_format, date_confidence = detector.detect_date_format(column_values)

    # Detect mixed formats (AC#5)
    mixed_warning = detector.detect_mixed_formats(column_values, req_data.column_name)

    # Generate sample parses for preview (AC#3)
    sample_parses = []
    for value in column_values[:5]:  # First 5 samples
        if not value or value.strip() == "":
            continue

        # Try parsing as number
        try:
            if number_format == "chilean":
                parsed_num = detector.parse_chilean_number(value)
            else:
                parsed_num = detector.parse_us_number(value)

            sample_parses.append(
                {
                    "original": value,
                    "parsed": parsed_num,
                    "success": True,
                }
            )
            continue
        except ValueError:
            pass

        # Try parsing as date
        try:
            parsed_date = detector.parse_date(value, date_format)
            sample_parses.append(
                {
                    "original": value,
                    "parsed": parsed_date.isoformat(),
                    "success": True,
                }
            )
            continue
        except ValueError:
            pass

        # Could not parse
        sample_parses.append(
            {
                "original": value,
                "parsed": None,
                "success": False,
            }
        )

    # Build warnings list
    warnings = []
    if mixed_warning:
        warnings.append(mixed_warning)

    # Build response
    response_data = FormatDetectionResponse(
        number_format=number_format,
        number_confidence=number_confidence,
        date_format=date_format,
        date_confidence=date_confidence,
        sample_parses=sample_parses,
        warnings=warnings,
    )

    return {
        "status": "success",
        "data": response_data,
        "message": None,
    }


@router.post(
    "/reparse-samples",
    response_model=ReparseResponseWrapped,
    status_code=status.HTTP_200_OK,
)
@company_rate_limit("data/detect-format", fallback_limit="10/minute")
async def reparse_samples(
    request: Request,  # noqa: ARG001
    *,
    session: SessionDep,
    current_user: CurrentUser,
    body: ReparseRequest,
) -> dict[str, Any]:
    """
    Re-parse sample values with specified format settings.

    Story 4.3 - Dynamic format preview when user changes format selection.

    This endpoint allows the frontend to show users what their data will look
    like when parsed with different format settings, giving them hints about
    which format to use.

    ## Rate Limiting:
    - Uses same rate limit as detect-format endpoint
    - Per-company rate limiting based on subscription tier

    ## Returns:
    - ReparseResponse with sample_parses array

    ## Errors:
    - 400: Invalid format specification
    - 429: Rate limit exceeded
    """
    # Set tenant context for RLS
    await set_tenant_context(session, current_user.tenant_id)

    detector = FormatDetector()
    sample_parses = []

    for value in body.sample_values:
        if not value or not value.strip():
            sample_parses.append(
                {
                    "original": value,
                    "parsed": None,
                    "success": False,
                }
            )
            continue

        parsed_value = None
        success = False

        # Try to parse based on data type
        if body.data_type in ("number", "integer"):
            # Try parsing as number with specified format
            try:
                if body.number_format == "chilean":
                    parsed_value = detector.parse_chilean_number(value)
                else:
                    parsed_value = detector.parse_us_number(value)
                success = True
            except ValueError:
                pass
        elif body.data_type == "date":
            # Try parsing as date with specified format
            try:
                parsed_date = detector.parse_date(value, body.date_format)
                parsed_value = parsed_date.isoformat()
                success = True
            except ValueError:
                pass
        else:
            # For text or unknown, try both number and date
            # First try number
            try:
                if body.number_format == "chilean":
                    parsed_value = detector.parse_chilean_number(value)
                else:
                    parsed_value = detector.parse_us_number(value)
                success = True
            except ValueError:
                pass

            # If number failed, try date
            if not success:
                try:
                    parsed_date = detector.parse_date(value, body.date_format)
                    parsed_value = parsed_date.isoformat()
                    success = True
                except ValueError:
                    pass

        sample_parses.append(
            {
                "original": value,
                "parsed": parsed_value,
                "success": success,
            }
        )

    response_data = ReparseResponse(sample_parses=sample_parses)

    return {
        "status": "success",
        "data": response_data,
        "message": None,
    }


@router.post(
    "/validate",
    response_model=ValidationResultWrapped,
    status_code=status.HTTP_200_OK,
)
@company_rate_limit(
    "data/validate", fallback_limit="5/hour"
)  # Story 4.4: Per-company rate limiting
async def validate_csv(
    request: Request,  # Required for rate limiting
    *,
    session: SessionDep,
    current_user: CurrentUser,
    file: UploadFile = File(...),
    mapping_config: str = Form(...),  # JSON string of column mappings
    format_config: str = Form(...),  # JSON string of format settings
    location_id: int = Form(...),
    mode: UploadMode = Form(...),
) -> dict[str, Any]:
    """
    Validate CSV file before processing.

    Story 4.4 - Task 2 (AC#1, AC#9)

    Performs comprehensive validation:
    - Required columns mapped and present
    - Data types match expected formats
    - No duplicate transaction IDs
    - Row count < 1M
    - Range validation (quantity > 0, price >= 0, dates 1900-2099)
    - For Append mode: Check duplicates against database

    ## Rate Limiting:
    - Per-company rate limiting based on subscription tier
    - Free tier: 5/hour, 20/day (default)
    - Custom limits configurable via CompanyRateLimit table

    ## Returns:
    - ValidationResult with is_valid, errors[], warnings[]

    ## Errors:
    - 400: Invalid file type, file too large, invalid mapping/format config
    - 403: User doesn't have access to specified location
    - 429: Rate limit exceeded (includes X-RateLimit-* headers)
    """
    import logging

    logger = logging.getLogger(__name__)
    logger.info(
        f"validate_csv called: file={file.filename}, location_id={location_id}, mode={mode}"
    )

    # Story 4.4 - Task 2.5: Set tenant context for RLS
    await set_tenant_context(session, current_user.tenant_id)

    # Get user's company_id
    from app.models import UserCompany

    result = await session.execute(
        select(UserCompany).where(
            UserCompany.user_id == current_user.id,
        )
    )
    user_company_record = result.scalars().first()

    if not user_company_record:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tiene acceso a ninguna empresa",
        )

    company_id = user_company_record.company_id

    # Verify user has access to location
    from app.models import Location

    location = await session.get(Location, location_id)
    if not location or location.company_id != company_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tiene acceso a esta ubicación",
        )

    # Validate file extension
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El archivo debe ser formato CSV (.csv)",
        )

    # Validate file size (10MB max)
    try:
        contents = await file.read()
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error al leer el archivo: {str(e)}",
        )

    file_size_bytes = len(contents)
    if file_size_bytes > MAX_FILE_SIZE:
        file_size_mb = file_size_bytes / (1024 * 1024)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"El archivo es demasiado grande ({file_size_mb:.2f} MB). Máximo 10 MB.",
        )

    # Parse mapping and format configs
    import json

    try:
        mapping_dict = json.loads(mapping_config)
        format_dict = json.loads(format_config)
    except json.JSONDecodeError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error al parsear configuración: {str(e)}",
        )

    # Save file to temporary location for validation
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb", suffix=".csv", delete=False
        ) as temp_file:
            temp_file.write(contents)
            temp_file_path = temp_file.name

        # Run validation
        validator = DataValidator()

        # For Append mode, pass database session for duplicate check (AC#10)
        # For Replace mode, don't check against database
        db_session = session if mode == UploadMode.APPEND else None

        validation_result = validator.validate_csv(
            file_path=temp_file_path,
            mapping_config=mapping_dict,
            format_config=format_dict,
            location_id=location_id,
            company_id=company_id,
            mode=mode,
            db=db_session,
        )

        # Clean up temp file
        Path(temp_file_path).unlink(missing_ok=True)

        # Story 4.4 - Task 2.6: Return validation result
        return {
            "status": "success",
            "data": validation_result,
            "message": (
                "✓ Validación exitosa"
                if validation_result.is_valid
                else "Validación fallida: corrija los errores antes de continuar"
            ),
        }

    except Exception as e:
        # Clean up temp file on error
        if "temp_file_path" in locals():
            Path(temp_file_path).unlink(missing_ok=True)

        # Log the full error for debugging
        import logging
        import traceback

        logger = logging.getLogger(__name__)
        logger.error(f"Validation error: {str(e)}")
        logger.error(traceback.format_exc())

        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Error al validar el archivo: {str(e)}",
        )


@router.post(
    "/rejected-rows",
    status_code=status.HTTP_200_OK,
)
@company_rate_limit("data/rejected-rows", fallback_limit="5/hour")
async def download_rejected_rows(
    request: Request,  # Required for rate limiting
    *,
    session: SessionDep,
    current_user: CurrentUser,
    file: UploadFile = File(...),
    mapping_config: str = Form(...),  # JSON string of column mappings
    format_config: str = Form(...),  # JSON string of format settings
    location_id: int = Form(...),
    mode: UploadMode = Form(...),
):
    """
    Generate and download CSV containing only rows that failed validation.

    Story 4.4 - AC#12: Users can download rejected rows as CSV for correction

    This endpoint runs validation and returns a CSV file containing only the rows
    with errors. The CSV includes the original data plus an "error_details" column
    explaining why each row was rejected.

    ## Returns:
    - CSV file download (Content-Disposition: attachment)

    ## Errors:
    - 400: Invalid file type, no errors found
    - 403: User doesn't have access to specified location
    - 429: Rate limit exceeded
    """
    from fastapi.responses import StreamingResponse

    # Set tenant context for RLS
    await set_tenant_context(session, current_user.tenant_id)

    # Get user's company_id
    from app.models import UserCompany

    result = await session.execute(
        select(UserCompany).where(
            UserCompany.user_id == current_user.id,
        )
    )
    user_company_record = result.scalars().first()

    if not user_company_record:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tiene acceso a ninguna empresa",
        )

    company_id = user_company_record.company_id

    # Verify user has access to location
    from app.models import Location

    location = await session.get(Location, location_id)
    if not location or location.company_id != company_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tiene acceso a esta ubicación",
        )

    # Validate file extension
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El archivo debe ser formato CSV (.csv)",
        )

    # Read file content
    try:
        contents = await file.read()
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error al leer el archivo: {str(e)}",
        )

    # Parse mapping and format configs
    import json

    try:
        mapping_dict = json.loads(mapping_config)
        format_dict = json.loads(format_config)
    except json.JSONDecodeError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error al parsear configuración: {str(e)}",
        )

    # Save file to temporary location for validation
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb", suffix=".csv", delete=False
        ) as temp_file:
            temp_file.write(contents)
            temp_file_path = temp_file.name

        # Run validation
        validator = DataValidator()
        db_session = session if mode == UploadMode.APPEND else None

        validation_result = validator.validate_csv(
            file_path=temp_file_path,
            mapping_config=mapping_dict,
            format_config=format_dict,
            location_id=location_id,
            company_id=company_id,
            mode=mode,
            db=db_session,
        )

        # If no errors, return 400
        if validation_result.error_count == 0:
            Path(temp_file_path).unlink(missing_ok=True)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No hay filas rechazadas para descargar",
            )

        # Generate rejected rows CSV
        rejected_csv = validator.generate_rejected_rows_csv(
            file_path=temp_file_path,
            validation_result=validation_result,
        )

        # Clean up temp file
        Path(temp_file_path).unlink(missing_ok=True)

        # Return CSV file
        filename = f"filas_rechazadas_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"

        return StreamingResponse(
            io.BytesIO(rejected_csv.encode("utf-8")),
            media_type="text/csv",
            headers={
                "Content-Disposition": f"attachment; filename={filename}",
                "Content-Type": "text/csv; charset=utf-8",
            },
        )

    except HTTPException:
        raise
    except Exception as e:
        # Clean up temp file on error
        if "temp_file_path" in locals():
            Path(temp_file_path).unlink(missing_ok=True)

        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Error al generar archivo de filas rechazadas: {str(e)}",
        )


@router.post(
    "/upload",
    response_model=UploadResponseWrapped,
    status_code=status.HTTP_201_CREATED,
)
@company_rate_limit("data/upload", fallback_limit="5/hour")
async def upload_csv(
    request: Request,  # Required for rate limiting  # noqa: ARG001
    *,
    session: SessionDep,
    current_user: CurrentUser,
    file: UploadFile = File(...),
    upload_request: str = Form(...),  # JSON string of UploadRequest
) -> dict[str, Any]:
    """
    Upload CSV file for background processing.

    Story 4.5 - Task 4 (AC#1, AC#6)

    ## Business Logic:
    1. Validates company-level concurrency (AC#6): Only one upload per company at a time
    2. Validates file size and format
    3. Saves CSV file to persistent storage
    4. Creates Upload record with status="pending"
    5. Queues Celery task for background processing
    6. Optionally saves mapping template if save_template=true

    ## Returns:
    - UploadResponse with upload_id, task_id, status, message

    ## Errors:
    - 400: Invalid file type, file too large, invalid request
    - 403: User doesn't have access to specified location
    - 409: Another upload already in progress for this company (AC#6)
    - 429: Rate limit exceeded
    """
    import json

    # Set tenant context for RLS
    await set_tenant_context(session, current_user.tenant_id)

    # Get user's company_id
    from app.models import UserCompany

    result = await session.execute(
        select(UserCompany).where(
            UserCompany.user_id == current_user.id,
        )
    )
    user_company_record = result.scalars().first()

    if not user_company_record:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tiene acceso a ninguna empresa",
        )

    company_id = user_company_record.company_id

    # Parse upload request
    try:
        upload_data = json.loads(upload_request)
        upload_req = UploadRequest(**upload_data)
    except (json.JSONDecodeError, ValueError) as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error al parsear datos de carga: {str(e)}",
        )

    # AC#6: Check for active uploads (company-level concurrency control)
    # Only allow one upload per company at a time
    active_upload_result = await session.execute(
        select(Upload).where(
            Upload.company_id == company_id,
            Upload.status.in_(
                [
                    UploadStatus.PENDING,
                    UploadStatus.VALIDATING,
                    UploadStatus.PROCESSING,
                    UploadStatus.AGGREGATING,
                ]
            ),
        )
    )
    active_upload = active_upload_result.scalars().first()

    if active_upload:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Una carga de datos ya está en proceso. Por favor espere a que termine.",
        )

    # Verify user has access to location
    from app.models import Location

    location = await session.get(Location, upload_req.location_id)
    if not location or location.company_id != company_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tiene acceso a esta ubicación",
        )

    # Validate file extension
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El archivo debe ser formato CSV (.csv)",
        )

    # Read and validate file size
    try:
        contents = await file.read()
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error al leer el archivo: {str(e)}",
        )

    file_size_bytes = len(contents)
    if file_size_bytes > MAX_FILE_SIZE:
        file_size_mb = file_size_bytes / (1024 * 1024)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"El archivo es demasiado grande ({file_size_mb:.2f} MB). Máximo 10 MB.",
        )

    # Save file to persistent storage: /uploads/{company_id}/{timestamp}_{filename}.csv
    upload_dir = Path(f"/uploads/{company_id}")
    upload_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    safe_filename = f"{timestamp}_{file.filename}"
    file_path = upload_dir / safe_filename

    try:
        with open(file_path, "wb") as f:
            f.write(contents)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al guardar el archivo: {str(e)}",
        )

    # Create Upload record
    new_upload = Upload(
        company_id=company_id,
        location_id=upload_req.location_id,
        user_id=current_user.id,
        mapping_template_id=None,  # Will be set if save_template=true
        file_name=file.filename,
        file_size_bytes=file_size_bytes,
        file_path=str(file_path),
        mode=upload_req.mode,
        status=UploadStatus.PENDING,
        task_id=None,  # Will be set after queuing Celery task
        mapping_config=upload_req.mapping_config,
        format_config=upload_req.format_config,
        uploaded_at=datetime.utcnow(),
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )

    session.add(new_upload)
    await session.commit()
    await session.refresh(new_upload)

    # Queue Celery task for background processing
    from app.workers.tasks import process_csv_task

    task = process_csv_task.delay(new_upload.id)
    task_id = task.id

    # Update upload record with task_id
    new_upload.task_id = task_id
    session.add(new_upload)
    await session.commit()

    # Optionally save mapping template
    if upload_req.save_template and upload_req.template_name:
        try:
            # Check if template name already exists
            existing_template_result = await session.execute(
                select(MappingTemplate).where(
                    MappingTemplate.company_id == company_id,
                    MappingTemplate.name == upload_req.template_name,
                )
            )
            if not existing_template_result.scalars().first():
                new_template = MappingTemplate(
                    company_id=company_id,
                    location_id=upload_req.location_id,
                    name=upload_req.template_name,
                    mapping_config=upload_req.mapping_config,
                    format_config=upload_req.format_config,
                    detected_pos_system=upload_req.format_config.get(
                        "detected_pos_system"
                    ),
                    is_default=False,
                    last_used_at=datetime.utcnow(),
                    created_at=datetime.utcnow(),
                    updated_at=datetime.utcnow(),
                )
                session.add(new_template)
                await session.commit()
                await session.refresh(new_template)

                # Update upload record with template_id
                new_upload.mapping_template_id = new_template.id
                session.add(new_upload)
                await session.commit()
        except Exception:
            # Non-critical error: continue even if template save fails
            pass

    # Build response
    from app.schemas.data import UploadResponse

    response_data = UploadResponse(
        upload_id=new_upload.id,
        task_id=task_id,
        status=UploadStatus.PENDING,
        message=f"Archivo '{file.filename}' subido exitosamente. Procesamiento en progreso.",
    )

    return {
        "status": "success",
        "data": response_data,
        "message": "Archivo subido exitosamente",
    }


@router.get(
    "/status/{upload_id}",
    response_model=dict[str, Any],
    status_code=status.HTTP_200_OK,
)
async def get_upload_status(
    upload_id: int,
    *,
    session: SessionDep,
    current_user: CurrentUser,
) -> dict[str, Any]:
    """
    Get processing status for an upload.

    Story 4.5 - Task 5 (AC#3, AC#4)

    ## Business Logic:
    1. Fetches Upload record from database
    2. Retrieves progress from Redis cache (if available)
    3. Returns status, progress, estimated time remaining
    4. Returns quality metrics when completed

    ## Returns:
    - ProcessingStatusResponse with status, progress_pct, rows_processed, etc.

    ## Errors:
    - 403: User doesn't have access to this upload
    - 404: Upload not found
    """
    from app.schemas.data import (
        ProcessingStatusResponse,
        ProcessingStatusResponseWrapped,
    )

    # Set tenant context for RLS
    await set_tenant_context(session, current_user.tenant_id)

    # Get user's company_id
    from app.models import UserCompany

    result = await session.execute(
        select(UserCompany).where(
            UserCompany.user_id == current_user.id,
        )
    )
    user_company_record = result.scalars().first()

    if not user_company_record:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tiene acceso a ninguna empresa",
        )

    company_id = user_company_record.company_id

    # Fetch upload record (RLS will automatically filter by company)
    upload = await session.get(Upload, upload_id)

    if not upload:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Carga no encontrada",
        )

    # Verify user has access to this upload (additional check beyond RLS)
    if upload.company_id != company_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tiene acceso a esta carga",
        )

    # Retrieve progress from Redis cache (Story 4.5 - Task 12)
    progress_pct = None
    estimated_remaining_seconds = None

    # Only check Redis if upload is in processing state
    if upload.status in [
        UploadStatus.PROCESSING,
        UploadStatus.VALIDATING,
        UploadStatus.AGGREGATING,
    ]:
        try:
            progress_key = f"upload:{upload_id}:progress"
            progress_data = redis_client.get(progress_key)
            if progress_data:
                progress_json = json.loads(progress_data)
                progress_pct = progress_json.get("progress_pct")
                estimated_remaining_seconds = progress_json.get(
                    "estimated_remaining_seconds"
                )
        except Exception as e:
            # Log error but don't fail the request
            logger.warning(f"Redis error retrieving progress: {e}")

    # Build response
    response_data = ProcessingStatusResponse(
        upload_id=upload.id,
        status=upload.status,
        progress_pct=progress_pct,  # From Redis cache (Task 12)
        rows_processed=upload.rows_processed,
        rows_total=upload.rows_total,
        estimated_remaining_seconds=estimated_remaining_seconds,  # From Redis cache (Task 12)
        errors=[upload.error_log] if upload.error_log else [],
        quality_score=upload.quality_score,
        completeness_score=upload.completeness_score,
        processing_time_ms=upload.processing_time_ms,
    )

    return ProcessingStatusResponseWrapped(
        status="success",
        data=response_data,
        message=None,
    ).model_dump()
