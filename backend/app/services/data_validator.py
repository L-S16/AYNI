"""
Data Validation Service

Story 4.4 - Comprehensive CSV Validation Before Processing
Validates CSV data against mapping configuration and returns detailed error reports.
"""

import csv
import io
from collections import defaultdict
from typing import Any

import pandas as pd
from sqlalchemy.orm import Session

# NOTE: Transaction model will be created in Story 4.5
# Temporarily comment out to allow Story 4.4 to compile
# from app.models.transaction import Transaction
from app.schemas.data import (
    SystemColumn,
    UploadMode,
    ValidationError,
    ValidationResult,
)
from app.services.format_detector import FormatDetector


class DataValidator:
    """
    Comprehensive CSV data validator.
    Story 4.4 - Task 1 (AC#1, #7, #9)
    """

    def __init__(self):
        self.format_detector = FormatDetector()

        # Spanish error messages (Story 4.4 - AC#2)
        self.ERROR_MESSAGES = {
            "invalid_date": "Fecha inválida: verifique formato DD/MM/YYYY",
            "invalid_number": "Número inválido: use formato chileno (1.234,56)",
            "missing_required": "Campo requerido está vacío",
            "duplicate": "ID de transacción duplicado encontrado",
            "range_error": "Valor fuera de rango permitido",
            "negative_quantity": "Cantidad no puede ser negativa",
            "negative_price": "Precio no puede ser negativo",
            "future_date": "Fecha no puede ser en el futuro",
            "ancient_date": "Fecha muy antigua (antes de 1900)",
            "invalid_format": "Formato no coincide con lo esperado",
        }

        # Spanish suggested fixes (Story 4.4 - AC#2, AC#4)
        self.SUGGESTED_FIXES = {
            "invalid_date": "Verifique que el día, mes y año sean válidos",
            "invalid_number": "Use punto para miles (1.234) y coma para decimales (,56)",
            "missing_required": "Agregue el valor requerido en esta columna",
            "duplicate": "Elimine la fila duplicada o use ID único",
            "range_error": "Corrija el valor para estar dentro del rango válido",
            "negative_quantity": "Cambie la cantidad a un valor positivo",
            "negative_price": "Cambie el precio a un valor positivo o cero",
            "future_date": "Use la fecha actual o una fecha pasada",
            "ancient_date": "Verifique que el año sea correcto (YYYY)",
            "invalid_format": "Ajuste el formato según el ejemplo mostrado",
        }

        # Required columns (Story 4.4 - AC#7)
        self.REQUIRED_COLUMNS = [
            SystemColumn.IN_DT,
            SystemColumn.IN_TRANS_ID,
            SystemColumn.IN_PRODUCT_ID,
            SystemColumn.IN_QUANTITY,
            SystemColumn.IN_PRICE_TOTAL,
        ]

    def validate_csv(
        self,
        file_path: str,
        mapping_config: dict[str, str],
        format_config: dict[str, Any],
        location_id: int,
        company_id: int,
        mode: UploadMode,
        db: Session | None = None,
    ) -> ValidationResult:
        """
        Validate CSV file against mapping configuration.
        Story 4.4 - Task 1.2 (AC#1, #7, #9)

        Args:
            file_path: Path to CSV file
            mapping_config: Column mappings {csv_column -> system_column}
            format_config: Format settings (number_format, date_format)
            location_id: Location ID for this upload
            company_id: Company ID for RLS context
            mode: Upload mode (replace or append)
            db: Database session for Append mode duplicate check

        Returns:
            ValidationResult with errors and warnings
        """
        errors: list[ValidationError] = []
        warnings: list[ValidationError] = []

        try:
            # Read CSV file in chunks for memory efficiency (Story 4.4 - AC#8)
            # For MVP, read entire file (< 1M rows validated in <2min per AC#8)
            df = pd.read_csv(file_path, dtype=str, keep_default_na=False)

            total_rows = len(df)
            valid_rows = total_rows  # Start optimistic, decrease on errors

            # Step 1: Validate required columns are mapped (AC#1)
            required_errors = self._validate_required_columns(mapping_config)
            if required_errors:
                errors.extend(required_errors)
                return ValidationResult(
                    is_valid=False,
                    total_rows=total_rows,
                    valid_rows=0,
                    error_count=len(errors),
                    warning_count=0,
                    errors=errors,
                    warnings=[],
                )

            # Step 2: Validate row count limit (AC#1)
            if total_rows > 1_000_000:
                errors.append(
                    ValidationError(
                        row_number=1,
                        column="general",
                        value=str(total_rows),
                        error_type="range_error",
                        message=f"Archivo supera límite de 1M filas (tiene {total_rows:,} filas)",
                        suggested_fix="Divida el archivo en partes más pequeñas",
                    )
                )
                return ValidationResult(
                    is_valid=False,
                    total_rows=total_rows,
                    valid_rows=0,
                    error_count=1,
                    warning_count=0,
                    errors=errors,
                    warnings=[],
                )

            # Step 3: Validate required fields are non-null (AC#7)
            required_field_errors = self._validate_required_fields(df, mapping_config)
            errors.extend(required_field_errors)
            valid_rows -= len(required_field_errors)

            # Step 4: Validate date formats (AC#7)
            date_errors = self._validate_date_formats(
                df, mapping_config, format_config.get("date_format", "DD/MM/YYYY")
            )
            errors.extend(date_errors)
            valid_rows -= len(date_errors)

            # Step 5: Validate number formats (AC#7)
            number_errors = self._validate_number_formats(
                df, mapping_config, format_config.get("number_format", "chilean")
            )
            errors.extend(number_errors)
            valid_rows -= len(number_errors)

            # Step 6: Validate range constraints (AC#7)
            range_errors = self._validate_ranges(df, mapping_config)
            errors.extend(range_errors)
            valid_rows -= len(range_errors)

            # Step 7: Check for duplicate transaction IDs within file (AC#1, #7)
            duplicate_errors = self._check_duplicates_in_file(df, mapping_config)
            errors.extend(duplicate_errors)
            valid_rows -= len(duplicate_errors)

            # Step 8: For Append mode, check duplicates against database (AC#10)
            if mode == UploadMode.APPEND and db is not None:
                db_duplicate_errors = self._check_duplicates_against_database(
                    df, mapping_config, location_id, company_id, db
                )
                errors.extend(db_duplicate_errors)
                # Don't decrease valid_rows again (duplicates already counted)

            # Ensure valid_rows doesn't go negative
            valid_rows = max(0, valid_rows)

            # Return validation result (AC#9)
            is_valid = len(errors) == 0
            return ValidationResult(
                is_valid=is_valid,
                total_rows=total_rows,
                valid_rows=valid_rows,
                error_count=len(errors),
                warning_count=len(warnings),
                errors=errors,
                warnings=warnings,
            )

        except Exception as e:
            # If CSV cannot be read at all, return error
            return ValidationResult(
                is_valid=False,
                total_rows=0,
                valid_rows=0,
                error_count=1,
                warning_count=0,
                errors=[
                    ValidationError(
                        row_number=1,
                        column="general",
                        value="",
                        error_type="format_error",
                        message=f"Error leyendo archivo CSV: {str(e)}",
                        suggested_fix="Verifique que el archivo sea un CSV válido",
                    )
                ],
                warnings=[],
            )

    def _validate_required_columns(
        self, mapping_config: dict[str, str]
    ) -> list[ValidationError]:
        """
        Validate that all required columns are mapped.
        Story 4.4 - Task 1.3 (AC#1, #7)
        """
        errors = []
        mapped_system_columns = set(mapping_config.values())

        for required_col in self.REQUIRED_COLUMNS:
            if required_col.value not in mapped_system_columns:
                errors.append(
                    ValidationError(
                        row_number=1,
                        column=required_col.value,
                        value="",
                        error_type="missing_required",
                        message=f"Columna requerida '{required_col.value}' no está mapeada",
                        suggested_fix=f"Mapee una columna CSV a '{required_col.value}'",
                    )
                )

        return errors

    def _validate_required_fields(
        self, df: pd.DataFrame, mapping_config: dict[str, str]
    ) -> list[ValidationError]:
        """
        Validate that required fields have non-null values.
        Story 4.4 - Task 1.3 (AC#7)
        """
        errors = []
        # Create reverse mapping: system_column -> csv_column
        reverse_mapping = {v: k for k, v in mapping_config.items()}

        for required_col in self.REQUIRED_COLUMNS:
            csv_col = reverse_mapping.get(required_col.value)
            if not csv_col or csv_col not in df.columns:
                continue

            # Find rows with empty values
            empty_mask = df[csv_col].str.strip() == ""
            empty_rows = df[empty_mask].index + 2  # +2 for 1-indexed and header

            for row_num in empty_rows:
                errors.append(
                    ValidationError(
                        row_number=int(row_num),
                        column=csv_col,
                        value="",
                        error_type="missing_required",
                        message=self.ERROR_MESSAGES["missing_required"],
                        suggested_fix=self.SUGGESTED_FIXES["missing_required"],
                    )
                )
                # Limit error reporting to first 100 errors per column
                if len(errors) >= 100:
                    break

        return errors

    def _validate_date_formats(
        self, df: pd.DataFrame, mapping_config: dict[str, str], date_format: str
    ) -> list[ValidationError]:
        """
        Validate date parsing using detected format.
        Story 4.4 - Task 1.4 (AC#7)
        """
        errors = []
        reverse_mapping = {v: k for k, v in mapping_config.items()}

        # Find date column
        date_col_csv = reverse_mapping.get(SystemColumn.IN_DT.value)
        if not date_col_csv or date_col_csv not in df.columns:
            return errors

        # Validate each date
        for idx, value in enumerate(df[date_col_csv], start=2):  # +2 for row number
            if not value or value.strip() == "":
                continue  # Already caught by required field validation

            try:
                parsed_date = self.format_detector.parse_date(value, date_format)

                # Additional range validation (AC#7)
                if parsed_date.year < 1900:
                    errors.append(
                        ValidationError(
                            row_number=idx,
                            column=date_col_csv,
                            value=value,
                            error_type="ancient_date",
                            message=self.ERROR_MESSAGES["ancient_date"],
                            suggested_fix=self.SUGGESTED_FIXES["ancient_date"],
                        )
                    )
                elif parsed_date.year > 2099:
                    errors.append(
                        ValidationError(
                            row_number=idx,
                            column=date_col_csv,
                            value=value,
                            error_type="future_date",
                            message=self.ERROR_MESSAGES["future_date"],
                            suggested_fix=self.SUGGESTED_FIXES["future_date"],
                        )
                    )
            except ValueError:
                errors.append(
                    ValidationError(
                        row_number=idx,
                        column=date_col_csv,
                        value=value,
                        error_type="invalid_date",
                        message=self.ERROR_MESSAGES["invalid_date"],
                        suggested_fix=self.SUGGESTED_FIXES["invalid_date"],
                    )
                )

            # Limit error reporting
            if len(errors) >= 100:
                break

        return errors

    def _validate_number_formats(
        self, df: pd.DataFrame, mapping_config: dict[str, str], number_format: str
    ) -> list[ValidationError]:
        """
        Validate number parsing using detected format.
        Story 4.4 - Task 1.5 (AC#7)
        """
        errors = []
        reverse_mapping = {v: k for k, v in mapping_config.items()}

        # Find numeric columns (quantity, price_total, etc.)
        numeric_system_cols = [
            SystemColumn.IN_QUANTITY.value,
            SystemColumn.IN_PRICE_TOTAL.value,
            SystemColumn.IN_COST_TOTAL.value,
            SystemColumn.IN_PRICE_UNIT.value,
        ]

        for system_col in numeric_system_cols:
            csv_col = reverse_mapping.get(system_col)
            if not csv_col or csv_col not in df.columns:
                continue

            # Validate each number
            for idx, value in enumerate(df[csv_col], start=2):
                if not value or value.strip() == "":
                    # Required fields already validated, optional fields are warnings
                    continue

                try:
                    if number_format == "chilean":
                        _ = self.format_detector.parse_chilean_number(value)
                    else:
                        _ = self.format_detector.parse_us_number(value)
                except ValueError:
                    errors.append(
                        ValidationError(
                            row_number=idx,
                            column=csv_col,
                            value=value,
                            error_type="invalid_number",
                            message=self.ERROR_MESSAGES["invalid_number"],
                            suggested_fix=self.SUGGESTED_FIXES["invalid_number"],
                        )
                    )

                # Limit error reporting
                if len(errors) >= 100:
                    break

            if len(errors) >= 100:
                break

        return errors

    def _validate_ranges(
        self, df: pd.DataFrame, mapping_config: dict[str, str]
    ) -> list[ValidationError]:
        """
        Validate range constraints: quantity > 0, price >= 0.
        Story 4.4 - Task 1.7 (AC#7)
        """
        errors = []
        reverse_mapping = {v: k for k, v in mapping_config.items()}

        # Validate quantity > 0
        quantity_col = reverse_mapping.get(SystemColumn.IN_QUANTITY.value)
        if quantity_col and quantity_col in df.columns:
            for idx, value in enumerate(df[quantity_col], start=2):
                if not value or value.strip() == "":
                    continue

                try:
                    # Try parsing as number (Chilean or US format)
                    try:
                        num_value = float(
                            value.replace(".", "").replace(",", ".")
                        )  # Chilean
                    except ValueError:
                        num_value = float(value.replace(",", ""))  # US

                    if num_value <= 0:
                        errors.append(
                            ValidationError(
                                row_number=idx,
                                column=quantity_col,
                                value=value,
                                error_type="negative_quantity",
                                message=self.ERROR_MESSAGES["negative_quantity"],
                                suggested_fix=self.SUGGESTED_FIXES["negative_quantity"],
                            )
                        )
                except (ValueError, AttributeError):
                    pass  # Already caught by number format validation

                if len(errors) >= 100:
                    break

        # Validate price >= 0
        price_col = reverse_mapping.get(SystemColumn.IN_PRICE_TOTAL.value)
        if price_col and price_col in df.columns:
            for idx, value in enumerate(df[price_col], start=2):
                if not value or value.strip() == "":
                    continue

                try:
                    # Try parsing as number
                    try:
                        num_value = float(value.replace(".", "").replace(",", "."))
                    except ValueError:
                        num_value = float(value.replace(",", ""))

                    if num_value < 0:
                        errors.append(
                            ValidationError(
                                row_number=idx,
                                column=price_col,
                                value=value,
                                error_type="negative_price",
                                message=self.ERROR_MESSAGES["negative_price"],
                                suggested_fix=self.SUGGESTED_FIXES["negative_price"],
                            )
                        )
                except (ValueError, AttributeError):
                    pass  # Already caught by number format validation

                if len(errors) >= 100:
                    break

        return errors

    def _check_duplicates_in_file(
        self, df: pd.DataFrame, mapping_config: dict[str, str]
    ) -> list[ValidationError]:
        """
        Check for duplicate transaction_id + transaction_dt within CSV file.
        Story 4.4 - Task 1.6 (AC#1, #7)
        """
        errors = []
        reverse_mapping = {v: k for k, v in mapping_config.items()}

        trans_id_col = reverse_mapping.get(SystemColumn.IN_TRANS_ID.value)
        trans_dt_col = reverse_mapping.get(SystemColumn.IN_DT.value)

        if not trans_id_col or not trans_dt_col:
            return errors

        if trans_id_col not in df.columns or trans_dt_col not in df.columns:
            return errors

        # Create composite key
        df["_composite_key"] = df[trans_id_col] + "|" + df[trans_dt_col]

        # Find duplicates
        duplicate_mask = df.duplicated(subset=["_composite_key"], keep=False)
        duplicate_df = df[duplicate_mask]

        if len(duplicate_df) > 0:
            # Group by composite key to find all rows with same ID
            grouped = duplicate_df.groupby("_composite_key")

            for _, group in grouped:
                trans_id = group[trans_id_col].iloc[0]
                row_numbers = (group.index + 2).tolist()  # +2 for 1-indexed + header

                # Report error for each duplicate row
                for row_num in row_numbers:
                    errors.append(
                        ValidationError(
                            row_number=int(row_num),
                            column=trans_id_col,
                            value=trans_id,
                            error_type="duplicate",
                            message=f"ID de transacción duplicado: '{trans_id}' (filas {', '.join(map(str, row_numbers))})",
                            suggested_fix=self.SUGGESTED_FIXES["duplicate"],
                        )
                    )

                # Limit error reporting
                if len(errors) >= 100:
                    break

        return errors

    def _check_duplicates_against_database(
        self,
        df: pd.DataFrame,
        mapping_config: dict[str, str],
        location_id: int,
        company_id: int,
        db: Session,
    ) -> list[ValidationError]:
        """
        Check for duplicate transaction IDs against existing database records.
        Story 4.4 - Task 3 (AC#10)

        Args:
            df: DataFrame with CSV data
            mapping_config: Column mappings
            location_id: Location ID for this upload
            company_id: Company ID for RLS context
            db: Database session

        Returns:
            List of validation errors for duplicates

        NOTE: This method requires Transaction model from Story 4.5.
        For Story 4.4, return empty list (database check will be enabled in 4.5)
        """
        errors = []

        # TODO: Story 4.5 - Enable database duplicate check once Transaction model exists
        # Temporarily disabled to allow Story 4.4 to compile without Transaction model
        return errors

        # # Original implementation (will be uncommented in Story 4.5):
        # reverse_mapping = {v: k for k, v in mapping_config.items()}
        #
        # trans_id_col = reverse_mapping.get(SystemColumn.IN_TRANS_ID.value)
        # if not trans_id_col or trans_id_col not in df.columns:
        #     return errors
        #
        # # Get all transaction IDs from CSV
        # csv_transaction_ids = df[trans_id_col].unique().tolist()
        #
        # # Query database for existing transaction IDs (with RLS context)
        # # RLS context should already be set by the endpoint via CurrentUser dependency
        # existing_transactions = (
        #     db.query(Transaction.transaction_id)
        #     .filter(
        #         Transaction.company_id == company_id,
        #         Transaction.location_id == location_id,
        #         Transaction.transaction_id.in_(csv_transaction_ids),
        #     )
        #     .all()
        # )
        #
        # existing_ids = {t.transaction_id for t in existing_transactions}
        #
        # if len(existing_ids) > 0:
        #     # Find rows with duplicate IDs
        #     duplicate_mask = df[trans_id_col].isin(existing_ids)
        #     duplicate_rows = df[duplicate_mask]
        #
        #     # Report error for first 10 duplicates (AC#10)
        #     count = 0
        #     for idx, row in duplicate_rows.iterrows():
        #         trans_id = row[trans_id_col]
        #         row_num = idx + 2  # +2 for 1-indexed + header
        #
        #         errors.append(
        #             ValidationError(
        #                 row_number=int(row_num),
        #                 column=trans_id_col,
        #                 value=trans_id,
        #                 error_type="duplicate",
        #                 message=f"Transacción '{trans_id}' ya existe en base de datos",
        #                 suggested_fix="Use modo Reemplazar o elimine duplicados del archivo",
        #             )
        #         )
        #
        #         count += 1
        #         if count >= 10:  # Limit to 10 as per AC#10
        #             break
        #
        #     # Add summary error if more than 10
        #     if len(duplicate_rows) > 10:
        #         errors.append(
        #             ValidationError(
        #                 row_number=1,
        #                 column=trans_id_col,
        #                 value="",
        #                 error_type="duplicate",
        #                 message=f"Encontradas {len(duplicate_rows)} transacciones que ya existen. Use modo Reemplazar para sobrescribir.",
        #                 suggested_fix="Cambie a modo 'Reemplazar' o descargue la lista completa de duplicados",
        #             )
        #         )
        #
        # return errors

    def generate_rejected_rows_csv(
        self,
        original_file_path: str,
        validation_result: ValidationResult,
    ) -> str:
        """
        Generate rejected rows CSV with error_reason and suggested_fix columns.
        Story 4.4 - Task 6 (AC#3, #4)

        Args:
            original_file_path: Path to original CSV file
            validation_result: Validation result with errors

        Returns:
            CSV string with rejected rows
        """
        # Read original CSV
        with open(original_file_path, encoding="utf-8") as f:
            reader = csv.DictReader(f)
            all_rows = list(reader)
            fieldnames = reader.fieldnames or []

        # Create error lookup by row number
        error_lookup: dict[int, list[ValidationError]] = defaultdict(list)
        for error in validation_result.errors:
            error_lookup[error.row_number].append(error)

        # Build rejected rows
        rejected_rows = []
        for error in validation_result.errors:
            row_idx = error.row_number - 2  # Convert to 0-indexed data row
            if 0 <= row_idx < len(all_rows):
                row = all_rows[row_idx].copy()

                # Append error columns (AC#4)
                row["error_reason"] = error.message
                row["suggested_fix"] = error.suggested_fix or ""

                rejected_rows.append(row)

        # Write to CSV string
        output = io.StringIO()
        if rejected_rows:
            fieldnames_with_errors = list(fieldnames) + [
                "error_reason",
                "suggested_fix",
            ]
            writer = csv.DictWriter(output, fieldnames=fieldnames_with_errors)
            writer.writeheader()
            writer.writerows(rejected_rows)

        return output.getvalue()
