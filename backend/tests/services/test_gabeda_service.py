"""
Unit tests for GabedaService (Story 4.5-4: Create Backend Integration Layer).

Tests cover:
- Service initialization (AC#2)
- Hardcoded feature calculations (AC#3)
- Column mapping (AC#4)
- Error handling (AC#5)
- Empty DataFrame handling
- Feature calculation accuracy

Note: These are pure Python tests that don't require database access.
"""
import numpy as np
import pandas as pd
import pytest

from app.services.gabeda_service import (
    DEFAULT_COLUMN_MAPPING,
    INFERABLE_COLUMNS,
    REQUIRED_COLUMNS,
    GabedaProcessingError,
    GabedaService,
    GabedaValidationError,
    get_gabeda_service,
)

# =============================================================================
# Test Fixtures
# =============================================================================


@pytest.fixture
def gabeda_service():
    """Create a GabedaService instance for testing."""
    return GabedaService()


@pytest.fixture
def sample_transaction_df():
    """
    Create sample transaction DataFrame with backend column names.
    Mimics data from the transactions table.
    """
    return pd.DataFrame(
        {
            "transaction_datetime": pd.to_datetime(
                ["2024-01-01", "2024-01-01", "2024-01-02", "2024-01-02"]
            ),
            "transaction_id": ["t1", "t1", "t2", "t3"],  # t1 appears twice
            "product_id": ["p1", "p2", "p1", "p3"],
            "quantity": [1, 2, 3, 1],
            "price_total": [100.0, 200.0, 300.0, 150.0],
            "customer_id": ["c1", "c1", "c2", None],  # Optional, with None
        }
    )


@pytest.fixture
def gabeda_format_df():
    """
    Create sample DataFrame already in gabeda_core column format.
    """
    return pd.DataFrame(
        {
            "in_dt": pd.to_datetime(["2024-01-01", "2024-01-02"]),
            "in_trans_id": ["t1", "t2"],
            "in_product_id": ["p1", "p2"],
            "in_quantity": [1, 2],
            "in_price_total": [100.0, 200.0],
        }
    )


@pytest.fixture
def minimal_df():
    """DataFrame with only required columns in backend format."""
    return pd.DataFrame(
        {
            "transaction_datetime": ["2024-01-01"],
            "transaction_id": ["t1"],
            "product_id": ["p1"],
            "quantity": [1],
            "price_total": [100.0],
        }
    )


# =============================================================================
# Test: Service Initialization (AC#2)
# =============================================================================


class TestGabedaServiceInitialization:
    """Tests for GabedaService initialization (AC#2)."""

    def test_gabeda_service_initialization(self):
        """Test service creates without errors."""
        service = GabedaService()

        # Verify all components are initialized
        assert service.feature_store is not None
        assert service.detector is not None
        assert service.analyzer is not None
        assert service.calculator is not None
        assert service.groupby_processor is not None
        assert service.executor is not None
        assert service.resolver is not None

    def test_get_gabeda_service_factory(self):
        """Test factory function returns valid service."""
        service = get_gabeda_service()
        assert isinstance(service, GabedaService)

    def test_service_methods_exist(self, gabeda_service):
        """Verify required methods exist."""
        assert hasattr(gabeda_service, "enrich_transactions")
        assert hasattr(gabeda_service, "get_aggregates")
        assert hasattr(gabeda_service, "get_monthly_aggregation_features")
        assert hasattr(gabeda_service, "build_model_config")


# =============================================================================
# Test: Feature Definitions (AC#3)
# =============================================================================


class TestHardcodedFeatureDefinitions:
    """Tests for hardcoded feature definitions (AC#3)."""

    def test_monthly_features_returned(self, gabeda_service):
        """Test monthly aggregation features are returned as dict."""
        features = gabeda_service.get_monthly_aggregation_features()

        assert isinstance(features, dict)
        assert "total_sales" in features
        assert "total_transactions" in features
        assert "avg_ticket" in features
        assert "total_quantity" in features
        assert "unique_products" in features
        assert "unique_customers" in features

    def test_feature_total_sales(self, gabeda_service):
        """Test total_sales calculation."""
        features = gabeda_service.get_monthly_aggregation_features()
        price_total = np.array([100.0, 200.0, 300.0])

        result = features["total_sales"](price_total)

        assert result == 600.0

    def test_feature_total_sales_empty_array(self, gabeda_service):
        """Test total_sales with empty array."""
        features = gabeda_service.get_monthly_aggregation_features()
        price_total = np.array([])

        result = features["total_sales"](price_total)

        assert result == 0.0

    def test_feature_total_transactions(self, gabeda_service):
        """Test total_transactions counts unique IDs."""
        features = gabeda_service.get_monthly_aggregation_features()
        trans_id = np.array(["t1", "t2", "t3", "t1"])  # t1 appears twice

        result = features["total_transactions"](trans_id)

        assert result == 3  # 3 unique transactions

    def test_feature_avg_ticket(self, gabeda_service):
        """Test avg_ticket calculation."""
        features = gabeda_service.get_monthly_aggregation_features()

        result = features["avg_ticket"](600.0, 3)

        assert result == 200.0

    def test_feature_avg_ticket_division_by_zero(self, gabeda_service):
        """Test avg_ticket handles division by zero."""
        features = gabeda_service.get_monthly_aggregation_features()

        result = features["avg_ticket"](100.0, 0)

        assert result == 0.0

    def test_feature_total_quantity(self, gabeda_service):
        """Test total_quantity calculation."""
        features = gabeda_service.get_monthly_aggregation_features()
        quantity = np.array([1, 2, 3, 4])

        result = features["total_quantity"](quantity)

        assert result == 10.0

    def test_feature_unique_products(self, gabeda_service):
        """Test unique_products counts unique IDs."""
        features = gabeda_service.get_monthly_aggregation_features()
        product_id = np.array(["p1", "p1", "p2", "p3"])

        result = features["unique_products"](product_id)

        assert result == 3  # 3 unique products

    def test_feature_unique_customers_with_nan(self, gabeda_service):
        """Test unique_customers handles NaN values."""
        features = gabeda_service.get_monthly_aggregation_features()
        customer_id = np.array(["c1", "c2", "c1", None, np.nan])

        result = features["unique_customers"](customer_id)

        assert result == 2  # c1 and c2, ignoring None/NaN

    def test_feature_unique_customers_all_nan(self, gabeda_service):
        """Test unique_customers with all NaN values."""
        features = gabeda_service.get_monthly_aggregation_features()
        customer_id = np.array([None, np.nan, None])

        result = features["unique_customers"](customer_id)

        assert result == 0


# =============================================================================
# Test: Column Mapping (AC#4)
# =============================================================================


class TestColumnMapping:
    """Tests for column mapping (AC#4)."""

    def test_column_mapping_backend_to_gabeda(
        self, gabeda_service, sample_transaction_df
    ):
        """Test columns are renamed correctly from backend format."""
        mapped_df = gabeda_service._map_columns(sample_transaction_df)

        assert "in_dt" in mapped_df.columns
        assert "in_trans_id" in mapped_df.columns
        assert "in_product_id" in mapped_df.columns
        assert "in_quantity" in mapped_df.columns
        assert "in_price_total" in mapped_df.columns
        assert "in_customer_id" in mapped_df.columns

        # Original column names should not exist
        assert "transaction_datetime" not in mapped_df.columns
        assert "transaction_id" not in mapped_df.columns

    def test_column_mapping_preserves_data(self, gabeda_service, sample_transaction_df):
        """Test column mapping preserves data values."""
        original_values = sample_transaction_df["price_total"].tolist()
        mapped_df = gabeda_service._map_columns(sample_transaction_df)

        assert mapped_df["in_price_total"].tolist() == original_values

    def test_column_mapping_custom_override(self, gabeda_service):
        """Test custom column mapping overrides defaults."""
        df = pd.DataFrame(
            {
                "my_datetime": ["2024-01-01"],
                "my_trans": ["t1"],
                "product_id": ["p1"],
                "quantity": [1],
                "price_total": [100.0],
            }
        )
        custom_mapping = {
            "my_datetime": "in_dt",
            "my_trans": "in_trans_id",
        }

        mapped_df = gabeda_service._map_columns(df, custom_mapping)

        assert "in_dt" in mapped_df.columns
        assert "in_trans_id" in mapped_df.columns

    def test_column_mapping_missing_required_raises_error(self, gabeda_service):
        """Test missing required columns raises GabedaValidationError."""
        df = pd.DataFrame(
            {
                "transaction_datetime": ["2024-01-01"],
                # Missing: transaction_id, product_id, quantity, price_total
            }
        )

        with pytest.raises(GabedaValidationError) as exc_info:
            gabeda_service._map_columns(df)

        assert "Missing required columns" in str(exc_info.value)
        assert len(exc_info.value.missing_columns) == 4

    def test_column_mapping_optional_columns_not_required(
        self, gabeda_service, minimal_df
    ):
        """Test optional columns don't cause errors when missing."""
        # minimal_df doesn't have customer_id
        mapped_df = gabeda_service._map_columns(minimal_df)

        # Should succeed without customer_id
        assert "in_dt" in mapped_df.columns
        assert "in_customer_id" not in mapped_df.columns

    def test_default_column_mapping_constants(self):
        """Test DEFAULT_COLUMN_MAPPING constant is properly defined."""
        assert "transaction_datetime" in DEFAULT_COLUMN_MAPPING
        assert "transaction_dt" in DEFAULT_COLUMN_MAPPING  # Alternative name
        assert DEFAULT_COLUMN_MAPPING["transaction_datetime"] == "in_dt"

    def test_required_columns_constant(self):
        """Test REQUIRED_COLUMNS constant."""
        assert "in_dt" in REQUIRED_COLUMNS
        assert "in_trans_id" in REQUIRED_COLUMNS
        assert "in_product_id" in REQUIRED_COLUMNS
        assert "in_quantity" in REQUIRED_COLUMNS
        assert "in_price_total" in REQUIRED_COLUMNS

    def test_inferable_columns_constant(self):
        """Test INFERABLE_COLUMNS constant."""
        assert "in_cost_unit" in INFERABLE_COLUMNS
        assert "in_cost_total" in INFERABLE_COLUMNS


# =============================================================================
# Test: Error Handling (AC#5)
# =============================================================================


class TestErrorHandling:
    """Tests for error handling (AC#5)."""

    def test_gabeda_validation_error_attributes(self):
        """Test GabedaValidationError has correct attributes."""
        error = GabedaValidationError(
            message="Test message", missing_columns=["col1", "col2"]
        )

        assert error.message == "Test message"
        assert error.missing_columns == ["col1", "col2"]
        assert str(error) == "Test message"

    def test_gabeda_validation_error_default_missing_columns(self):
        """Test GabedaValidationError defaults missing_columns to empty list."""
        error = GabedaValidationError(message="Test")

        assert error.missing_columns == []

    def test_gabeda_processing_error_attributes(self):
        """Test GabedaProcessingError has correct attributes."""
        original = ValueError("Original error")
        error = GabedaProcessingError(
            message="Processing failed", original_error=original
        )

        assert error.message == "Processing failed"
        assert error.original_error is original
        assert str(error) == "Processing failed"

    def test_gabeda_processing_error_no_original(self):
        """Test GabedaProcessingError without original error."""
        error = GabedaProcessingError(message="Test")

        assert error.original_error is None


# =============================================================================
# Test: enrich_transactions Method (AC#2, AC#5)
# =============================================================================


class TestEnrichTransactions:
    """Tests for enrich_transactions method."""

    def test_enrich_transactions_success(self, gabeda_service, sample_transaction_df):
        """Test successful transaction enrichment."""
        result = gabeda_service.enrich_transactions(
            df=sample_transaction_df, company_id="test_company"
        )

        # Should return DataFrame with gabeda columns
        assert isinstance(result, pd.DataFrame)
        assert len(result) == len(sample_transaction_df)
        assert "in_dt" in result.columns
        assert "in_trans_id" in result.columns
        assert "in_price_total" in result.columns

    def test_enrich_transactions_empty_df(self, gabeda_service):
        """Test empty DataFrame returns empty result gracefully."""
        empty_df = pd.DataFrame()

        result = gabeda_service.enrich_transactions(
            df=empty_df, company_id="test_company"
        )

        assert isinstance(result, pd.DataFrame)
        assert len(result) == 0

    def test_enrich_transactions_missing_columns(self, gabeda_service):
        """Test missing columns raises GabedaValidationError."""
        invalid_df = pd.DataFrame(
            {
                "transaction_datetime": ["2024-01-01"],
                # Missing required columns
            }
        )

        with pytest.raises(GabedaValidationError):
            gabeda_service.enrich_transactions(df=invalid_df, company_id="test_company")

    def test_enrich_transactions_with_custom_mapping(self, gabeda_service):
        """Test enrichment with custom column mapping."""
        df = pd.DataFrame(
            {
                "my_date": ["2024-01-01"],
                "my_trans": ["t1"],
                "product_id": ["p1"],
                "quantity": [1],
                "price_total": [100.0],
            }
        )
        custom_mapping = {
            "my_date": "in_dt",
            "my_trans": "in_trans_id",
        }

        result = gabeda_service.enrich_transactions(
            df=df, company_id="test_company", mapping_config=custom_mapping
        )

        assert "in_dt" in result.columns
        assert "in_trans_id" in result.columns

    def test_enrich_transactions_preserves_row_count(
        self, gabeda_service, sample_transaction_df
    ):
        """Test enrichment preserves row count."""
        original_rows = len(sample_transaction_df)

        result = gabeda_service.enrich_transactions(
            df=sample_transaction_df, company_id="test_company"
        )

        assert len(result) == original_rows


# =============================================================================
# Test: build_model_config Method
# =============================================================================


class TestBuildModelConfig:
    """Tests for build_model_config method."""

    def test_build_model_config_structure(self, gabeda_service):
        """Test model config has correct structure."""
        features = gabeda_service.get_monthly_aggregation_features()

        config = gabeda_service.build_model_config(
            model_name="monthly_stats",
            features=features,
            group_by=["in_product_id"],
        )

        assert config["model_name"] == "monthly_stats"
        assert "features" in config
        assert config["output_cols"] == list(features.keys())
        assert config["group_by"] == ["in_product_id"]
        assert config["in_cols"] == REQUIRED_COLUMNS

    def test_build_model_config_custom_input_columns(self, gabeda_service):
        """Test model config with custom input columns."""
        features = gabeda_service.get_monthly_aggregation_features()

        config = gabeda_service.build_model_config(
            model_name="test",
            features=features,
            group_by=["in_product_id"],
            input_columns=["in_dt", "in_price_total"],
        )

        assert config["in_cols"] == ["in_dt", "in_price_total"]


# =============================================================================
# Test: Feature Calculations Accuracy
# =============================================================================


class TestFeatureCalculationsAccuracy:
    """Integration tests for feature calculation accuracy."""

    def test_feature_calculations_with_real_data(self, gabeda_service):
        """Test all features compute correct values with sample data."""
        features = gabeda_service.get_monthly_aggregation_features()

        # Sample data
        price_total = np.array([100.0, 200.0, 300.0, 150.0])
        trans_id = np.array(["t1", "t2", "t3", "t1"])  # t1 duplicate
        product_id = np.array(["p1", "p1", "p2", "p3"])
        quantity = np.array([1, 2, 3, 1])
        customer_id = np.array(["c1", "c2", "c1", None])

        # Calculate features
        total_sales = features["total_sales"](price_total)
        total_trans = features["total_transactions"](trans_id)
        avg_ticket = features["avg_ticket"](total_sales, total_trans)
        total_qty = features["total_quantity"](quantity)
        unique_prod = features["unique_products"](product_id)
        unique_cust = features["unique_customers"](customer_id)

        # Verify calculations
        assert total_sales == 750.0
        assert total_trans == 3
        assert avg_ticket == 250.0
        assert total_qty == 7.0
        assert unique_prod == 3
        assert unique_cust == 2
