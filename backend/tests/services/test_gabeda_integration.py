"""
Integration tests for GabedaService with FastAPI (Story 4.5-4: AC#7).

These tests verify:
- GabedaService can be used with FastAPI dependency injection
- Service integrates correctly with backend data models
- Error handling propagates correctly through API layer

Note: These tests verify integration patterns, not a specific API endpoint.
The actual API endpoints using GabedaService will be added in Story 4.5-5.
"""
import pandas as pd
import pytest

from app.services.gabeda_service import (
    GabedaService,
    GabedaValidationError,
    get_gabeda_service,
)

# =============================================================================
# Test: FastAPI Dependency Injection Pattern (AC#7)
# =============================================================================


class TestFastAPIDependencyInjection:
    """Tests for FastAPI dependency injection pattern."""

    def test_get_gabeda_service_factory(self):
        """Test factory function creates service for dependency injection."""
        service = get_gabeda_service()

        assert isinstance(service, GabedaService)
        assert service.feature_store is not None
        assert service.executor is not None

    def test_service_reusable(self):
        """Test service can be reused across multiple calls (stateless)."""
        service = get_gabeda_service()

        # First call
        df1 = pd.DataFrame(
            {
                "transaction_datetime": ["2024-01-01"],
                "transaction_id": ["t1"],
                "product_id": ["p1"],
                "quantity": [1],
                "price_total": [100.0],
            }
        )
        result1 = service.enrich_transactions(df1, company_id="company_1")

        # Second call with different data
        df2 = pd.DataFrame(
            {
                "transaction_datetime": ["2024-02-01"],
                "transaction_id": ["t2"],
                "product_id": ["p2"],
                "quantity": [2],
                "price_total": [200.0],
            }
        )
        result2 = service.enrich_transactions(df2, company_id="company_2")

        # Both should succeed independently
        assert len(result1) == 1
        assert len(result2) == 1


# =============================================================================
# Test: Backend Data Model Integration
# =============================================================================


class TestBackendDataModelIntegration:
    """Tests for integration with backend Transaction model schema."""

    def test_enrich_transactions_matches_transaction_model_columns(self):
        """
        Test GabedaService accepts columns that match Transaction model.

        Transaction model has:
        - transaction_dt (datetime)
        - transaction_id (string)
        - product_id (string)
        - quantity (int)
        - price_total (numeric)
        - cost_total (numeric, optional)
        - customer_id (string, optional)
        """
        service = GabedaService()

        # Simulate data from Transaction model
        transaction_like_df = pd.DataFrame(
            {
                "transaction_dt": pd.to_datetime(["2024-01-15 10:30:00"]),
                "transaction_id": ["TXN-001"],
                "product_id": ["PROD-001"],
                "quantity": [5],
                "price_total": [499.95],
                "cost_total": [249.97],  # Optional
                "customer_id": ["CUST-001"],  # Optional
            }
        )

        result = service.enrich_transactions(
            df=transaction_like_df, company_id="test_company"
        )

        # Should map to gabeda column names
        assert "in_dt" in result.columns
        assert "in_trans_id" in result.columns
        assert "in_product_id" in result.columns
        assert "in_quantity" in result.columns
        assert "in_price_total" in result.columns
        assert "in_cost_total" in result.columns
        assert "in_customer_id" in result.columns

    def test_enrich_transactions_minimal_required_columns(self):
        """Test service accepts minimal required columns from backend."""
        service = GabedaService()

        # Only required columns - no optional ones
        minimal_df = pd.DataFrame(
            {
                "transaction_dt": pd.to_datetime(["2024-01-15"]),
                "transaction_id": ["TXN-001"],
                "product_id": ["PROD-001"],
                "quantity": [1],
                "price_total": [100.0],
                # No cost_total, customer_id
            }
        )

        result = service.enrich_transactions(df=minimal_df, company_id="test_company")

        # Should succeed with minimal columns
        assert "in_dt" in result.columns
        assert len(result) == 1


# =============================================================================
# Test: Error Handling for API Layer
# =============================================================================


class TestAPIErrorHandling:
    """Tests for error handling that can be caught in API layer."""

    def test_validation_error_can_be_caught_in_api(self):
        """Test GabedaValidationError can be caught for HTTP 400 response."""
        service = GabedaService()

        invalid_df = pd.DataFrame(
            {"unrelated_column": ["value"]}  # No required columns
        )

        with pytest.raises(GabedaValidationError) as exc_info:
            service.enrich_transactions(df=invalid_df, company_id="test")

        # API layer can use these attributes for error response
        error = exc_info.value
        assert hasattr(error, "message")
        assert hasattr(error, "missing_columns")
        assert len(error.missing_columns) > 0

    def test_validation_error_message_is_user_friendly(self):
        """Test error messages are suitable for API responses."""
        service = GabedaService()

        invalid_df = pd.DataFrame(
            {"transaction_datetime": ["2024-01-01"]}  # Only one column
        )

        with pytest.raises(GabedaValidationError) as exc_info:
            service.enrich_transactions(df=invalid_df, company_id="test")

        # Message should be user-friendly
        assert "Missing required columns" in str(exc_info.value)
        # Should list missing columns
        assert "in_trans_id" in str(exc_info.value.missing_columns)


# =============================================================================
# Test: Multi-Company Isolation
# =============================================================================


class TestMultiCompanyIsolation:
    """Tests for multi-company data isolation."""

    def test_different_companies_processed_independently(self):
        """Test different company_id values don't affect each other."""
        service = GabedaService()

        df = pd.DataFrame(
            {
                "transaction_datetime": ["2024-01-01"],
                "transaction_id": ["t1"],
                "product_id": ["p1"],
                "quantity": [1],
                "price_total": [100.0],
            }
        )

        # Process for company A
        result_a = service.enrich_transactions(df=df.copy(), company_id="company_a")

        # Process for company B
        result_b = service.enrich_transactions(df=df.copy(), company_id="company_b")

        # Both should succeed with same output structure
        assert len(result_a) == len(result_b)
        assert list(result_a.columns) == list(result_b.columns)


# =============================================================================
# Test: Feature Calculation Integration
# =============================================================================


class TestFeatureCalculationIntegration:
    """Tests for feature calculation with realistic data patterns."""

    def test_features_with_large_values(self):
        """Test features handle large monetary values correctly."""
        service = GabedaService()
        features = service.get_monthly_aggregation_features()

        # Simulate high-value transactions (in CLP - Chilean Peso)
        import numpy as np

        large_values = np.array([10_000_000.0, 25_000_000.0, 50_000_000.0])

        total = features["total_sales"](large_values)

        assert total == 85_000_000.0

    def test_features_with_decimal_precision(self):
        """Test features maintain decimal precision."""
        service = GabedaService()
        features = service.get_monthly_aggregation_features()

        import numpy as np

        # Values with decimals
        values = np.array([100.50, 200.75, 300.25])

        total = features["total_sales"](values)

        assert total == 601.50

    def test_avg_ticket_rounding(self):
        """Test avg_ticket rounds to 2 decimal places."""
        service = GabedaService()
        features = service.get_monthly_aggregation_features()

        # 1000.0 / 3 = 333.333...
        avg = features["avg_ticket"](1000.0, 3)

        assert avg == 333.33  # Rounded to 2 decimals


# =============================================================================
# Test: Empty/Edge Cases for API
# =============================================================================


class TestAPIEdgeCases:
    """Tests for edge cases that might occur in API usage."""

    def test_empty_dataframe_returns_empty(self):
        """Test empty DataFrame doesn't cause errors."""
        service = GabedaService()
        empty_df = pd.DataFrame()

        result = service.enrich_transactions(df=empty_df, company_id="test_company")

        assert len(result) == 0

    def test_single_row_dataframe(self):
        """Test single row DataFrame works correctly."""
        service = GabedaService()

        single_row_df = pd.DataFrame(
            {
                "transaction_datetime": ["2024-01-01"],
                "transaction_id": ["t1"],
                "product_id": ["p1"],
                "quantity": [1],
                "price_total": [100.0],
            }
        )

        result = service.enrich_transactions(
            df=single_row_df, company_id="test_company"
        )

        assert len(result) == 1

    def test_null_values_in_optional_columns(self):
        """Test null values in optional columns are handled."""
        service = GabedaService()

        df_with_nulls = pd.DataFrame(
            {
                "transaction_datetime": ["2024-01-01", "2024-01-02"],
                "transaction_id": ["t1", "t2"],
                "product_id": ["p1", "p2"],
                "quantity": [1, 2],
                "price_total": [100.0, 200.0],
                "customer_id": ["c1", None],  # Null in optional column
            }
        )

        result = service.enrich_transactions(
            df=df_with_nulls, company_id="test_company"
        )

        assert len(result) == 2
        # Null should be preserved
        assert pd.isna(result["in_customer_id"].iloc[1])
