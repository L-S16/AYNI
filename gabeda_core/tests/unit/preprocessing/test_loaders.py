"""
Tests for gabeda DataLoader module

AC#4: Preprocessing Pipeline Tests
- Test DataLoader.load_from_source() with various inputs
- Test CSV loading
- Test DataFrame passthrough
- Test error handling

Story: 4.5-2-standalone-engine-test-suite
"""
from pathlib import Path

import pandas as pd
import pytest
from gabeda.preprocessing.loaders import DataLoader


class TestDataLoaderInitialization:
    """Tests for DataLoader class initialization."""

    def test_dataloader_instantiation(self):
        """DataLoader should instantiate without arguments."""
        loader = DataLoader()
        assert loader is not None

    def test_dataloader_has_load_methods(self):
        """DataLoader should have required load methods."""
        loader = DataLoader()

        assert hasattr(loader, "load_from_source")
        assert hasattr(loader, "load_csv")
        assert hasattr(loader, "load_excel")
        assert hasattr(loader, "load_dataframe")

        assert callable(loader.load_from_source)
        assert callable(loader.load_csv)
        assert callable(loader.load_excel)
        assert callable(loader.load_dataframe)


class TestLoadFromSource:
    """Tests for load_from_source method."""

    def test_load_from_dataframe(self):
        """load_from_source should accept DataFrame input."""
        loader = DataLoader()
        input_df = pd.DataFrame({"col1": [1, 2, 3], "col2": ["a", "b", "c"]})

        result = loader.load_from_source(input_df)

        assert isinstance(result, pd.DataFrame)
        assert len(result) == 3
        assert list(result.columns) == ["col1", "col2"]

    def test_load_from_dataframe_creates_copy(self):
        """load_from_source should create a copy of the DataFrame."""
        loader = DataLoader()
        input_df = pd.DataFrame({"col1": [1, 2, 3]})

        result = loader.load_from_source(input_df)

        # Modify result, original should be unchanged
        result["col1"] = [10, 20, 30]
        assert input_df["col1"].tolist() == [1, 2, 3]

    def test_load_from_csv_file(self, fixtures_path):
        """load_from_source should load CSV file."""
        loader = DataLoader()
        csv_path = fixtures_path / "valid_transactions.csv"

        result = loader.load_from_source(csv_path)

        assert isinstance(result, pd.DataFrame)
        assert len(result) > 0
        assert "in_trans_id" in result.columns

    def test_load_from_csv_string_path(self, fixtures_path):
        """load_from_source should accept string path."""
        loader = DataLoader()
        csv_path = str(fixtures_path / "valid_transactions.csv")

        result = loader.load_from_source(csv_path)

        assert isinstance(result, pd.DataFrame)
        assert len(result) > 0

    def test_load_from_nonexistent_file_raises_error(self):
        """load_from_source should raise FileNotFoundError for missing file."""
        loader = DataLoader()

        with pytest.raises(FileNotFoundError) as exc_info:
            loader.load_from_source("/nonexistent/path/file.csv")

        assert "not found" in str(exc_info.value).lower()

    def test_load_from_unsupported_file_type_raises_error(
        self, fixtures_path, tmp_path
    ):
        """load_from_source should raise ValueError for unsupported file types."""
        loader = DataLoader()

        # Create a temp file with unsupported extension
        unsupported_file = tmp_path / "data.json"
        unsupported_file.write_text('{"test": 1}')

        with pytest.raises(ValueError) as exc_info:
            loader.load_from_source(unsupported_file)

        assert "unsupported" in str(exc_info.value).lower()


class TestLoadCSV:
    """Tests for load_csv method."""

    def test_load_csv_returns_dataframe(self, fixtures_path):
        """load_csv should return a DataFrame."""
        loader = DataLoader()
        csv_path = fixtures_path / "valid_transactions.csv"

        result = loader.load_csv(csv_path)

        assert isinstance(result, pd.DataFrame)

    def test_load_csv_preserves_all_columns(self, fixtures_path):
        """load_csv should preserve all columns from CSV."""
        loader = DataLoader()
        csv_path = fixtures_path / "valid_transactions.csv"

        result = loader.load_csv(csv_path)

        expected_cols = [
            "in_dt",
            "in_trans_id",
            "in_product_id",
            "in_quantity",
            "in_price_total",
        ]
        for col in expected_cols:
            assert col in result.columns

    def test_load_csv_preserves_row_count(self, fixtures_path):
        """load_csv should preserve all rows from CSV."""
        loader = DataLoader()
        csv_path = fixtures_path / "valid_transactions.csv"

        result = loader.load_csv(csv_path)

        # Our valid_transactions.csv has 10 rows
        assert len(result) == 10

    def test_load_csv_with_path_object(self, fixtures_path):
        """load_csv should accept Path object."""
        loader = DataLoader()
        csv_path = Path(fixtures_path) / "valid_transactions.csv"

        result = loader.load_csv(csv_path)

        assert isinstance(result, pd.DataFrame)


class TestLoadDataFrame:
    """Tests for load_dataframe method."""

    def test_load_dataframe_returns_copy(self):
        """load_dataframe should return a copy of the input."""
        loader = DataLoader()
        input_df = pd.DataFrame({"col1": [1, 2, 3]})

        result = loader.load_dataframe(input_df)

        # Should be equal but not the same object
        assert result.equals(input_df)
        assert result is not input_df

    def test_load_dataframe_preserves_dtypes(self):
        """load_dataframe should preserve column dtypes."""
        loader = DataLoader()
        input_df = pd.DataFrame(
            {
                "int_col": [1, 2, 3],
                "float_col": [1.1, 2.2, 3.3],
                "str_col": ["a", "b", "c"],
            }
        )

        result = loader.load_dataframe(input_df)

        assert result["int_col"].dtype == input_df["int_col"].dtype
        assert result["float_col"].dtype == input_df["float_col"].dtype
        assert result["str_col"].dtype == input_df["str_col"].dtype

    def test_load_dataframe_preserves_index(self):
        """load_dataframe should preserve DataFrame index."""
        loader = DataLoader()
        input_df = pd.DataFrame({"col1": [1, 2, 3]}, index=["a", "b", "c"])

        result = loader.load_dataframe(input_df)

        assert list(result.index) == ["a", "b", "c"]


class TestLoadExcel:
    """Tests for load_excel method (mocked)."""

    def test_load_excel_method_exists(self):
        """load_excel method should exist and be callable."""
        loader = DataLoader()

        assert hasattr(loader, "load_excel")
        assert callable(loader.load_excel)

    # Note: Excel tests are limited due to openpyxl mock
    # Full Excel testing would require actual openpyxl installation


class TestEdgeCases:
    """Tests for edge cases and boundary conditions."""

    def test_load_empty_dataframe(self):
        """load_from_source should handle empty DataFrame."""
        loader = DataLoader()
        empty_df = pd.DataFrame()

        result = loader.load_from_source(empty_df)

        assert isinstance(result, pd.DataFrame)
        assert len(result) == 0

    def test_load_dataframe_with_single_row(self):
        """load_from_source should handle single-row DataFrame."""
        loader = DataLoader()
        single_row_df = pd.DataFrame({"col1": [1]})

        result = loader.load_from_source(single_row_df)

        assert len(result) == 1

    def test_load_dataframe_with_null_values(self):
        """load_from_source should preserve null values."""
        loader = DataLoader()
        df_with_nulls = pd.DataFrame({"col1": [1, None, 3], "col2": ["a", "b", None]})

        result = loader.load_from_source(df_with_nulls)

        assert pd.isna(result.loc[1, "col1"])
        assert pd.isna(result.loc[2, "col2"])
