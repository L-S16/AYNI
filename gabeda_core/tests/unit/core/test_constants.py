"""
Tests for gabeda constants module

AC#2: Core Module Unit Tests
- Verify COLUMN_SCHEMA structure
- Verify DEFAULT_FLOAT and other defaults
- Verify REQUIRED_COLUMNS list

Story: 4.5-2-standalone-engine-test-suite
"""
from gabeda.core.constants import (
    COLUMN_SCHEMA,
    DEFAULT_BOOL,
    DEFAULT_FLOAT,
    DEFAULT_INT,
    DEFAULT_STRING,
    INFERABLE_COLUMNS,
    LOW_STOCK_THRESHOLD,
    MARGIN_THRESHOLD_PCT,
    OPTIONAL_COLUMNS,
    REQUIRED_COLUMNS,
    get_inferable_columns,
    get_optional_columns,
    get_required_columns,
)


class TestDefaultValues:
    """Tests for default constants."""

    def test_default_float_is_negative_sentinel(self):
        """DEFAULT_FLOAT should be -16.0 (sentinel value)."""
        assert DEFAULT_FLOAT == -16.0
        assert isinstance(DEFAULT_FLOAT, float)

    def test_default_int_is_negative_sentinel(self):
        """DEFAULT_INT should be -16 (sentinel value)."""
        assert DEFAULT_INT == -16
        assert isinstance(DEFAULT_INT, int)

    def test_default_string_is_unknown(self):
        """DEFAULT_STRING should be 'UNKNOWN'."""
        assert DEFAULT_STRING == "UNKNOWN"
        assert isinstance(DEFAULT_STRING, str)

    def test_default_bool_is_false(self):
        """DEFAULT_BOOL should be False."""
        assert DEFAULT_BOOL is False


class TestColumnSchema:
    """Tests for COLUMN_SCHEMA structure."""

    def test_column_schema_is_dict(self):
        """COLUMN_SCHEMA should be a dictionary."""
        assert isinstance(COLUMN_SCHEMA, dict)
        assert len(COLUMN_SCHEMA) > 0

    def test_required_columns_in_schema(self):
        """Required columns should exist in schema."""
        required = [
            "in_dt",
            "in_trans_id",
            "in_product_id",
            "in_quantity",
            "in_price_total",
        ]

        for col in required:
            assert col in COLUMN_SCHEMA, f"{col} missing from COLUMN_SCHEMA"
            assert (
                COLUMN_SCHEMA[col]["optional"] == 0
            ), f"{col} should be required (optional=0)"

    def test_column_schema_structure(self):
        """Each column should have required fields."""
        required_fields = ["optional", "inferable", "description", "dtype"]

        for col_name, col_spec in COLUMN_SCHEMA.items():
            for field in required_fields:
                assert field in col_spec, f"{col_name} missing '{field}' field"

    def test_inferable_columns_have_flag(self):
        """Inferable columns should have inferable=1."""
        inferable = ["in_cost_unit", "in_cost_total", "in_price_unit", "in_margin"]

        for col in inferable:
            if col in COLUMN_SCHEMA:
                assert (
                    COLUMN_SCHEMA[col]["inferable"] == 1
                ), f"{col} should be inferable=1"

    def test_optional_flag_values(self):
        """optional flag should be 0 or 1."""
        for col_name, col_spec in COLUMN_SCHEMA.items():
            assert col_spec["optional"] in [
                0,
                1,
            ], f"{col_name} has invalid optional value"

    def test_inferable_flag_values(self):
        """inferable flag should be 0 or 1."""
        for col_name, col_spec in COLUMN_SCHEMA.items():
            assert col_spec["inferable"] in [
                0,
                1,
            ], f"{col_name} has invalid inferable value"


class TestColumnLists:
    """Tests for column helper lists."""

    def test_required_columns_list(self):
        """REQUIRED_COLUMNS should contain exactly 5 required columns."""
        assert isinstance(REQUIRED_COLUMNS, list)
        assert len(REQUIRED_COLUMNS) == 5

        expected = {
            "in_dt",
            "in_trans_id",
            "in_product_id",
            "in_quantity",
            "in_price_total",
        }
        assert set(REQUIRED_COLUMNS) == expected

    def test_optional_columns_list(self):
        """OPTIONAL_COLUMNS should contain optional columns."""
        assert isinstance(OPTIONAL_COLUMNS, list)
        assert len(OPTIONAL_COLUMNS) > 0

        # All optional columns should have optional=1 in schema
        for col in OPTIONAL_COLUMNS:
            assert COLUMN_SCHEMA[col]["optional"] == 1

    def test_inferable_columns_list(self):
        """INFERABLE_COLUMNS should contain inferable columns."""
        assert isinstance(INFERABLE_COLUMNS, list)
        assert len(INFERABLE_COLUMNS) > 0

        # All inferable columns should have inferable=1 in schema
        for col in INFERABLE_COLUMNS:
            assert COLUMN_SCHEMA[col]["inferable"] == 1

    def test_no_overlap_required_and_inferable(self):
        """Required columns should not be inferable."""
        required_set = set(REQUIRED_COLUMNS)
        inferable_set = set(INFERABLE_COLUMNS)

        overlap = required_set & inferable_set
        assert len(overlap) == 0, f"Overlap between required and inferable: {overlap}"


class TestHelperFunctions:
    """Tests for column helper functions."""

    def test_get_required_columns(self):
        """get_required_columns() should return list matching REQUIRED_COLUMNS."""
        result = get_required_columns()

        assert isinstance(result, list)
        assert set(result) == set(REQUIRED_COLUMNS)

    def test_get_optional_columns(self):
        """get_optional_columns() should return list matching OPTIONAL_COLUMNS."""
        result = get_optional_columns()

        assert isinstance(result, list)
        assert set(result) == set(OPTIONAL_COLUMNS)

    def test_get_inferable_columns(self):
        """get_inferable_columns() should return list matching INFERABLE_COLUMNS."""
        result = get_inferable_columns()

        assert isinstance(result, list)
        assert set(result) == set(INFERABLE_COLUMNS)


class TestBusinessThresholds:
    """Tests for business logic constants."""

    def test_margin_threshold_is_percentage(self):
        """MARGIN_THRESHOLD_PCT should be a reasonable percentage."""
        assert isinstance(MARGIN_THRESHOLD_PCT, (int, float))
        assert 0 < MARGIN_THRESHOLD_PCT <= 100
        assert MARGIN_THRESHOLD_PCT == 10.0  # Default is 10%

    def test_low_stock_threshold(self):
        """LOW_STOCK_THRESHOLD should be a positive integer."""
        assert isinstance(LOW_STOCK_THRESHOLD, int)
        assert LOW_STOCK_THRESHOLD > 0
        assert LOW_STOCK_THRESHOLD == 10


class TestDtypeSpecs:
    """Tests for column dtype specifications."""

    def test_datetime_columns_have_datetime_dtype(self):
        """Date columns should have datetime dtype."""
        assert COLUMN_SCHEMA["in_dt"]["dtype"] == "datetime64[ns]"

    def test_numeric_columns_have_float_dtype(self):
        """Numeric columns should have float64 dtype."""
        numeric_cols = ["in_quantity", "in_price_total", "in_cost_total"]

        for col in numeric_cols:
            if col in COLUMN_SCHEMA:
                assert (
                    COLUMN_SCHEMA[col]["dtype"] == "float64"
                ), f"{col} should be float64"

    def test_id_columns_have_object_dtype(self):
        """ID columns should have object dtype."""
        id_cols = ["in_trans_id", "in_product_id", "in_customer_id"]

        for col in id_cols:
            if col in COLUMN_SCHEMA:
                assert (
                    COLUMN_SCHEMA[col]["dtype"] == "object"
                ), f"{col} should be object dtype"
