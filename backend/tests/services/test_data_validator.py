"""
Tests for DataValidator service.

Story 4.4 - CSV Validation Before Processing
Tests AC#1 (Required column validation), AC#2 (Spanish error messages),
AC#7 (Date/Number validation), AC#8 (Performance), AC#9 (ValidationResult)
"""

import csv
import os
import tempfile

import pytest

from app.schemas.data import SystemColumn, UploadMode, ValidationResult
from app.services.data_validator import DataValidator


class TestDataValidator:
    """Unit tests for DataValidator service."""

    @pytest.fixture
    def validator(self) -> DataValidator:
        """Create a DataValidator instance."""
        return DataValidator()

    @pytest.fixture
    def valid_mapping_config(self) -> dict[str, str]:
        """Create a valid mapping configuration with all required columns."""
        return {
            "fecha": SystemColumn.IN_DT.value,
            "id_trans": SystemColumn.IN_TRANS_ID.value,
            "producto": SystemColumn.IN_PRODUCT_ID.value,
            "cantidad": SystemColumn.IN_QUANTITY.value,
            "total": SystemColumn.IN_PRICE_TOTAL.value,
        }

    @pytest.fixture
    def format_config_chilean(self) -> dict[str, str]:
        """Create Chilean format configuration."""
        return {
            "number_format": "chilean",
            "date_format": "DD/MM/YYYY",
        }

    @pytest.fixture
    def format_config_us(self) -> dict[str, str]:
        """Create US format configuration."""
        return {
            "number_format": "us",
            "date_format": "YYYY-MM-DD",
        }

    def _create_csv_file(
        self, rows: list[dict], fieldnames: list[str] | None = None
    ) -> str:
        """Helper to create a temporary CSV file."""
        fd, path = tempfile.mkstemp(suffix=".csv")
        if fieldnames is None and rows:
            fieldnames = list(rows[0].keys())

        with os.fdopen(fd, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames or [])
            writer.writeheader()
            writer.writerows(rows)

        return path

    # =========================================================================
    # Test AC#1: Required Column Validation
    # =========================================================================

    def test_validate_required_columns_all_present(
        self, validator: DataValidator, valid_mapping_config: dict
    ):
        """Test that validation passes when all required columns are mapped."""
        errors = validator._validate_required_columns(valid_mapping_config)
        assert len(errors) == 0

    def test_validate_required_columns_missing_date(self, validator: DataValidator):
        """Test that missing date column is detected."""
        mapping_config = {
            "id_trans": SystemColumn.IN_TRANS_ID.value,
            "producto": SystemColumn.IN_PRODUCT_ID.value,
            "cantidad": SystemColumn.IN_QUANTITY.value,
            "total": SystemColumn.IN_PRICE_TOTAL.value,
            # Missing IN_DT
        }
        errors = validator._validate_required_columns(mapping_config)
        assert len(errors) == 1
        assert errors[0].column == SystemColumn.IN_DT.value
        assert errors[0].error_type == "missing_required"

    def test_validate_required_columns_all_missing(self, validator: DataValidator):
        """Test that all missing required columns are detected."""
        mapping_config = {}
        errors = validator._validate_required_columns(mapping_config)
        assert len(errors) == 5  # All 5 required columns missing

    # =========================================================================
    # Test AC#2: Spanish Error Messages
    # =========================================================================

    def test_error_messages_are_in_spanish(self, validator: DataValidator):
        """Test that error messages are in Spanish (AC#2)."""
        # Verify all error messages contain Spanish words
        spanish_words = [
            "fecha",
            "número",
            "campo",
            "valor",
            "puede",
            "inválida",
            "inválido",
            "duplicado",
            "vacío",
            "negativo",
            "negativa",
            "futuro",
            "antigua",
            "formato",
            "coincide",
            "esperado",
            "rango",
            "requerido",
        ]
        for error_type, message in validator.ERROR_MESSAGES.items():
            # Check for common Spanish words/patterns
            assert any(
                word in message.lower() for word in spanish_words
            ), f"Error message '{error_type}' should be in Spanish: {message}"

    def test_suggested_fixes_are_in_spanish(self, validator: DataValidator):
        """Test that suggested fixes are in Spanish (AC#2)."""
        for error_type, fix in validator.SUGGESTED_FIXES.items():
            # Check for common Spanish words/patterns
            assert any(
                word in fix.lower()
                for word in [
                    "verifique",
                    "use",
                    "agregue",
                    "elimine",
                    "corrija",
                    "cambie",
                    "ajuste",
                ]
            ), f"Suggested fix '{error_type}' should be in Spanish: {fix}"

    # =========================================================================
    # Test AC#7: Date Format Validation
    # =========================================================================

    def test_validate_date_formats_chilean_valid(
        self, validator: DataValidator, valid_mapping_config: dict
    ):
        """Test valid Chilean date format (DD/MM/YYYY) passes validation."""
        rows = [
            {
                "fecha": "15/01/2025",
                "id_trans": "T001",
                "producto": "P001",
                "cantidad": "5",
                "total": "1.234,56",
            },
            {
                "fecha": "31/12/2024",
                "id_trans": "T002",
                "producto": "P002",
                "cantidad": "10",
                "total": "2.500,00",
            },
        ]
        csv_path = self._create_csv_file(rows)
        try:
            result = validator.validate_csv(
                csv_path,
                valid_mapping_config,
                {"date_format": "DD/MM/YYYY", "number_format": "chilean"},
                location_id=1,
                company_id=1,
                mode=UploadMode.REPLACE,
            )
            # Should have no date-related errors
            date_errors = [
                e
                for e in result.errors
                if e.error_type in ["invalid_date", "ancient_date", "future_date"]
            ]
            assert len(date_errors) == 0
        finally:
            os.unlink(csv_path)

    def test_validate_date_formats_invalid_dates(
        self, validator: DataValidator, valid_mapping_config: dict
    ):
        """Test that invalid dates are detected."""
        rows = [
            {
                "fecha": "32/01/2025",
                "id_trans": "T001",
                "producto": "P001",
                "cantidad": "5",
                "total": "100",
            },
            {
                "fecha": "15/13/2024",
                "id_trans": "T002",
                "producto": "P002",
                "cantidad": "10",
                "total": "200",
            },
            {
                "fecha": "abc-def",
                "id_trans": "T003",
                "producto": "P003",
                "cantidad": "3",
                "total": "300",
            },
        ]
        csv_path = self._create_csv_file(rows)
        try:
            result = validator.validate_csv(
                csv_path,
                valid_mapping_config,
                {"date_format": "DD/MM/YYYY", "number_format": "us"},
                location_id=1,
                company_id=1,
                mode=UploadMode.REPLACE,
            )
            date_errors = [e for e in result.errors if e.error_type == "invalid_date"]
            assert len(date_errors) == 3
            # Verify Spanish message
            assert "Fecha" in date_errors[0].message
        finally:
            os.unlink(csv_path)

    def test_validate_date_formats_ancient_date(
        self, validator: DataValidator, valid_mapping_config: dict
    ):
        """Test that dates before 1900 are rejected."""
        rows = [
            {
                "fecha": "15/01/1850",
                "id_trans": "T001",
                "producto": "P001",
                "cantidad": "5",
                "total": "100",
            },
        ]
        csv_path = self._create_csv_file(rows)
        try:
            result = validator.validate_csv(
                csv_path,
                valid_mapping_config,
                {"date_format": "DD/MM/YYYY", "number_format": "us"},
                location_id=1,
                company_id=1,
                mode=UploadMode.REPLACE,
            )
            ancient_errors = [
                e for e in result.errors if e.error_type == "ancient_date"
            ]
            assert len(ancient_errors) == 1
            assert "1900" in ancient_errors[0].message
        finally:
            os.unlink(csv_path)

    def test_validate_date_formats_future_date(
        self, validator: DataValidator, valid_mapping_config: dict
    ):
        """Test that dates after 2099 are rejected."""
        rows = [
            {
                "fecha": "15/01/2100",
                "id_trans": "T001",
                "producto": "P001",
                "cantidad": "5",
                "total": "100",
            },
        ]
        csv_path = self._create_csv_file(rows)
        try:
            result = validator.validate_csv(
                csv_path,
                valid_mapping_config,
                {"date_format": "DD/MM/YYYY", "number_format": "us"},
                location_id=1,
                company_id=1,
                mode=UploadMode.REPLACE,
            )
            future_errors = [e for e in result.errors if e.error_type == "future_date"]
            assert len(future_errors) == 1
            assert "futuro" in future_errors[0].message.lower()
        finally:
            os.unlink(csv_path)

    # =========================================================================
    # Test AC#7: Number Format Validation
    # =========================================================================

    def test_validate_number_formats_chilean_valid(
        self, validator: DataValidator, valid_mapping_config: dict
    ):
        """Test valid Chilean number format (1.234,56) passes validation."""
        rows = [
            {
                "fecha": "15/01/2025",
                "id_trans": "T001",
                "producto": "P001",
                "cantidad": "5",
                "total": "1.234,56",
            },
            {
                "fecha": "16/01/2025",
                "id_trans": "T002",
                "producto": "P002",
                "cantidad": "10",
                "total": "2.500,00",
            },
        ]
        csv_path = self._create_csv_file(rows)
        try:
            result = validator.validate_csv(
                csv_path,
                valid_mapping_config,
                {"date_format": "DD/MM/YYYY", "number_format": "chilean"},
                location_id=1,
                company_id=1,
                mode=UploadMode.REPLACE,
            )
            number_errors = [
                e for e in result.errors if e.error_type == "invalid_number"
            ]
            assert len(number_errors) == 0
        finally:
            os.unlink(csv_path)

    def test_validate_number_formats_us_valid(
        self, validator: DataValidator, valid_mapping_config: dict
    ):
        """Test valid US number format (1,234.56) passes validation."""
        rows = [
            {
                "fecha": "2025-01-15",
                "id_trans": "T001",
                "producto": "P001",
                "cantidad": "5",
                "total": "1,234.56",
            },
            {
                "fecha": "2025-01-16",
                "id_trans": "T002",
                "producto": "P002",
                "cantidad": "10",
                "total": "2,500.00",
            },
        ]
        csv_path = self._create_csv_file(rows)
        try:
            result = validator.validate_csv(
                csv_path,
                valid_mapping_config,
                {"date_format": "YYYY-MM-DD", "number_format": "us"},
                location_id=1,
                company_id=1,
                mode=UploadMode.REPLACE,
            )
            number_errors = [
                e for e in result.errors if e.error_type == "invalid_number"
            ]
            assert len(number_errors) == 0
        finally:
            os.unlink(csv_path)

    def test_validate_number_formats_invalid(
        self, validator: DataValidator, valid_mapping_config: dict
    ):
        """Test that invalid numbers are detected."""
        rows = [
            {
                "fecha": "15/01/2025",
                "id_trans": "T001",
                "producto": "P001",
                "cantidad": "abc",
                "total": "not-a-number",
            },
        ]
        csv_path = self._create_csv_file(rows)
        try:
            result = validator.validate_csv(
                csv_path,
                valid_mapping_config,
                {"date_format": "DD/MM/YYYY", "number_format": "chilean"},
                location_id=1,
                company_id=1,
                mode=UploadMode.REPLACE,
            )
            number_errors = [
                e for e in result.errors if e.error_type == "invalid_number"
            ]
            assert len(number_errors) >= 1
            # Verify Spanish message
            assert "Número" in number_errors[0].message
        finally:
            os.unlink(csv_path)

    # =========================================================================
    # Test AC#7: Range Validation
    # =========================================================================

    def test_validate_negative_quantity_rejected(
        self, validator: DataValidator, valid_mapping_config: dict
    ):
        """Test that negative quantities are rejected."""
        rows = [
            {
                "fecha": "15/01/2025",
                "id_trans": "T001",
                "producto": "P001",
                "cantidad": "-5",
                "total": "100",
            },
        ]
        csv_path = self._create_csv_file(rows)
        try:
            result = validator.validate_csv(
                csv_path,
                valid_mapping_config,
                {"date_format": "DD/MM/YYYY", "number_format": "us"},
                location_id=1,
                company_id=1,
                mode=UploadMode.REPLACE,
            )
            range_errors = [
                e for e in result.errors if e.error_type == "negative_quantity"
            ]
            assert len(range_errors) == 1
            assert "negativa" in range_errors[0].message.lower()
        finally:
            os.unlink(csv_path)

    def test_validate_negative_price_rejected(
        self, validator: DataValidator, valid_mapping_config: dict
    ):
        """Test that negative prices are rejected."""
        rows = [
            {
                "fecha": "15/01/2025",
                "id_trans": "T001",
                "producto": "P001",
                "cantidad": "5",
                "total": "-100",
            },
        ]
        csv_path = self._create_csv_file(rows)
        try:
            result = validator.validate_csv(
                csv_path,
                valid_mapping_config,
                {"date_format": "DD/MM/YYYY", "number_format": "us"},
                location_id=1,
                company_id=1,
                mode=UploadMode.REPLACE,
            )
            range_errors = [
                e for e in result.errors if e.error_type == "negative_price"
            ]
            assert len(range_errors) == 1
            assert "negativo" in range_errors[0].message.lower()
        finally:
            os.unlink(csv_path)

    # =========================================================================
    # Test AC#1, AC#7: Duplicate Detection
    # =========================================================================

    def test_validate_duplicates_in_file_detected(
        self, validator: DataValidator, valid_mapping_config: dict
    ):
        """Test that duplicate transaction IDs within file are detected."""
        rows = [
            {
                "fecha": "15/01/2025",
                "id_trans": "T001",
                "producto": "P001",
                "cantidad": "5",
                "total": "100",
            },
            {
                "fecha": "15/01/2025",
                "id_trans": "T001",
                "producto": "P002",
                "cantidad": "10",
                "total": "200",
            },  # Duplicate
            {
                "fecha": "16/01/2025",
                "id_trans": "T002",
                "producto": "P003",
                "cantidad": "3",
                "total": "300",
            },
        ]
        csv_path = self._create_csv_file(rows)
        try:
            result = validator.validate_csv(
                csv_path,
                valid_mapping_config,
                {"date_format": "DD/MM/YYYY", "number_format": "us"},
                location_id=1,
                company_id=1,
                mode=UploadMode.REPLACE,
            )
            duplicate_errors = [e for e in result.errors if e.error_type == "duplicate"]
            assert len(duplicate_errors) >= 1
            assert "duplicado" in duplicate_errors[0].message.lower()
        finally:
            os.unlink(csv_path)

    # =========================================================================
    # Test AC#7: Required Fields (Non-null)
    # =========================================================================

    def test_validate_required_fields_empty_value(
        self, validator: DataValidator, valid_mapping_config: dict
    ):
        """Test that empty required fields are detected."""
        rows = [
            {
                "fecha": "",
                "id_trans": "T001",
                "producto": "P001",
                "cantidad": "5",
                "total": "100",
            },  # Empty date
            {
                "fecha": "15/01/2025",
                "id_trans": "",
                "producto": "P002",
                "cantidad": "10",
                "total": "200",
            },  # Empty trans_id
        ]
        csv_path = self._create_csv_file(rows)
        try:
            result = validator.validate_csv(
                csv_path,
                valid_mapping_config,
                {"date_format": "DD/MM/YYYY", "number_format": "us"},
                location_id=1,
                company_id=1,
                mode=UploadMode.REPLACE,
            )
            required_errors = [
                e for e in result.errors if e.error_type == "missing_required"
            ]
            assert len(required_errors) >= 2
            # Verify Spanish message
            assert "requerido" in required_errors[0].message.lower()
        finally:
            os.unlink(csv_path)

    # =========================================================================
    # Test AC#9: ValidationResult Structure
    # =========================================================================

    def test_validation_result_structure(
        self, validator: DataValidator, valid_mapping_config: dict
    ):
        """Test that ValidationResult has all required fields (AC#9)."""
        rows = [
            {
                "fecha": "15/01/2025",
                "id_trans": "T001",
                "producto": "P001",
                "cantidad": "5",
                "total": "100",
            },
        ]
        csv_path = self._create_csv_file(rows)
        try:
            result = validator.validate_csv(
                csv_path,
                valid_mapping_config,
                {"date_format": "DD/MM/YYYY", "number_format": "us"},
                location_id=1,
                company_id=1,
                mode=UploadMode.REPLACE,
            )
            # Verify ValidationResult structure
            assert isinstance(result, ValidationResult)
            assert hasattr(result, "is_valid")
            assert hasattr(result, "total_rows")
            assert hasattr(result, "valid_rows")
            assert hasattr(result, "error_count")
            assert hasattr(result, "warning_count")
            assert hasattr(result, "errors")
            assert hasattr(result, "warnings")
            assert isinstance(result.errors, list)
            assert isinstance(result.warnings, list)
        finally:
            os.unlink(csv_path)

    def test_validation_result_valid_file(
        self, validator: DataValidator, valid_mapping_config: dict
    ):
        """Test ValidationResult for valid file."""
        rows = [
            {
                "fecha": "15/01/2025",
                "id_trans": "T001",
                "producto": "P001",
                "cantidad": "5",
                "total": "100",
            },
            {
                "fecha": "16/01/2025",
                "id_trans": "T002",
                "producto": "P002",
                "cantidad": "10",
                "total": "200",
            },
        ]
        csv_path = self._create_csv_file(rows)
        try:
            result = validator.validate_csv(
                csv_path,
                valid_mapping_config,
                {"date_format": "DD/MM/YYYY", "number_format": "us"},
                location_id=1,
                company_id=1,
                mode=UploadMode.REPLACE,
            )
            assert result.is_valid is True
            assert result.total_rows == 2
            assert result.valid_rows == 2
            assert result.error_count == 0
        finally:
            os.unlink(csv_path)

    def test_validation_result_invalid_file(
        self, validator: DataValidator, valid_mapping_config: dict
    ):
        """Test ValidationResult for invalid file."""
        rows = [
            {
                "fecha": "invalid-date",
                "id_trans": "T001",
                "producto": "P001",
                "cantidad": "-5",
                "total": "abc",
            },
        ]
        csv_path = self._create_csv_file(rows)
        try:
            result = validator.validate_csv(
                csv_path,
                valid_mapping_config,
                {"date_format": "DD/MM/YYYY", "number_format": "us"},
                location_id=1,
                company_id=1,
                mode=UploadMode.REPLACE,
            )
            assert result.is_valid is False
            assert result.total_rows == 1
            assert result.error_count > 0
            assert len(result.errors) > 0
        finally:
            os.unlink(csv_path)

    # =========================================================================
    # Test AC#3, AC#4: Rejected Rows CSV Generation
    # =========================================================================

    def test_generate_rejected_rows_csv(
        self, validator: DataValidator, valid_mapping_config: dict
    ):
        """Test that rejected rows CSV is generated with error columns (AC#3, AC#4)."""
        rows = [
            {
                "fecha": "15/01/2025",
                "id_trans": "T001",
                "producto": "P001",
                "cantidad": "5",
                "total": "100",
            },
            {
                "fecha": "invalid-date",
                "id_trans": "T002",
                "producto": "P002",
                "cantidad": "10",
                "total": "200",
            },
        ]
        csv_path = self._create_csv_file(rows)
        try:
            result = validator.validate_csv(
                csv_path,
                valid_mapping_config,
                {"date_format": "DD/MM/YYYY", "number_format": "us"},
                location_id=1,
                company_id=1,
                mode=UploadMode.REPLACE,
            )

            rejected_csv = validator.generate_rejected_rows_csv(csv_path, result)

            # Parse the rejected CSV
            assert "error_reason" in rejected_csv
            assert "suggested_fix" in rejected_csv
            assert (
                "invalid-date" in rejected_csv
            )  # The bad date should be in rejected rows
        finally:
            os.unlink(csv_path)

    # =========================================================================
    # Test Error Handling
    # =========================================================================

    def test_validate_csv_missing_required_mapping(self, validator: DataValidator):
        """Test validation fails when required columns are not mapped."""
        # Create a valid CSV file
        rows = [
            {"col1": "value1", "col2": "value2"},
        ]
        csv_path = self._create_csv_file(rows)

        # Use empty mapping config - will fail required column check
        empty_mapping = {}

        try:
            result = validator.validate_csv(
                csv_path,
                empty_mapping,
                {"date_format": "DD/MM/YYYY", "number_format": "us"},
                location_id=1,
                company_id=1,
                mode=UploadMode.REPLACE,
            )
            # Should fail because no required columns are mapped
            assert result.is_valid is False
            # There should be errors for missing required columns
            assert result.error_count == 5  # All 5 required columns missing
        finally:
            os.unlink(csv_path)

    def test_validate_nonexistent_file(
        self, validator: DataValidator, valid_mapping_config: dict
    ):
        """Test validation handles nonexistent files."""
        result = validator.validate_csv(
            "/nonexistent/file.csv",
            valid_mapping_config,
            {"date_format": "DD/MM/YYYY", "number_format": "us"},
            location_id=1,
            company_id=1,
            mode=UploadMode.REPLACE,
        )
        assert result.is_valid is False
        assert result.error_count == 1


class TestDataValidatorIntegration:
    """Integration tests for DataValidator with real-world scenarios."""

    @pytest.fixture
    def validator(self) -> DataValidator:
        return DataValidator()

    @pytest.fixture
    def valid_mapping_config(self) -> dict[str, str]:
        return {
            "Fecha": SystemColumn.IN_DT.value,
            "ID Transacción": SystemColumn.IN_TRANS_ID.value,
            "Código Producto": SystemColumn.IN_PRODUCT_ID.value,
            "Cantidad": SystemColumn.IN_QUANTITY.value,
            "Total": SystemColumn.IN_PRICE_TOTAL.value,
        }

    def _create_csv_file(self, rows: list[dict]) -> str:
        fd, path = tempfile.mkstemp(suffix=".csv")
        fieldnames = list(rows[0].keys()) if rows else []
        with os.fdopen(fd, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
        return path

    def test_real_world_chilean_pos_data(
        self, validator: DataValidator, valid_mapping_config: dict
    ):
        """Test with realistic Chilean POS export data."""
        rows = [
            {
                "Fecha": "15/01/2025",
                "ID Transacción": "VTA-2025-0001",
                "Código Producto": "SKU-001",
                "Cantidad": "2",
                "Total": "12.500,00",
            },
            {
                "Fecha": "15/01/2025",
                "ID Transacción": "VTA-2025-0002",
                "Código Producto": "SKU-002",
                "Cantidad": "1",
                "Total": "45.990,00",
            },
            {
                "Fecha": "16/01/2025",
                "ID Transacción": "VTA-2025-0003",
                "Código Producto": "SKU-003",
                "Cantidad": "5",
                "Total": "7.850,50",
            },
            {
                "Fecha": "16/01/2025",
                "ID Transacción": "VTA-2025-0004",
                "Código Producto": "SKU-001",
                "Cantidad": "10",
                "Total": "62.500,00",
            },
        ]
        csv_path = self._create_csv_file(rows)
        try:
            result = validator.validate_csv(
                csv_path,
                valid_mapping_config,
                {"date_format": "DD/MM/YYYY", "number_format": "chilean"},
                location_id=1,
                company_id=1,
                mode=UploadMode.REPLACE,
            )
            assert result.is_valid is True
            assert result.total_rows == 4
            assert result.valid_rows == 4
            assert result.error_count == 0
        finally:
            os.unlink(csv_path)

    def test_mixed_valid_invalid_rows(
        self, validator: DataValidator, valid_mapping_config: dict
    ):
        """Test file with mix of valid and invalid rows."""
        rows = [
            {
                "Fecha": "15/01/2025",
                "ID Transacción": "VTA-001",
                "Código Producto": "SKU-001",
                "Cantidad": "2",
                "Total": "1000",
            },  # Valid
            {
                "Fecha": "32/01/2025",
                "ID Transacción": "VTA-002",
                "Código Producto": "SKU-002",
                "Cantidad": "1",
                "Total": "500",
            },  # Invalid date
            {
                "Fecha": "16/01/2025",
                "ID Transacción": "VTA-003",
                "Código Producto": "SKU-003",
                "Cantidad": "-5",
                "Total": "750",
            },  # Negative qty
            {
                "Fecha": "17/01/2025",
                "ID Transacción": "VTA-004",
                "Código Producto": "SKU-004",
                "Cantidad": "3",
                "Total": "2000",
            },  # Valid
        ]
        csv_path = self._create_csv_file(rows)
        try:
            result = validator.validate_csv(
                csv_path,
                valid_mapping_config,
                {"date_format": "DD/MM/YYYY", "number_format": "us"},
                location_id=1,
                company_id=1,
                mode=UploadMode.REPLACE,
            )
            assert result.is_valid is False
            assert result.total_rows == 4
            assert (
                result.error_count >= 2
            )  # At least the invalid date and negative quantity
        finally:
            os.unlink(csv_path)
