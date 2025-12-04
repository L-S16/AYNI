"""
Tests for gabeda DataValidator module

AC#4: Preprocessing Pipeline Tests
- Test DataValidator.validate_required_columns()
- Test DataValidator.validate_data_quality()
- Test DataValidator.validate_date_format()
- Test ValidationResult dataclass
- Test row-level validation

Story: 4.5-2-standalone-engine-test-suite
"""
import pandas as pd
from gabeda.preprocessing.validators import DataValidator, ValidationResult


class TestValidationResultDataclass:
    """Tests for ValidationResult dataclass."""

    def test_validation_result_creation(self):
        """ValidationResult should be created with required fields."""
        result = ValidationResult(is_valid=True, errors=[], warnings=[])

        assert result.is_valid is True
        assert result.errors == []
        assert result.warnings == []

    def test_validation_result_with_errors(self):
        """ValidationResult should store errors."""
        result = ValidationResult(
            is_valid=False, errors=["Error 1", "Error 2"], warnings=[]
        )

        assert result.is_valid is False
        assert len(result.errors) == 2
        assert "Error 1" in result.errors

    def test_validation_result_with_warnings(self):
        """ValidationResult should store warnings."""
        result = ValidationResult(is_valid=True, errors=[], warnings=["Warning 1"])

        assert result.is_valid is True
        assert len(result.warnings) == 1

    def test_validation_result_with_rejected_rows(self):
        """ValidationResult should store rejected rows."""
        rejected_df = pd.DataFrame({"col1": [1, 2]})
        result = ValidationResult(
            is_valid=True,
            errors=[],
            warnings=[],
            rejected_rows=rejected_df,
            rejection_reasons={0: "reason1", 1: "reason2"},
        )

        assert result.rejected_rows is not None
        assert len(result.rejected_rows) == 2
        assert 0 in result.rejection_reasons

    def test_validation_result_default_values(self):
        """ValidationResult should have sensible defaults."""
        result = ValidationResult(is_valid=True, errors=[], warnings=[])

        assert result.rejected_rows is None
        assert result.rejection_reasons == {}


class TestDataValidatorInitialization:
    """Tests for DataValidator initialization."""

    def test_validator_instantiation_no_args(self):
        """DataValidator should instantiate without arguments."""
        validator = DataValidator()

        assert validator is not None
        assert validator.column_schema is not None

    def test_validator_loads_column_schema(self):
        """DataValidator should load column schema from constants."""
        validator = DataValidator()

        assert isinstance(validator.column_schema, dict)
        assert len(validator.column_schema) > 0

        # Check required columns are in schema
        assert "in_dt" in validator.column_schema
        assert "in_trans_id" in validator.column_schema

    def test_validator_schema_has_optional_flags(self):
        """Column schema should have optional flags."""
        validator = DataValidator()

        for col, spec in validator.column_schema.items():
            assert "optional" in spec
            assert spec["optional"] in [0, 1]


class TestValidateRequiredColumns:
    """Tests for validate_required_columns method."""

    def test_validate_all_columns_present(self):
        """Should pass when all required columns present."""
        validator = DataValidator()
        df = pd.DataFrame({"col_a": [1, 2], "col_b": [3, 4], "col_c": [5, 6]})

        result = validator.validate_required_columns(df, ["col_a", "col_b"])

        assert result.is_valid is True
        assert len(result.errors) == 0

    def test_validate_missing_columns(self):
        """Should fail when required columns are missing."""
        validator = DataValidator()
        df = pd.DataFrame({"col_a": [1, 2]})

        result = validator.validate_required_columns(df, ["col_a", "col_b", "col_c"])

        assert result.is_valid is False
        assert len(result.errors) == 1
        assert "col_b" in result.errors[0] or "col_c" in result.errors[0]

    def test_validate_empty_required_list(self):
        """Should pass when no columns required."""
        validator = DataValidator()
        df = pd.DataFrame({"col_a": [1, 2]})

        result = validator.validate_required_columns(df, [])

        assert result.is_valid is True

    def test_validate_empty_dataframe(self):
        """Should pass column check even for empty DataFrame."""
        validator = DataValidator()
        df = pd.DataFrame(columns=["col_a", "col_b"])

        result = validator.validate_required_columns(df, ["col_a", "col_b"])

        assert result.is_valid is True


class TestValidateDataQuality:
    """Tests for validate_data_quality method."""

    def test_quality_check_clean_data(self):
        """Should pass with no warnings for clean data."""
        validator = DataValidator()
        df = pd.DataFrame({"col_a": [1, 2, 3], "col_b": ["a", "b", "c"]})

        result = validator.validate_data_quality(df)

        assert result.is_valid is True
        assert len(result.warnings) == 0

    def test_quality_check_missing_values(self):
        """Should warn about missing values."""
        validator = DataValidator()
        df = pd.DataFrame({"col_a": [1, None, 3], "col_b": ["a", "b", None]})

        result = validator.validate_data_quality(df)

        assert result.is_valid is True  # Quality issues are warnings, not errors
        assert len(result.warnings) == 2
        assert any("col_a" in w for w in result.warnings)
        assert any("col_b" in w for w in result.warnings)

    def test_quality_check_duplicate_rows(self):
        """Should warn about duplicate rows."""
        validator = DataValidator()
        df = pd.DataFrame({"col_a": [1, 1, 2], "col_b": ["a", "a", "b"]})

        result = validator.validate_data_quality(df)

        assert result.is_valid is True
        assert any("duplicate" in w.lower() for w in result.warnings)

    def test_quality_check_specific_columns(self):
        """Should check only specified columns."""
        validator = DataValidator()
        df = pd.DataFrame(
            {
                "col_a": [1, None, 3],  # Has missing value
                "col_b": ["a", "b", "c"],  # No missing values
            }
        )

        result = validator.validate_data_quality(df, check_cols=["col_b"])

        # Should only check col_b, which has no issues
        col_a_warnings = [w for w in result.warnings if "col_a" in w]
        assert len(col_a_warnings) == 0

    def test_quality_check_missing_percentage(self):
        """Should report missing value percentage."""
        validator = DataValidator()
        df = pd.DataFrame(
            {
                "col_a": [1, None, None, None]  # 75% missing
            }
        )

        result = validator.validate_data_quality(df)

        # At least one warning about missing values
        assert len(result.warnings) >= 1
        # First warning should contain percentage for col_a
        assert "75" in result.warnings[0]  # Should contain percentage


class TestValidateDateFormat:
    """Tests for validate_date_format method."""

    def test_valid_date_format(self):
        """Should pass for correctly formatted dates."""
        validator = DataValidator()
        df = pd.DataFrame({"date_col": ["2024-01-15", "2024-01-16", "2024-01-17"]})

        result = validator.validate_date_format(df, "date_col", "%Y-%m-%d")

        assert result.is_valid is True
        assert len(result.errors) == 0

    def test_invalid_date_format(self):
        """Should fail for incorrectly formatted dates."""
        validator = DataValidator()
        df = pd.DataFrame(
            {
                "date_col": ["15/01/2024", "16/01/2024"]  # DD/MM/YYYY format
            }
        )

        result = validator.validate_date_format(
            df, "date_col", "%Y-%m-%d"
        )  # Expects YYYY-MM-DD

        assert result.is_valid is False
        assert len(result.errors) > 0

    def test_missing_date_column(self):
        """Should fail if date column doesn't exist."""
        validator = DataValidator()
        df = pd.DataFrame({"other_col": [1, 2, 3]})

        result = validator.validate_date_format(df, "date_col", "%Y-%m-%d")

        assert result.is_valid is False
        assert "not found" in result.errors[0].lower()

    def test_empty_date_column(self):
        """Should warn for empty date column."""
        validator = DataValidator()
        df = pd.DataFrame({"date_col": [None, None, None]})

        result = validator.validate_date_format(df, "date_col", "%Y-%m-%d")

        assert result.is_valid is True  # No data to validate
        assert len(result.warnings) == 1

    def test_source_column_parameter(self):
        """Should use source_column if provided."""
        validator = DataValidator()
        df = pd.DataFrame({"source_date": ["2024-01-15", "2024-01-16"]})

        result = validator.validate_date_format(
            df,
            "target_date",  # Target column (doesn't exist)
            "%Y-%m-%d",
            source_column="source_date",  # Use source column
        )

        assert result.is_valid is True


class TestValidateRowLevelRequiredFields:
    """Tests for validate_row_level_required_fields method."""

    def test_all_required_fields_present(self):
        """Should pass when all required fields have values."""
        validator = DataValidator()
        df = pd.DataFrame(
            {
                "date_col": ["2024-01-15", "2024-01-16"],
                "trans_id": ["T001", "T002"],
                "product_id": ["P001", "P002"],
            }
        )

        # Schema mapping target columns to source columns
        data_schema = {
            "in_dt": {"source_column": "date_col"},
            "in_trans_id": {"source_column": "trans_id"},
            "in_product_id": {"source_column": "product_id"},
        }

        clean_df, result = validator.validate_row_level_required_fields(df, data_schema)

        assert result.is_valid is True
        assert len(clean_df) == 2
        assert result.rejected_rows is None or len(result.rejected_rows) == 0

    def test_required_field_null_rejects_row(self):
        """Should reject rows with null required fields."""
        validator = DataValidator()
        df = pd.DataFrame(
            {
                "date_col": [
                    "2024-01-15",
                    None,
                    "2024-01-17",
                ],  # Row 1 has null required field
                "trans_id": ["T001", "T002", "T003"],
                "product_id": ["P001", "P002", "P003"],
            }
        )

        data_schema = {
            "in_dt": {"source_column": "date_col"},  # in_dt is required (optional=0)
            "in_trans_id": {"source_column": "trans_id"},
            "in_product_id": {"source_column": "product_id"},
        }

        clean_df, result = validator.validate_row_level_required_fields(df, data_schema)

        assert len(clean_df) == 2  # Row 1 rejected
        assert result.rejected_rows is not None
        assert len(result.rejected_rows) == 1

    def test_optional_field_null_keeps_row(self):
        """Should keep rows with null optional fields."""
        validator = DataValidator()
        df = pd.DataFrame(
            {
                "date_col": ["2024-01-15", "2024-01-16"],
                "trans_id": ["T001", "T002"],
                "product_id": ["P001", "P002"],
                "category": ["Cat1", None],  # Optional field with null
            }
        )

        data_schema = {
            "in_dt": {"source_column": "date_col"},
            "in_trans_id": {"source_column": "trans_id"},
            "in_product_id": {"source_column": "product_id"},
            "in_category": {"source_column": "category"},  # in_category is optional
        }

        clean_df, result = validator.validate_row_level_required_fields(df, data_schema)

        assert len(clean_df) == 2  # Both rows kept
        assert len(result.warnings) > 0  # Warning about optional null


class TestValidateAll:
    """Tests for validate_all comprehensive validation method."""

    def test_validate_all_passes_clean_data(self):
        """Should pass all validations for clean data."""
        validator = DataValidator()
        df = pd.DataFrame(
            {
                "in_dt": ["2024-01-15", "2024-01-16"],
                "in_trans_id": ["T001", "T002"],
                "in_product_id": ["P001", "P002"],
                "in_quantity": [5, 10],
                "in_price_total": [25000, 50000],
            }
        )

        result = validator.validate_all(
            df, required_cols=["in_dt", "in_trans_id", "in_product_id"]
        )

        assert result.is_valid is True
        assert len(result.errors) == 0

    def test_validate_all_fails_missing_columns(self):
        """Should fail when required columns missing."""
        validator = DataValidator()
        df = pd.DataFrame({"in_dt": ["2024-01-15"], "in_trans_id": ["T001"]})

        result = validator.validate_all(
            df, required_cols=["in_dt", "in_trans_id", "in_missing_col"]
        )

        assert result.is_valid is False
        assert "in_missing_col" in str(result.errors)

    def test_validate_all_includes_date_validation(self):
        """Should validate date formats when schema provided."""
        validator = DataValidator()
        df = pd.DataFrame(
            {
                "date_col": ["15/01/2024", "16/01/2024"],  # DD/MM/YYYY
                "trans_id": ["T001", "T002"],
            }
        )

        data_schema = {
            "in_dt": {
                "source_column": "date_col",
                "dtype": "date",
                "format": "%Y-%m-%d",
            }
        }
        default_formats = {"date": "%Y-%m-%d"}

        result = validator.validate_all(
            df,
            required_cols=["date_col", "trans_id"],
            data_schema=data_schema,
            default_formats=default_formats,
        )

        assert result.is_valid is False
        assert any("format" in e.lower() or "date" in e.lower() for e in result.errors)

    def test_validate_all_collects_warnings(self):
        """Should collect all warnings from sub-validations."""
        validator = DataValidator()
        df = pd.DataFrame(
            {
                "col_a": [1, None, 3],  # Missing value
                "col_b": [1, 1, 2],  # Duplicate row will be detected
            }
        )

        result = validator.validate_all(df, required_cols=["col_a", "col_b"])

        assert result.is_valid is True
        assert len(result.warnings) > 0
