"""
Data upload and CSV processing endpoints.

Story 4.1 - Task 5: CSV preview (AC#5, AC#6)
Story 4.2 - Task 7: Column mapping analysis (AC#2, AC#7)
Story 4.4 - Task 2: CSV validation (AC#9)
"""

import csv
import io
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile, status
from sqlmodel import select

from app.api.deps import CurrentUser, SessionDep, set_tenant_context
from app.core.rate_limit import limiter
from app.models import MappingTemplate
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
    UploadMode,
    UploadPreviewResponse,
    UploadPreviewResponseWrapped,
    ValidationResultWrapped,
)
from app.services.column_mapper import ColumnMappingService
from app.services.column_validator import ColumnValidator
from app.services.data_validator import DataValidator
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


@router.post(
    "/detect-format",
    response_model=FormatDetectionResponseWrapped,
    status_code=status.HTTP_200_OK,
)
@limiter.limit("10/hour")  # Story 4.3 - Task 6.5: Rate limiting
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
    "/validate",
    response_model=ValidationResultWrapped,
    status_code=status.HTTP_200_OK,
)
@limiter.limit("5/hour")  # Story 4.4 - Task 2.4: Rate limiting (5 validations per hour)
async def validate_csv(
    request: Request,  # Required for rate limiting  # noqa: ARG001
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

    ## Returns:
    - ValidationResult with is_valid, errors[], warnings[]

    ## Errors:
    - 400: Invalid file type, file too large, invalid mapping/format config
    - 403: User doesn't have access to specified location
    """
    # Story 4.4 - Task 2.5: Set tenant context for RLS
    await set_tenant_context(session, current_user.tenant_id)

    # Get user's company_id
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

        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Error al validar el archivo: {str(e)}",
        )
