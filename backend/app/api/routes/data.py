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
from fastapi import (
    APIRouter,
    File,
    Form,
    HTTPException,
    Query,
    Request,
    Response,
    UploadFile,
    status,
)
from sqlmodel import select

from app.api.deps import CurrentUser, SessionDep, set_tenant_context
from app.core.config import settings
from app.core.rate_limit import company_rate_limit, conditional_limit, limiter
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
    MappingTemplateListResponseWrapped,
    MappingTemplateResponse,
    MappingTemplateResponseWrapped,
    MappingTemplateUpdate,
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
    response: Response,  # Required for rate limiting header injection  # noqa: ARG001
    request: Request,  # Required for rate limiting IP extraction  # noqa: ARG001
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
    response: Response,  # Required for rate limiting header injection  # noqa: ARG001
    request: Request,  # Required for rate limiting IP extraction  # noqa: ARG001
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

    from app.models import Location, UserCompany

    # Determine company_id from location (for multi-company user support)
    # If location_id is specified, use its company; otherwise use user's first company
    if template_data.location_id:
        location = await session.get(Location, template_data.location_id)
        if not location:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tiene acceso a esta ubicación",
            )

        # Verify user has access to this location's company
        result = await session.execute(
            select(UserCompany).where(
                UserCompany.user_id == current_user.id,
                UserCompany.company_id == location.company_id,
            )
        )
        user_company_record = result.scalars().first()

        if not user_company_record:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tiene acceso a esta ubicación",
            )

        company_id = location.company_id
    else:
        # No location specified - use user's first company (for company-wide templates)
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

    # Check if template name already exists for this company - upsert behavior
    existing_result = await session.execute(
        select(MappingTemplate).where(
            MappingTemplate.company_id == company_id,
            MappingTemplate.name == template_data.name,
        )
    )
    existing_template = existing_result.scalars().first()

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
            if not existing_template or other_template.id != existing_template.id:
                other_template.is_default = False
                session.add(other_template)

    if existing_template:
        # Update existing template (upsert behavior)
        existing_template.location_id = template_data.location_id
        existing_template.mapping_config = template_data.mapping_config
        existing_template.format_config = template_data.format_config
        existing_template.detected_pos_system = template_data.detected_pos_system
        existing_template.is_default = template_data.is_default
        existing_template.updated_at = datetime.utcnow()
        session.add(existing_template)
        await session.commit()
        await session.refresh(existing_template)
        new_template = existing_template
    else:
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


@router.get(
    "/mapping-templates",
    response_model=MappingTemplateListResponseWrapped,
    status_code=status.HTTP_200_OK,
)
async def get_mapping_templates(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    location_id: int | None = None,
) -> dict[str, Any]:
    """
    Get mapping templates for the user's company.

    Optionally filter by location_id to get templates specific to a location.
    Templates with is_default=True are returned first.

    ## Query Parameters:
    - location_id (optional): Filter templates by location

    ## Returns:
    - List of mapping templates ordered by is_default (desc), last_used_at (desc)
    """
    # Set tenant context for RLS
    await set_tenant_context(session, current_user.tenant_id)

    from app.models import Location, UserCompany

    # Determine company context based on location_id (multi-company support)
    if location_id is not None:
        # Get company from the location
        location = await session.get(Location, location_id)
        if not location:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tiene acceso a esta ubicación",
            )

        # Verify user has access to this location's company
        result = await session.execute(
            select(UserCompany).where(
                UserCompany.user_id == current_user.id,
                UserCompany.company_id == location.company_id,
            )
        )
        user_company_record = result.scalars().first()

        if not user_company_record:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tiene acceso a esta ubicación",
            )

        company_id = location.company_id

        # Build query - get templates for this company
        # Include templates that are either global (no location) or for this specific location
        query = select(MappingTemplate).where(
            MappingTemplate.company_id == company_id,
            (MappingTemplate.location_id == location_id)
            | (MappingTemplate.location_id.is_(None)),
        )
    else:
        # No location specified - get templates from ALL user's companies
        result = await session.execute(
            select(UserCompany).where(
                UserCompany.user_id == current_user.id,
            )
        )
        user_company_records = result.scalars().all()

        if not user_company_records:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tiene acceso a ninguna empresa",
            )

        company_ids = [uc.company_id for uc in user_company_records]

        # Build query - get templates for all user's companies
        query = select(MappingTemplate).where(
            MappingTemplate.company_id.in_(company_ids),
        )

    # Order by default first, then by last used
    query = query.order_by(
        MappingTemplate.is_default.desc(),
        MappingTemplate.last_used_at.desc().nullslast(),
        MappingTemplate.created_at.desc(),
    )

    templates_result = await session.execute(query)
    templates = templates_result.scalars().all()

    # Build response
    response_data = [
        MappingTemplateResponse(
            id=template.id,
            company_id=template.company_id,
            location_id=template.location_id,
            name=template.name,
            mapping_config=template.mapping_config,
            format_config=template.format_config,
            detected_pos_system=template.detected_pos_system,
            is_default=template.is_default,
            last_used_at=template.last_used_at.isoformat()
            if template.last_used_at
            else None,
            created_at=template.created_at.isoformat(),
            updated_at=template.updated_at.isoformat(),
        )
        for template in templates
    ]

    return {
        "status": "success",
        "data": response_data,
        "message": None,
    }


@router.put(
    "/mapping-templates/{template_id}",
    response_model=MappingTemplateResponseWrapped,
    status_code=status.HTTP_200_OK,
)
async def update_mapping_template(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    template_id: int,
    template_data: MappingTemplateUpdate,
) -> dict[str, Any]:
    """
    Update an existing mapping template.

    Only the template owner (same company) can update the template.
    If is_default is set to True, other templates for the same location
    will have is_default set to False.

    ## Path Parameters:
    - template_id: ID of the template to update

    ## Request Body:
    - name (optional): New template name
    - mapping_config (optional): New column mappings
    - format_config (optional): New format settings
    - detected_pos_system (optional): New POS system
    - is_default (optional): Set as default template

    ## Returns:
    - Updated mapping template
    """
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

    # Get the template
    result = await session.execute(
        select(MappingTemplate).where(
            MappingTemplate.id == template_id,
            MappingTemplate.company_id == company_id,
        )
    )
    template = result.scalars().first()

    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Plantilla no encontrada",
        )

    # If setting is_default=True, unset other defaults for this location
    if template_data.is_default is True and template.location_id:
        defaults_result = await session.execute(
            select(MappingTemplate).where(
                MappingTemplate.company_id == company_id,
                MappingTemplate.location_id == template.location_id,
                MappingTemplate.is_default == True,  # noqa: E712
                MappingTemplate.id != template_id,
            )
        )
        for other_template in defaults_result.scalars():
            other_template.is_default = False
            session.add(other_template)

    # Update fields that were provided
    if template_data.name is not None:
        template.name = template_data.name
    if template_data.mapping_config is not None:
        template.mapping_config = template_data.mapping_config
    if template_data.format_config is not None:
        template.format_config = template_data.format_config
    if template_data.detected_pos_system is not None:
        template.detected_pos_system = template_data.detected_pos_system
    if template_data.is_default is not None:
        template.is_default = template_data.is_default

    template.updated_at = datetime.utcnow()
    session.add(template)
    await session.commit()
    await session.refresh(template)

    # Build response
    response_data = MappingTemplateResponse(
        id=template.id,
        company_id=template.company_id,
        location_id=template.location_id,
        name=template.name,
        mapping_config=template.mapping_config,
        format_config=template.format_config,
        detected_pos_system=template.detected_pos_system,
        is_default=template.is_default,
        last_used_at=template.last_used_at.isoformat()
        if template.last_used_at
        else None,
        created_at=template.created_at.isoformat(),
        updated_at=template.updated_at.isoformat(),
    )

    return {
        "status": "success",
        "data": response_data,
        "message": "Plantilla actualizada exitosamente",
    }


@router.get(
    "/mapping-templates/{template_id}",
    response_model=MappingTemplateResponseWrapped,
    status_code=status.HTTP_200_OK,
)
async def get_mapping_template(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    template_id: int,
) -> dict[str, Any]:
    """
    Get a specific mapping template by ID.

    Story 4.9 - AC#4: Load saved templates for uploads

    ## Path Parameters:
    - template_id: ID of the template to retrieve

    ## Returns:
    - Single mapping template

    ## Errors:
    - 404: Template not found or user doesn't have access
    """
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

    # Get the template
    result = await session.execute(
        select(MappingTemplate).where(
            MappingTemplate.id == template_id,
            MappingTemplate.company_id == company_id,
        )
    )
    template = result.scalars().first()

    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Plantilla no encontrada",
        )

    # Build response
    response_data = MappingTemplateResponse(
        id=template.id,
        company_id=template.company_id,
        location_id=template.location_id,
        name=template.name,
        mapping_config=template.mapping_config,
        format_config=template.format_config,
        detected_pos_system=template.detected_pos_system,
        is_default=template.is_default,
        last_used_at=template.last_used_at.isoformat()
        if template.last_used_at
        else None,
        created_at=template.created_at.isoformat(),
        updated_at=template.updated_at.isoformat(),
    )

    return {
        "status": "success",
        "data": response_data,
        "message": None,
    }


@router.delete(
    "/mapping-templates/{template_id}",
    status_code=status.HTTP_200_OK,
)
async def delete_mapping_template(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    template_id: int,
) -> dict[str, Any]:
    """
    Delete a mapping template.

    Story 4.9 - AC#6: Delete templates from Settings page

    Only Owner or Manager roles can delete templates.

    ## Path Parameters:
    - template_id: ID of the template to delete

    ## Returns:
    - Success message

    ## Errors:
    - 403: User doesn't have permission (viewer/analyst role)
    - 404: Template not found or user doesn't have access
    """
    # Set tenant context for RLS
    await set_tenant_context(session, current_user.tenant_id)

    # Get user's company_id and role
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

    # Check role - only owner/manager can delete templates
    if user_company_record.role not in ["owner", "manager"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo propietarios y gerentes pueden eliminar plantillas",
        )

    # Get the template
    result = await session.execute(
        select(MappingTemplate).where(
            MappingTemplate.id == template_id,
            MappingTemplate.company_id == company_id,
        )
    )
    template = result.scalars().first()

    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Plantilla no encontrada",
        )

    template_name = template.name

    # Delete the template
    await session.delete(template)
    await session.commit()

    return {
        "status": "success",
        "data": None,
        "message": f"Plantilla '{template_name}' eliminada exitosamente",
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
    response: Response,  # Required for rate limiting header injection  # noqa: ARG001
    request: Request,  # Required for rate limiting IP extraction  # noqa: ARG001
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
@limiter.exempt  # Exempt from slowapi default limits - uses custom company_rate_limit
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
@limiter.exempt  # Exempt from slowapi default limits - uses custom company_rate_limit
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

    # First get the location to determine which company context to use
    from app.models import Location, UserCompany

    location = await session.get(Location, location_id)
    if not location:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tiene acceso a esta ubicación",
        )

    # Now verify user has access to the location's company
    # This supports multi-company users by checking against the location's company
    result = await session.execute(
        select(UserCompany).where(
            UserCompany.user_id == current_user.id,
            UserCompany.company_id == location.company_id,
        )
    )
    user_company_record = result.scalars().first()

    if not user_company_record:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tiene acceso a esta ubicación",
        )

    company_id = location.company_id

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
@limiter.exempt  # Exempt from slowapi default limits - uses custom company_rate_limit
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

    # First get the location to determine which company context to use
    from app.models import Location, UserCompany

    location = await session.get(Location, location_id)
    if not location:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tiene acceso a esta ubicación",
        )

    # Verify user has access to the location's company
    result = await session.execute(
        select(UserCompany).where(
            UserCompany.user_id == current_user.id,
            UserCompany.company_id == location.company_id,
        )
    )
    user_company_record = result.scalars().first()

    if not user_company_record:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tiene acceso a esta ubicación",
        )

    company_id = location.company_id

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
@limiter.exempt  # Exempt from slowapi default limits - uses custom company_rate_limit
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

    # Parse upload request first to get location_id
    try:
        upload_data = json.loads(upload_request)
        upload_req = UploadRequest(**upload_data)
    except (json.JSONDecodeError, ValueError) as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error al parsear datos de carga: {str(e)}",
        )

    # First get the location to determine which company context to use
    from app.models import Company, Location, UserCompany

    location = await session.get(Location, upload_req.location_id)
    if not location:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tiene acceso a esta ubicación",
        )

    # Verify user has access to the location's company
    result = await session.execute(
        select(UserCompany).where(
            UserCompany.user_id == current_user.id,
            UserCompany.company_id == location.company_id,
        )
    )
    user_company_record = result.scalars().first()

    if not user_company_record:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tiene acceso a esta ubicación",
        )

    company_id = location.company_id

    # CRITICAL: Check if this is a demo company (AC#4 - Story 4.5 constraint)
    # Demo companies (is_demo=TRUE) MUST be blocked from CSV upload
    company = await session.get(Company, company_id)
    if company and company.is_demo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Esta es una cuenta demo - no se permiten subidas de datos",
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

    # Save file to persistent storage: {UPLOAD_DIR}/{company_id}/{timestamp}_{filename}.csv
    # Also store in Redis for cross-container access (Railway ephemeral filesystem)
    upload_dir = Path(settings.UPLOAD_DIR) / str(company_id)
    upload_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    safe_filename = f"{timestamp}_{file.filename}"
    file_path = upload_dir / safe_filename

    try:
        with open(file_path, "wb") as f:
            f.write(contents)
    except Exception as e:
        # Log but don't fail - we'll use Redis as primary storage
        logger.warning(f"Failed to save file to local storage: {e}")

    # Store CSV content in Redis for Celery worker access (Railway ephemeral filesystem fix)
    # Key format: csv_content:{file_path} with 24h TTL
    try:
        from app.core.redis import RedisClient

        redis_client = await RedisClient.get_client()
        redis_key = f"csv_content:{file_path}"
        # Store as UTF-8 string (CSV is text content)
        csv_content = contents.decode("utf-8")
        # Set 24 hour TTL for cleanup
        await redis_client.setex(redis_key, 86400, csv_content)
        logger.info(f"CSV content stored in Redis: {redis_key}")
    except Exception as e:
        logger.error(f"Failed to store CSV in Redis: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al guardar el archivo: {str(e)}",
        )

    # Create Upload record
    # Story 4-10: Extract detected_pos_system from format_config for persistence (AC#3)
    detected_pos_system = (
        upload_req.format_config.get("detected_pos_system")
        if upload_req.format_config
        else None
    )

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
        detected_pos_system=detected_pos_system,  # Story 4-10: Chilean POS Detection Badge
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

    # Fetch upload record first
    upload = await session.get(Upload, upload_id)

    if not upload:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Carga no encontrada",
        )

    # Verify user has access to the upload's company (multi-company support)
    from app.models import UserCompany

    result = await session.execute(
        select(UserCompany).where(
            UserCompany.user_id == current_user.id,
            UserCompany.company_id == upload.company_id,
        )
    )
    user_company_record = result.scalars().first()

    if not user_company_record:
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
        # Story 4-10: Chilean POS Detection Badge (AC#6)
        detected_pos_system=upload.detected_pos_system,
    )

    return ProcessingStatusResponseWrapped(
        status="success",
        data=response_data,
        message=None,
    ).model_dump()


@router.get(
    "/uploads",
    response_model=dict[str, Any],
    status_code=status.HTTP_200_OK,
)
async def list_uploads(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page (max 100)"),
    # Story 4.8 - AC#2: History Filtering
    location_id: int | None = Query(None, description="Filter by location ID"),
    status_filter: str | None = Query(
        None,
        alias="status",
        description="Filter by status (PENDING/VALIDATING/PROCESSING/AGGREGATING/COMPLETED/FAILED)",
    ),
    date_from: datetime | None = Query(
        None, description="Filter uploads from this date"
    ),
    date_to: datetime | None = Query(
        None, description="Filter uploads until this date"
    ),
    user_id: str | None = Query(None, description="Filter by uploader user ID (UUID)"),
    # Story 4-10 - AC#7: POS System Filtering
    pos_system: str | None = Query(
        None,
        description="Filter by detected POS system (defontana/buk/nubox/siigo/generic_chilean)",
    ),
) -> dict[str, Any]:
    """
    List all uploads for the current user's company with optional filters.

    Story 4.5 - Upload History Page
    Story 4.8 - AC#2: History Filtering

    ## Parameters:
    - page: Page number (1-indexed, default: 1)
    - page_size: Items per page (default: 20, max: 100)
    - location_id: Filter by location (optional)
    - status: Filter by status (optional)
    - date_from: Filter uploads from this date (optional)
    - date_to: Filter uploads until this date (optional)
    - user_id: Filter by uploader user ID (optional)

    ## Returns:
    - UploadListResponse with paginated list of uploads

    ## Errors:
    - 403: User doesn't have access to any company
    """
    import uuid as uuid_module

    from sqlalchemy import and_, func

    from app.models import Location, User, UserCompany
    from app.schemas.data import (
        UploadListItem,
        UploadListResponse,
        UploadListResponseWrapped,
    )

    # Validate pagination (Query already does validation, but keep for safety)
    if page < 1:
        page = 1
    if page_size < 1:
        page_size = 20
    if page_size > 100:
        page_size = 100

    # Set tenant context for RLS
    await set_tenant_context(session, current_user.tenant_id)

    # Get ALL user's companies (multi-company support)
    result = await session.execute(
        select(UserCompany).where(
            UserCompany.user_id == current_user.id,
        )
    )
    user_company_records = result.scalars().all()

    if not user_company_records:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User not associated with any company",
        )

    # Get list of company IDs the user has access to
    company_ids = [uc.company_id for uc in user_company_records]

    # Build filter conditions (Story 4.8 - AC#2)
    # Filter by all companies user has access to (multi-company support)
    conditions = [Upload.company_id.in_(company_ids)]

    if location_id is not None:
        conditions.append(Upload.location_id == location_id)

    if status_filter is not None:
        # Validate status value
        valid_statuses = [
            "PENDING",
            "VALIDATING",
            "PROCESSING",
            "AGGREGATING",
            "COMPLETED",
            "FAILED",
        ]
        if status_filter.upper() in valid_statuses:
            conditions.append(Upload.status == status_filter.upper())

    if date_from is not None:
        conditions.append(Upload.uploaded_at >= date_from)

    if date_to is not None:
        conditions.append(Upload.uploaded_at <= date_to)

    if user_id is not None:
        try:
            user_uuid = uuid_module.UUID(user_id)
            conditions.append(Upload.user_id == user_uuid)
        except ValueError:
            pass  # Invalid UUID, ignore filter

    # Story 4-10 - AC#7: POS System Filtering
    if pos_system is not None:
        valid_pos_systems = ["defontana", "buk", "nubox", "siigo", "generic_chilean"]
        if pos_system.lower() in valid_pos_systems:
            conditions.append(Upload.detected_pos_system == pos_system.lower())

    filter_clause = and_(*conditions)

    # Get total count with filters
    count_result = await session.execute(
        select(func.count(Upload.id)).where(filter_clause)
    )
    total = count_result.scalar() or 0

    # Get paginated uploads with location names and user names (Story 4.8 - AC#1)
    offset = (page - 1) * page_size
    result = await session.execute(
        select(
            Upload,
            Location.name.label("location_name"),
            User.full_name.label("user_name"),
        )
        .outerjoin(Location, Upload.location_id == Location.id)
        .outerjoin(User, Upload.user_id == User.id)
        .where(filter_clause)
        .order_by(Upload.uploaded_at.desc())  # AC#7: Newest first
        .offset(offset)
        .limit(page_size)
    )
    rows = result.all()

    # Build response items
    uploads = []
    for row in rows:
        upload = row[0]  # Upload model
        location_name = row[1]  # Location name
        user_name = row[2]  # User name (Story 4.8 - AC#1)

        # Story 4.7: Compute can_download from file_path and file_deleted_at (AC#4, AC#5)
        # File is available for download only if file_path exists and file_deleted_at is NULL
        can_download = bool(upload.file_path and upload.file_deleted_at is None)

        uploads.append(
            UploadListItem(
                id=upload.id,
                filename=upload.file_name,  # Model uses file_name
                status=upload.status,
                mode=upload.mode,
                rows_total=upload.rows_total,
                rows_processed=upload.rows_processed,
                rows_rejected=upload.rows_rejected,
                quality_score=upload.quality_score,
                processing_time_ms=upload.processing_time_ms,
                created_at=upload.uploaded_at,  # Model uses uploaded_at
                location_id=upload.location_id,
                location_name=location_name,
                data_date_min=upload.data_date_min,
                data_date_max=upload.data_date_max,
                # Story 4.7: CSV File Retention fields (AC#4, AC#5)
                can_download=can_download,
                file_deleted_at=upload.file_deleted_at,
                # Story 4.8: User info (AC#1)
                uploaded_by=user_name,
                uploaded_by_id=str(upload.user_id) if upload.user_id else None,
                # Story 4-10: Chilean POS Detection Badge (AC#3)
                detected_pos_system=upload.detected_pos_system,
            )
        )

    response_data = UploadListResponse(
        uploads=uploads,
        total=total,
        page=page,
        page_size=page_size,
    )

    return UploadListResponseWrapped(
        status="success",
        data=response_data,
        message=None,
    ).model_dump()


# =============================================================================
# Upload Detail Endpoint (Story 4.8 - AC#3, AC#4, AC#6)
# =============================================================================


@router.get(
    "/uploads/{upload_id}",
    response_model=dict[str, Any],
    status_code=status.HTTP_200_OK,
)
async def get_upload_detail(
    upload_id: int,
    *,
    session: SessionDep,
    current_user: CurrentUser,
) -> dict[str, Any]:
    """
    Get detailed information about a specific upload.

    Story 4.8 - AC#3: Upload Details View
    Story 4.8 - AC#4: Error Details for Failed Uploads
    Story 4.8 - AC#6: Data Lineage Display

    ## Parameters:
    - upload_id: ID of the upload to get details for

    ## Returns:
    - UploadDetailResponse with full upload record and computed fields

    ## Errors:
    - 403: User doesn't have access to this upload
    - 404: Upload not found
    """
    from sqlalchemy import func

    from app.models import Location, Transaction, User, UserCompany
    from app.schemas.data import (
        DataLineage,
        UploadDetailResponse,
        UploadDetailResponseWrapped,
        ValidationSummary,
    )

    # Set tenant context for RLS
    await set_tenant_context(session, current_user.tenant_id)

    # Get upload with location and user info first
    result = await session.execute(
        select(
            Upload,
            Location.name.label("location_name"),
            User.full_name.label("user_name"),
        )
        .outerjoin(Location, Upload.location_id == Location.id)
        .outerjoin(User, Upload.user_id == User.id)
        .where(Upload.id == upload_id)
    )
    row = result.first()

    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Carga no encontrada",
        )

    upload = row[0]
    location_name = row[1]
    user_name = row[2]

    # Verify user has access to the upload's company (multi-company support)
    result = await session.execute(
        select(UserCompany).where(
            UserCompany.user_id == current_user.id,
            UserCompany.company_id == upload.company_id,
        )
    )
    user_company_record = result.scalars().first()

    if not user_company_record:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tiene acceso a esta carga",
        )

    # Get mapping template info if used (AC#3)
    mapping_template_name = None
    if upload.mapping_template_id:
        template = await session.get(MappingTemplate, upload.mapping_template_id)
        if template:
            mapping_template_name = template.name

    # Compute can_download (Story 4.7)
    can_download = bool(upload.file_path and upload.file_deleted_at is None)

    # Get transaction count and affected periods for data lineage (AC#6)
    tx_count_result = await session.execute(
        select(func.count(Transaction.id)).where(Transaction.upload_id == upload_id)
    )
    transaction_count = tx_count_result.scalar() or 0

    # Get affected periods (distinct YYYY-MM from transactions)
    periods_result = await session.execute(
        select(func.to_char(Transaction.transaction_dt, "YYYY-MM").label("period"))
        .where(Transaction.upload_id == upload_id)
        .distinct()
        .order_by(func.to_char(Transaction.transaction_dt, "YYYY-MM"))
    )
    affected_periods = [p[0] for p in periods_result.all() if p[0]]

    # Determine aggregation status (AC#6)
    aggregation_status = "pending"
    if upload.aggregated_at:
        aggregation_status = "completed"
    elif upload.status == "FAILED":
        aggregation_status = "failed"

    # Build validation summary (AC#3)
    validation_summary = ValidationSummary(
        valid_rows=upload.rows_processed or 0,
        rejected_rows=upload.rows_rejected or 0,
        warning_rows=0,  # Not tracked currently
    )

    # Build data lineage (AC#6)
    data_lineage = DataLineage(
        transactions_count=transaction_count,
        aggregation_status=aggregation_status,
        affected_periods=affected_periods,
    )

    # Get file size if file still exists
    file_size_bytes = None
    if upload.file_path and can_download:
        try:
            import os

            if os.path.exists(upload.file_path):
                file_size_bytes = os.path.getsize(upload.file_path)
        except Exception:
            pass

    # Build response
    response_data = UploadDetailResponse(
        id=upload.id,
        filename=upload.file_name,
        file_size_bytes=file_size_bytes,
        status=upload.status,
        mode=upload.mode,
        rows_total=upload.rows_total,
        rows_processed=upload.rows_processed,
        rows_rejected=upload.rows_rejected,
        quality_score=upload.quality_score,
        processing_time_ms=upload.processing_time_ms,
        created_at=upload.uploaded_at,
        completed_at=upload.completed_at,
        location_id=upload.location_id,
        location_name=location_name,
        uploaded_by=user_name,
        uploaded_by_id=str(upload.user_id) if upload.user_id else None,
        data_date_min=upload.data_date_min,
        data_date_max=upload.data_date_max,
        mapping_template_id=upload.mapping_template_id,
        mapping_template_name=mapping_template_name,
        mapping_config=upload.mapping_config,
        format_config=upload.format_config,
        validation_summary=validation_summary,
        error_type=upload.error_type if hasattr(upload, "error_type") else None,
        error_message=upload.error_log if isinstance(upload.error_log, str) else None,
        error_log=[upload.error_log]
        if upload.error_log and not isinstance(upload.error_log, str)
        else None,
        can_download=can_download,
        file_deleted_at=upload.file_deleted_at,
        data_lineage=data_lineage,
        # Story 4-10: Chilean POS Detection Badge (AC#3)
        detected_pos_system=upload.detected_pos_system,
    )

    return UploadDetailResponseWrapped(
        status="success",
        data=response_data,
        message=None,
    ).model_dump()


# =============================================================================
# CSV File Download Endpoint (Story 4.7 - AC#4)
# =============================================================================


@router.get(
    "/uploads/{upload_id}/download",
    status_code=status.HTTP_200_OK,
)
async def download_upload_csv(
    upload_id: int,
    *,
    session: SessionDep,
    current_user: CurrentUser,
):
    """
    Download the original CSV file for an upload.

    Story 4.7 - AC#4: Download Blocking

    ## Business Logic:
    1. Verify user has access to this upload's company
    2. Check if file is still available (within 15-day retention)
    3. Return file download or 404 with friendly message

    ## Parameters:
    - upload_id: ID of the upload to download

    ## Returns:
    - CSV file download (Content-Disposition: attachment)

    ## Errors:
    - 403: User doesn't have access to this upload
    - 404: Upload not found OR file has been deleted (AC#4)
    """
    import os

    from fastapi.responses import FileResponse

    from app.models import UserCompany

    # Set tenant context for RLS
    await set_tenant_context(session, current_user.tenant_id)

    # Get upload record
    upload = await session.get(Upload, upload_id)

    if not upload:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Carga no encontrada",
        )

    # Verify user has access to this upload's company
    result = await session.execute(
        select(UserCompany).where(
            UserCompany.user_id == current_user.id,
            UserCompany.company_id == upload.company_id,
        )
    )
    user_company = result.scalars().first()

    if not user_company:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tiene acceso a esta carga",
        )

    # Story 4.7 - AC#4: Check if file has been deleted
    # Return 404 with friendly message if file_deleted_at IS NOT NULL OR file_path IS NULL
    if upload.file_deleted_at is not None or upload.file_path is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=(
                "Archivo eliminado. Los archivos CSV se eliminan automáticamente "
                f"después de {settings.CSV_RETENTION_DAYS} días por cumplimiento "
                "con la Ley 19.628 de Protección de Datos."
            ),
        )

    # Verify file exists on disk
    if not os.path.exists(upload.file_path):
        # File is missing but database says it should exist - log warning
        logger.warning(
            f"CSV file missing from disk but not marked as deleted: "
            f"upload_id={upload_id}, file_path={upload.file_path}"
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=(
                "Archivo no disponible. El archivo CSV no se encuentra en el servidor. "
                "Por favor contacte soporte si necesita recuperar estos datos."
            ),
        )

    # Return file download
    return FileResponse(
        path=upload.file_path,
        filename=upload.file_name,
        media_type="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="{upload.file_name}"',
        },
    )


# =============================================================================
# Upload Deletion Endpoints (Revert an upload by deleting its transactions)
# =============================================================================


@router.get(
    "/uploads/{upload_id}/deletion-preview",
    response_model=dict[str, Any],
    status_code=status.HTTP_200_OK,
)
async def preview_upload_deletion(
    upload_id: int,
    *,
    session: SessionDep,
    current_user: CurrentUser,
) -> dict[str, Any]:
    """
    Preview the impact of deleting transactions from a specific upload.

    Returns transaction count and revenue total that will be deleted.
    User can then confirm deletion with DELETE /uploads/{upload_id}.

    ## Parameters:
    - upload_id: ID of the upload to preview deletion for

    ## Returns:
    - UploadDeletionPreviewResponse with transaction count, revenue, etc.

    ## Errors:
    - 403: User doesn't have access to this upload
    - 404: Upload not found
    """
    from sqlalchemy import func

    from app.models import Location, Transaction, UserCompany
    from app.schemas.data import (
        UploadDeletionPreviewResponse,
        UploadDeletionPreviewResponseWrapped,
    )

    # Set tenant context for RLS
    await set_tenant_context(session, current_user.tenant_id)

    # Get upload and verify ownership
    result = await session.execute(select(Upload).where(Upload.id == upload_id))
    upload = result.scalar_one_or_none()

    if not upload:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Carga no encontrada",
        )

    # Verify user has access to this upload's company
    result = await session.execute(
        select(UserCompany).where(
            UserCompany.user_id == current_user.id,
            UserCompany.company_id == upload.company_id,
        )
    )
    user_company = result.scalar_one_or_none()

    if not user_company:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes acceso a esta carga",
        )

    # Only allow deletion for owner/manager roles
    if user_company.role not in ["owner", "manager"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo propietarios y administradores pueden eliminar cargas",
        )

    # Get location name
    location_name = None
    if upload.location_id:
        result = await session.execute(
            select(Location.name).where(Location.id == upload.location_id)
        )
        location_name = result.scalar_one_or_none()

    # Count transactions and revenue that will be deleted
    result = await session.execute(
        select(
            func.count(Transaction.id).label("count"),
            func.coalesce(func.sum(Transaction.price_total), 0).label("revenue"),
        ).where(Transaction.upload_id == upload_id)
    )
    row = result.one()
    transaction_count = row.count or 0
    revenue_total = float(row.revenue) if row.revenue else 0.0

    # Format date range
    data_date_range = None
    if upload.data_date_min and upload.data_date_max:
        min_str = upload.data_date_min.strftime("%d/%m/%Y")
        max_str = upload.data_date_max.strftime("%d/%m/%Y")
        if min_str == max_str:
            data_date_range = min_str
        else:
            data_date_range = f"{min_str} - {max_str}"

    # Warning message
    if transaction_count > 0:
        warning_message = (
            f"Esta acción eliminará permanentemente {transaction_count:,} transacciones "
            f"con un total de ${revenue_total:,.0f} CLP cargadas desde '{upload.file_name}'. "
            "Esta operación no se puede deshacer."
        )
    else:
        warning_message = (
            f"No hay transacciones asociadas a esta carga ('{upload.file_name}'). "
            "Solo se eliminará el registro de la carga."
        )

    response = UploadDeletionPreviewResponse(
        upload_id=upload.id,
        filename=upload.file_name,
        location_name=location_name,
        status=upload.status.value
        if hasattr(upload.status, "value")
        else str(upload.status),
        transaction_count=transaction_count,
        revenue_total=revenue_total,
        data_date_range=data_date_range,
        uploaded_at=upload.uploaded_at,
        warning_message=warning_message,
    )

    return UploadDeletionPreviewResponseWrapped(
        status="success",
        data=response,
        message=None,
    ).model_dump()


@router.delete(
    "/uploads/{upload_id}",
    response_model=dict[str, Any],
    status_code=status.HTTP_200_OK,
)
async def delete_upload(
    upload_id: int,
    confirmation_text: str = Query(
        ..., description="Must be 'ELIMINAR' to confirm deletion"
    ),
    *,
    session: SessionDep,
    current_user: CurrentUser,
) -> dict[str, Any]:
    """
    Delete all transactions loaded by a specific upload.

    This allows users to "revert" an upload by removing all transactions
    that were created during that upload. The upload record itself is
    also marked as deleted.

    ## Parameters:
    - upload_id: ID of the upload to delete
    - confirmation_text: Query param - must be 'ELIMINAR' to confirm

    ## Returns:
    - UploadDeletionResultResponse with deletion counts

    ## Errors:
    - 400: Invalid confirmation text
    - 403: User doesn't have permission
    - 404: Upload not found
    """
    from sqlalchemy import text

    from app.models import UserCompany
    from app.schemas.data import (
        UploadDeletionResultResponse,
        UploadDeletionResultResponseWrapped,
    )

    # Set tenant context for RLS
    await set_tenant_context(session, current_user.tenant_id)

    # Verify confirmation text
    if confirmation_text.upper() != "ELIMINAR":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Para confirmar la eliminación, escriba 'ELIMINAR' exactamente",
        )

    # Get upload
    result = await session.execute(select(Upload).where(Upload.id == upload_id))
    upload = result.scalar_one_or_none()

    if not upload:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Carga no encontrada",
        )

    # Verify user has access and owner/manager role
    result = await session.execute(
        select(UserCompany).where(
            UserCompany.user_id == current_user.id,
            UserCompany.company_id == upload.company_id,
        )
    )
    user_company = result.scalar_one_or_none()

    if not user_company:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes acceso a esta carga",
        )

    if user_company.role not in ["owner", "manager"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo propietarios y administradores pueden eliminar cargas",
        )

    filename = upload.file_name

    # Delete all transactions with this upload_id
    # Using raw SQL for performance on potentially large datasets
    delete_result = await session.execute(
        text("DELETE FROM transaction WHERE upload_id = :upload_id"),
        {"upload_id": upload_id},
    )
    rows_deleted = delete_result.rowcount

    # Delete the upload record itself
    await session.execute(
        text("DELETE FROM uploads WHERE id = :upload_id"),
        {"upload_id": upload_id},
    )

    await session.commit()

    logger.info(
        f"Upload deletion completed: user={current_user.id}, upload_id={upload_id}, "
        f"filename={filename}, transactions_deleted={rows_deleted}"
    )

    response = UploadDeletionResultResponse(
        success=True,
        upload_id=upload_id,
        filename=filename,
        rows_deleted=rows_deleted,
        upload_removed=True,
        message=f"Se eliminaron {rows_deleted:,} transacciones y el registro de carga '{filename}'",
    )

    return UploadDeletionResultResponseWrapped(
        status="success",
        data=response,
        message=None,
    ).model_dump()
