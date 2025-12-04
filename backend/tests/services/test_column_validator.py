"""
Tests for Column Validation Service
Story 4.2 - Dynamic Validation Enhancement
"""

from app.schemas.data import ConfidenceLevel, SystemColumn
from app.services.column_validator import ColumnValidator


class TestColumnValidator:
    """Test column validation logic"""

    def test_validate_date_column_valid(self):
        """Test validation of valid date column"""
        validator = ColumnValidator()
        sample_values = ["15/01/2025", "16/01/2025", "17/01/2025"]

        confidence, reason = validator.validate_column(
            SystemColumn.IN_DT, sample_values
        )

        assert confidence == ConfidenceLevel.HIGH
        assert "válido" in reason.lower()

    def test_validate_date_column_with_timestamps(self):
        """Test validation of date column with timestamps (Story 4.2 - Fix)"""
        validator = ColumnValidator()
        sample_values = ["10/01/2025 01:02", "10/01/2025 06:24", "10/01/2025 08:38"]

        confidence, reason = validator.validate_column(
            SystemColumn.IN_DT, sample_values
        )

        assert confidence == ConfidenceLevel.HIGH
        assert "válido" in reason.lower()

    def test_validate_date_column_invalid(self):
        """Test validation of invalid date column (numeric data mapped to date)"""
        validator = ColumnValidator()
        sample_values = ["123", "456", "789"]  # Numbers, not dates

        confidence, reason = validator.validate_column(
            SystemColumn.IN_DT, sample_values
        )

        assert confidence is None  # Validation error
        assert "error" in reason.lower()

    def test_validate_integer_column_valid(self):
        """Test validation of valid integer column"""
        validator = ColumnValidator()
        sample_values = ["5", "10", "15"]

        confidence, reason = validator.validate_column(
            SystemColumn.IN_QUANTITY, sample_values
        )

        assert confidence == ConfidenceLevel.HIGH
        assert "válido" in reason.lower()

    def test_validate_integer_column_invalid(self):
        """Test validation of invalid integer column (dates mapped to quantity)"""
        validator = ColumnValidator()
        sample_values = ["2025-01-15", "2025-01-16", "2025-01-17"]  # Dates, not numbers

        confidence, reason = validator.validate_column(
            SystemColumn.IN_QUANTITY, sample_values
        )

        # Should have low confidence or error
        assert confidence in [None, ConfidenceLevel.LOW]

    def test_validate_decimal_column_valid(self):
        """Test validation of valid decimal column"""
        validator = ColumnValidator()
        sample_values = ["1234.56", "2345.67", "3456.78"]

        confidence, reason = validator.validate_column(
            SystemColumn.IN_PRICE_TOTAL, sample_values
        )

        assert confidence == ConfidenceLevel.HIGH
        assert "válido" in reason.lower()

    def test_validate_string_column(self):
        """Test validation of string column (generally always valid)"""
        validator = ColumnValidator()
        sample_values = ["ABC123", "DEF456", "GHI789"]

        confidence, reason = validator.validate_column(
            SystemColumn.IN_PRODUCT_ID, sample_values
        )

        assert confidence in [ConfidenceLevel.HIGH, ConfidenceLevel.MEDIUM]

    def test_validate_empty_values(self):
        """Test validation with no sample values"""
        validator = ColumnValidator()
        sample_values = []

        confidence, reason = validator.validate_column(
            SystemColumn.IN_DT, sample_values
        )

        assert confidence is None
        assert "sin datos" in reason.lower()

    def test_get_expected_format(self):
        """Test getting expected format info for a column"""
        validator = ColumnValidator()

        format_info = validator.get_expected_format(SystemColumn.IN_DT)

        assert format_info["label"] == "Fecha de Transacción"
        assert "DD/MM/YYYY" in format_info["format"]
        assert format_info["type"] == "date"
        assert format_info["example"]
