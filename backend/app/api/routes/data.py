"""
Data upload and CSV processing endpoints.

Story 4.1 - Task 5: CSV preview (AC#5, AC#6)
Story 4.2 - Task 7: Column mapping analysis (AC#2, AC#7)
"""

import csv
import io
from datetime import datetime
from typing import Any

from fastapi import APIRouter, File, HTTPException, Request, UploadFile, status
from sqlmodel import select

from app.api.deps import CurrentUser, SessionDep, set_tenant_context
from app.core.rate_limit import limiter
from app.models import MappingTemplate
from app.schemas.data import (
    ColumnValidationRequest,
    ColumnValidationResponseWrapped,
    ColumnValidationResult,
    FormatDetectionResult,
    MappingTemplateCreate,
    MappingTemplateResponse,
    MappingTemplateResponseWrapped,
    UploadPreviewResponse,
    UploadPreviewResponseWrapped,
)
from app.services.column_mapper import ColumnMappingService
from app.services.column_validator import ColumnValidator
from app.services.format_detector import FormatDetector
from app.services.pos_detector import ChileanPOSDetector

router = APIRouter(prefix="/data", tags=["data"])

# Constants
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB in bytes
PREVIEW_ROWS = 10  # Number of rows to return in preview


@router.post(
    "/preview",
    response_model=UploadPreviewResponseWrapped,
    status_code=status.HTTP_200_OK,
)
@limiter.limit("10/hour")  # Task 5.6: Rate limiting (10 previews per hour per IP)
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
        # Read more rows for better analysis (up to 100)
        csv_file.seek(0)  # Reset to beginning
        csv_reader = csv.DictReader(csv_file)
        sample_rows = []
        for i, row in enumerate(csv_reader):
            if i >= 100:
                break
            sample_rows.append({k: str(v) for k, v in row.items()})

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

        # AC#5: Return enhanced preview response with analysis
        preview_data = UploadPreviewResponse(
            columns=columns,
            preview_rows=preview_rows,
            row_count=total_row_count,
            file_size_mb=round(file_size_mb, 2),
            # Story 4.2 additions
            mapping_suggestions=mapping_suggestions,
            format_detection=format_detection,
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
@limiter.limit("30/minute")  # More frequent than preview since used during mapping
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

    user_company = await session.exec(
        select(UserCompany).where(
            UserCompany.user_id == current_user.id,
        )
    )
    user_company_record = user_company.first()

    if not user_company_record:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tiene acceso a ninguna empresa",
        )

    company_id = user_company_record.company_id

    # Check if template name already exists for this company
    existing_template = await session.exec(
        select(MappingTemplate).where(
            MappingTemplate.company_id == company_id,
            MappingTemplate.name == template_data.name,
        )
    )
    if existing_template.first():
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
        other_defaults = await session.exec(
            select(MappingTemplate).where(
                MappingTemplate.company_id == company_id,
                MappingTemplate.location_id == template_data.location_id,
                MappingTemplate.is_default == True,  # noqa: E712
            )
        )
        for other_template in other_defaults:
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
