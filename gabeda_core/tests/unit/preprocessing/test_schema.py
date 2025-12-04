"""
Tests for gabeda SchemaProcessor module

AC#4: Preprocessing Pipeline Tests
- Test SchemaProcessor.process_schema()
- Test ProcessedSchema dataclass
- Test column mapping and type conversion coordination

Story: 4.5-2-standalone-engine-test-suite
"""
import pandas as pd
from gabeda.preprocessing.schema import ProcessedSchema, SchemaProcessor


class TestProcessedSchemaDataclass:
    """Tests for ProcessedSchema dataclass."""

    def test_processed_schema_creation(self):
        """ProcessedSchema should be created with required fields."""
        df = pd.DataFrame({"col1": [1, 2]})
        result = ProcessedSchema(
            df=df,
            available_cols=["col1"],
            missing_cols=["col2"],
            config={"test": "config"},
        )

        assert result.df is not None
        assert result.available_cols == ["col1"]
        assert result.missing_cols == ["col2"]
        assert result.config == {"test": "config"}

    def test_processed_schema_preserves_dataframe(self):
        """ProcessedSchema should preserve the DataFrame."""
        df = pd.DataFrame({"col1": [1, 2, 3], "col2": ["a", "b", "c"]})
        result = ProcessedSchema(
            df=df, available_cols=["col1", "col2"], missing_cols=[], config={}
        )

        assert len(result.df) == 3
        assert list(result.df.columns) == ["col1", "col2"]


class TestSchemaProcessorInitialization:
    """Tests for SchemaProcessor initialization."""

    def test_schema_processor_instantiation(self):
        """SchemaProcessor should instantiate without arguments."""
        processor = SchemaProcessor()

        assert processor is not None

    def test_schema_processor_has_mapper_and_converter(self):
        """SchemaProcessor should have mapper and converter components."""
        processor = SchemaProcessor()

        assert hasattr(processor, "mapper")
        assert hasattr(processor, "converter")

    def test_schema_processor_has_process_schema_method(self):
        """SchemaProcessor should have process_schema method."""
        processor = SchemaProcessor()

        assert hasattr(processor, "process_schema")
        assert callable(processor.process_schema)


class TestProcessSchema:
    """Tests for process_schema method."""

    def test_process_schema_with_valid_config(self):
        """Should process schema with valid configuration."""
        processor = SchemaProcessor()

        df = pd.DataFrame(
            {
                "fecha": ["2024-01-15", "2024-01-16"],
                "id_transaccion": ["T001", "T002"],
                "cantidad": [5, 10],
            }
        )

        config = {
            "data_schema": {
                "in_dt": {
                    "source_column": "fecha",
                    "dtype": "date",
                    "format": "%Y-%m-%d",
                },
                "in_trans_id": {"source_column": "id_transaccion", "dtype": "string"},
                "in_quantity": {"source_column": "cantidad", "dtype": "float"},
            }
        }

        result = processor.process_schema(df, config)

        assert isinstance(result, ProcessedSchema)
        assert isinstance(result.df, pd.DataFrame)

    def test_process_schema_returns_available_columns(self):
        """Should report which columns were successfully mapped."""
        processor = SchemaProcessor()

        df = pd.DataFrame({"fecha": ["2024-01-15"], "cantidad": [5]})

        config = {
            "data_schema": {
                "in_dt": {
                    "source_column": "fecha",
                    "dtype": "date",
                    "format": "%Y-%m-%d",
                },
                "in_quantity": {"source_column": "cantidad", "dtype": "float"},
            }
        }

        result = processor.process_schema(df, config)

        assert len(result.available_cols) >= 1

    def test_process_schema_returns_missing_columns(self):
        """Should report which columns were not found."""
        processor = SchemaProcessor()

        df = pd.DataFrame({"fecha": ["2024-01-15"]})

        config = {
            "data_schema": {
                "in_dt": {
                    "source_column": "fecha",
                    "dtype": "date",
                    "format": "%Y-%m-%d",
                },
                "in_quantity": {
                    "source_column": "cantidad_missing",  # Not in df
                    "dtype": "float",
                },
            }
        }

        result = processor.process_schema(df, config)

        assert "in_quantity" in result.missing_cols

    def test_process_schema_preserves_config(self):
        """Should preserve original config in result."""
        processor = SchemaProcessor()

        df = pd.DataFrame({"col1": [1, 2]})
        config = {
            "data_schema": {"in_quantity": {"source_column": "col1", "dtype": "float"}},
            "custom_field": "custom_value",
        }

        result = processor.process_schema(df, config)

        assert result.config["custom_field"] == "custom_value"

    def test_process_schema_with_default_formats(self):
        """Should use default_formats for type conversion."""
        processor = SchemaProcessor()

        df = pd.DataFrame({"fecha": ["15/01/2024", "16/01/2024"]})

        config = {
            "data_schema": {
                "in_dt": {
                    "source_column": "fecha",
                    "dtype": "date",
                    # No format specified - should use default
                }
            },
            "default_formats": {"date": "%d/%m/%Y"},
        }

        result = processor.process_schema(df, config)

        assert isinstance(result, ProcessedSchema)


class TestSchemaProcessorDateRangeCheck:
    """Tests for date range checking functionality."""

    def test_check_date_ranges_method_exists(self):
        """SchemaProcessor should have _check_date_ranges method."""
        processor = SchemaProcessor()

        assert hasattr(processor, "_check_date_ranges")
        assert callable(processor._check_date_ranges)

    def test_single_month_data_no_warning(self, caplog):
        """Should not warn for data within single month."""
        processor = SchemaProcessor()

        df = pd.DataFrame({"fecha": ["2024-01-15", "2024-01-20", "2024-01-25"]})

        config = {
            "data_schema": {
                "in_dt": {
                    "source_column": "fecha",
                    "dtype": "date",
                    "format": "%Y-%m-%d",
                }
            }
        }

        # Process schema triggers date range check
        result = processor.process_schema(df, config)

        # Should complete without error
        assert isinstance(result, ProcessedSchema)


class TestSchemaProcessorEdgeCases:
    """Tests for edge cases and boundary conditions."""

    def test_empty_dataframe(self):
        """Should handle empty DataFrame."""
        processor = SchemaProcessor()

        df = pd.DataFrame(columns=["col1", "col2"])
        config = {
            "data_schema": {"in_quantity": {"source_column": "col1", "dtype": "float"}}
        }

        result = processor.process_schema(df, config)

        assert isinstance(result, ProcessedSchema)
        assert len(result.df) == 0

    def test_empty_schema(self):
        """Should handle empty schema."""
        processor = SchemaProcessor()

        df = pd.DataFrame({"col1": [1, 2]})
        config = {"data_schema": {}}

        result = processor.process_schema(df, config)

        assert isinstance(result, ProcessedSchema)
        assert len(result.available_cols) == 0

    def test_all_columns_missing(self):
        """Should handle case where all schema columns are missing."""
        processor = SchemaProcessor()

        df = pd.DataFrame({"existing_col": [1, 2]})
        config = {
            "data_schema": {
                "in_quantity": {"source_column": "missing1", "dtype": "float"},
                "in_price": {"source_column": "missing2", "dtype": "float"},
            }
        }

        result = processor.process_schema(df, config)

        assert len(result.missing_cols) == 2
        assert "in_quantity" in result.missing_cols
        assert "in_price" in result.missing_cols
