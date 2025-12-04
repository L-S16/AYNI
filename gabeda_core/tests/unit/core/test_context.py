"""
Tests for GabedaContext - State Management

AC#2: Core Module Unit Tests
- GabedaContext initialization
- Dataset management (set_dataset, get_dataset)
- Model output storage (set_model_output, get_model_attrs, get_model_filters)

Story: 4.5-2-standalone-engine-test-suite
"""
import pandas as pd
import pytest
from gabeda.core.context import GabedaContext


class TestGabedaContextInitialization:
    """Tests for GabedaContext initialization."""

    def test_context_initialization_with_basic_config(self):
        """GabedaContext should accept a user_config dictionary."""
        user_config = {"client": "test_client", "debug": True}
        ctx = GabedaContext(user_config)

        assert ctx.user_config["client"] == "test_client"
        assert ctx.user_config["debug"] is True
        assert "test_client" in ctx.run_id
        assert len(ctx.datasets) == 0
        assert len(ctx.models) == 0
        assert len(ctx.history) == 0

    def test_context_initialization_with_empty_config(self):
        """GabedaContext should handle empty config."""
        ctx = GabedaContext({})

        assert ctx.user_config == {}
        assert "unknown" in ctx.run_id
        assert len(ctx.datasets) == 0

    def test_config_is_immutable_copy(self):
        """User config should be copied, not referenced."""
        original_config = {"key": "original_value"}
        ctx = GabedaContext(original_config)

        # Modify original config
        original_config["key"] = "modified_value"

        # Context should still have original value
        assert ctx.user_config["key"] == "original_value"


class TestDatasetManagement:
    """Tests for dataset storage and retrieval."""

    @pytest.fixture
    def ctx(self):
        """Create a fresh context for each test."""
        return GabedaContext({"client": "test"})

    @pytest.fixture
    def sample_df(self):
        """Create a sample DataFrame."""
        return pd.DataFrame(
            {
                "in_dt": pd.to_datetime(["2024-01-15", "2024-01-16"]),
                "in_quantity": [5, 3],
                "in_price_total": [25000, 15000],
            }
        )

    def test_set_dataset_stores_dataframe(self, ctx, sample_df):
        """set_dataset should store a DataFrame by name."""
        ctx.set_dataset("test_data", sample_df)

        assert "test_data" in ctx.datasets
        assert ctx.datasets["test_data"].equals(sample_df)

    def test_get_dataset_retrieves_dataframe(self, ctx, sample_df):
        """get_dataset should retrieve a stored DataFrame."""
        ctx.set_dataset("test_data", sample_df)

        retrieved = ctx.get_dataset("test_data")

        assert retrieved is not None
        assert retrieved.equals(sample_df)

    def test_get_dataset_returns_none_for_missing(self, ctx):
        """get_dataset should return None for non-existent datasets."""
        result = ctx.get_dataset("nonexistent")

        assert result is None

    def test_set_dataset_ignores_none(self, ctx):
        """set_dataset should not store None values."""
        ctx.set_dataset("null_data", None)

        assert "null_data" not in ctx.datasets

    def test_set_dataset_records_history(self, ctx, sample_df):
        """set_dataset should record action in history."""
        ctx.set_dataset("test_data", sample_df)

        assert len(ctx.history) == 1
        assert ctx.history[0]["action"] == "set_dataset"
        assert ctx.history[0]["name"] == "test_data"
        assert ctx.history[0]["shape"] == sample_df.shape

    def test_list_datasets(self, ctx, sample_df):
        """list_datasets should return all dataset names."""
        ctx.set_dataset("data1", sample_df)
        ctx.set_dataset("data2", sample_df.copy())

        datasets = ctx.list_datasets()

        assert "data1" in datasets
        assert "data2" in datasets
        assert len(datasets) == 2


class TestModelOutputManagement:
    """Tests for model output storage and retrieval."""

    @pytest.fixture
    def ctx(self):
        """Create a fresh context for each test."""
        return GabedaContext({"client": "test"})

    @pytest.fixture
    def sample_filters_df(self):
        """Create sample filters DataFrame."""
        return pd.DataFrame(
            {
                "row_id": [0, 1, 2],
                "is_high_value": [True, False, True],
                "margin_pct": [15.5, 8.2, 22.1],
            }
        )

    @pytest.fixture
    def sample_attrs_df(self):
        """Create sample attributes DataFrame."""
        return pd.DataFrame(
            {
                "product_id": ["PROD-A", "PROD-B"],
                "total_revenue": [100000, 75000],
                "avg_quantity": [5.5, 3.2],
            }
        )

    def test_set_model_output_with_filters(self, ctx, sample_filters_df):
        """set_model_output should store filters DataFrame."""
        outputs = {
            "input_dataset_name": "raw_data",
            "filters": sample_filters_df,
            "exec_fltrs": ["is_high_value", "margin_pct"],
        }
        ctx.set_model_output("test_model", outputs)

        # Model should be recorded
        assert "test_model" in ctx.models

        # Filters should be stored with proper naming
        filters = ctx.get_model_filters("test_model")
        assert filters is not None
        assert "row_id" in filters.columns
        assert "is_high_value" in filters.columns

    def test_set_model_output_with_attrs(self, ctx, sample_attrs_df):
        """set_model_output should store attributes DataFrame."""
        outputs = {
            "input_dataset_name": "raw_data",
            "attrs": sample_attrs_df,
            "exec_attrs": ["total_revenue", "avg_quantity"],
        }
        ctx.set_model_output("test_model", outputs)

        attrs = ctx.get_model_attrs("test_model")
        assert attrs is not None
        assert "product_id" in attrs.columns
        assert "total_revenue" in attrs.columns

    def test_get_model_output_retrieves_full_info(self, ctx, sample_attrs_df):
        """get_model_output should return complete model info."""
        outputs = {
            "input_dataset_name": "raw_data",
            "attrs": sample_attrs_df,
            "exec_attrs": ["total_revenue"],
        }
        ctx.set_model_output("test_model", outputs)

        model_info = ctx.get_model_output("test_model")

        assert model_info is not None
        assert "outputs" in model_info
        assert "timestamp" in model_info
        assert model_info["input_dataset_name"] == "raw_data"

    def test_get_model_input_pattern(self, ctx):
        """get_dataset should resolve '{model}_input' pattern."""
        input_df = pd.DataFrame({"col": [1, 2, 3]})
        ctx.set_dataset("preprocessed", input_df)

        outputs = {
            "input_dataset_name": "preprocessed",
            "filters": pd.DataFrame({"row_id": [0, 1], "f1": [True, False]}),
            "exec_fltrs": ["f1"],
        }
        ctx.set_model_output("my_model", outputs)

        # Should resolve my_model_input -> preprocessed
        resolved = ctx.get_dataset("my_model_input")
        assert resolved is not None
        assert resolved.equals(input_df)

    def test_list_models(self, ctx, sample_attrs_df):
        """list_models should return all model names."""
        ctx.set_model_output(
            "model1",
            {"input_dataset_name": "data", "attrs": sample_attrs_df, "exec_attrs": []},
        )
        ctx.set_model_output(
            "model2",
            {"input_dataset_name": "data", "attrs": sample_attrs_df, "exec_attrs": []},
        )

        models = ctx.list_models()

        assert "model1" in models
        assert "model2" in models
        assert len(models) == 2


class TestExecutionSummary:
    """Tests for execution summary methods."""

    def test_get_execution_summary(self):
        """get_execution_summary should return complete state."""
        ctx = GabedaContext({"client": "summary_test"})
        df = pd.DataFrame({"col": [1, 2, 3]})
        ctx.set_dataset("data", df)

        summary = ctx.get_execution_summary()

        assert summary["run_id"] is not None
        assert summary["total_datasets"] == 1
        assert "data" in summary["datasets"]
        assert summary["total_models"] == 0
        assert summary["execution_steps"] == 1

    def test_repr(self):
        """__repr__ should show context state."""
        ctx = GabedaContext({"client": "test"})

        repr_str = repr(ctx)

        assert "GabedaContext" in repr_str
        assert "datasets=0" in repr_str
        assert "models=0" in repr_str
