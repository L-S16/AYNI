"""
GabedaService: Backend integration layer for gabeda_core analytics engine.

Story 4.5-4: Create Backend Integration Layer
- Wraps gabeda_core components for FastAPI backend usage
- Uses hardcoded features approach (see docs/gabeda-core/execution-approaches.md)
- Provides clean API for transaction enrichment

Main Entry Points:
- GabedaService.enrich_transactions() - Process raw transactions through the engine
- GabedaService.get_aggregates() - Retrieve calculated aggregation results
- GabedaService.get_monthly_aggregation_features() - Get hardcoded feature definitions

Dependencies:
- gabeda-core (local package from ../gabeda_core)
- pandas, numpy (via gabeda-core)
"""
from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

import numpy as np
import pandas as pd

# gabeda_core imports (installed as local package via pyproject.toml)
from gabeda import (
    DependencyResolver,
    FeatureAnalyzer,
    FeatureCalculator,
    FeatureStore,
    FeatureTypeDetector,
    GabedaContext,
    GroupByProcessor,
    ModelExecutor,
    constants,
)

if TYPE_CHECKING:
    from collections.abc import Callable

logger = logging.getLogger(__name__)


# =============================================================================
# Custom Exceptions (AC#5)
# =============================================================================


class GabedaProcessingError(Exception):
    """Raised when gabeda_core processing fails."""

    def __init__(self, message: str, original_error: Exception | None = None):
        """Initialize with user-friendly message and optional original exception."""
        self.message = message
        self.original_error = original_error
        super().__init__(self.message)


class GabedaValidationError(Exception):
    """Raised when input validation fails before gabeda_core processing."""

    def __init__(self, message: str, missing_columns: list[str] | None = None):
        """Initialize with validation error details."""
        self.message = message
        self.missing_columns = missing_columns or []
        super().__init__(self.message)


# =============================================================================
# Column Mapping Configuration (AC#4)
# =============================================================================

# Map backend transaction columns to gabeda_core expected column names
# Backend column -> gabeda_core column
DEFAULT_COLUMN_MAPPING: dict[str, str] = {
    "transaction_datetime": "in_dt",
    "transaction_dt": "in_dt",  # Alternative name used in backend
    "transaction_id": "in_trans_id",
    "product_id": "in_product_id",
    "quantity": "in_quantity",
    "price_total": "in_price_total",
    "cost_total": "in_cost_total",  # Optional
    "customer_id": "in_customer_id",  # Optional
    "category": "in_category",  # Optional
}

# Required columns for gabeda_core processing (from gabeda.constants)
REQUIRED_COLUMNS: list[str] = constants.REQUIRED_COLUMNS

# Inferable columns that gabeda_core can calculate if missing
INFERABLE_COLUMNS: list[str] = [
    "in_cost_unit",
    "in_cost_total",
    "in_price_unit",
    "in_discount_total",
    "in_commission_total",
    "in_margin",
]


# =============================================================================
# GabedaService Class (AC#2)
# =============================================================================


class GabedaService:
    """
    Wrapper service for gabeda_core analytics engine.

    Provides a clean interface for:
    - Enriching raw transactions with calculated features
    - Defining hardcoded aggregation features
    - Getting aggregated results for dashboards

    Usage:
        service = GabedaService()
        enriched_df = service.enrich_transactions(
            df=raw_transactions,
            company_id="company_123",
            mapping_config={"custom_col": "in_dt"}
        )

    Architecture Notes:
        - Uses hardcoded features approach (not Feature Store files)
        - All features defined in Python for direct control and debugging
        - Features version-controlled with backend code
    """

    def __init__(self) -> None:
        """
        Initialize GabedaService with required gabeda_core components.

        Components initialized:
        - FeatureStore: Feature definition storage (used for hardcoded approach)
        - FeatureTypeDetector: Detects feature types (filter/attribute)
        - FeatureAnalyzer: Analyzes feature dependencies
        - FeatureCalculator: Executes feature calculations
        - GroupByProcessor: Handles 4-case logic processing
        - ModelExecutor: Orchestrates model execution
        - DependencyResolver: Resolves feature execution order
        """
        logger.info("Initializing GabedaService with gabeda_core components")

        try:
            # Initialize gabeda_core components
            self.feature_store = FeatureStore()
            self.detector = FeatureTypeDetector()
            self.analyzer = FeatureAnalyzer(self.feature_store, self.detector)
            self.calculator = FeatureCalculator()
            self.groupby_processor = GroupByProcessor(self.calculator, self.detector)
            self.executor = ModelExecutor(self.analyzer, self.groupby_processor)
            self.resolver = DependencyResolver(self.feature_store)

            logger.info("GabedaService initialized successfully")

        except Exception as e:
            logger.error(f"Failed to initialize GabedaService: {e!s}")
            raise GabedaProcessingError(
                message="Failed to initialize gabeda_core engine",
                original_error=e,
            ) from e

    # =========================================================================
    # Hardcoded Feature Definitions (AC#3)
    # =========================================================================

    def get_monthly_aggregation_features(self) -> dict[str, Callable[..., Any]]:
        """
        Define monthly aggregation features (hardcoded approach).

        Returns:
            dict mapping feature names to calculation functions

        Feature definitions:
        - total_sales: Sum of all sales revenue
        - total_transactions: Count of unique transactions
        - avg_ticket: Average transaction value (handles division by zero)
        - total_quantity: Sum of all quantities sold
        - unique_products: Count of unique products sold
        - unique_customers: Count of unique customers

        Note:
            Functions use numpy for efficient array operations.
            Feature signatures match gabeda_core's expected format.
        """

        def total_sales(price_total: np.ndarray) -> float:
            """Sum of all sales revenue (price_total)."""
            return float(np.sum(price_total))

        def total_transactions(trans_id: np.ndarray) -> int:
            """Count of unique transactions."""
            return len(np.unique(trans_id))

        def avg_ticket(
            total_sales_value: float, total_transactions_value: int
        ) -> float:
            """
            Average transaction value.

            Handles edge case:
            - Returns 0.0 if total_transactions is 0 (division by zero)
            """
            if total_transactions_value == 0:
                return 0.0
            return round(total_sales_value / total_transactions_value, 2)

        def total_quantity(quantity: np.ndarray) -> float:
            """Total units sold (sum of quantities)."""
            return float(np.sum(quantity))

        def unique_products(product_id: np.ndarray) -> int:
            """Count of unique products sold."""
            return len(np.unique(product_id))

        def unique_customers(customer_id: np.ndarray) -> int:
            """Count of unique customers (handles NaN values)."""
            # Filter out NaN/None values before counting unique
            valid_ids = customer_id[~pd.isna(customer_id)]
            if len(valid_ids) == 0:
                return 0
            return len(np.unique(valid_ids))

        return {
            "total_sales": total_sales,
            "total_transactions": total_transactions,
            "avg_ticket": avg_ticket,
            "total_quantity": total_quantity,
            "unique_products": unique_products,
            "unique_customers": unique_customers,
        }

    def get_daily_aggregation_features(self) -> dict[str, Callable[..., Any]]:
        """
        Define daily aggregation features.

        Returns same features as monthly - granularity handled by group_by.
        """
        # Same features, different group_by key
        return self.get_monthly_aggregation_features()

    # =========================================================================
    # Column Mapping (AC#4)
    # =========================================================================

    def _map_columns(
        self,
        df: pd.DataFrame,
        mapping_config: dict[str, str] | None = None,
    ) -> pd.DataFrame:
        """
        Map backend columns to gabeda_core expected column names.

        Args:
            df: Input DataFrame with backend column names
            mapping_config: Optional custom column mapping (overrides defaults)

        Returns:
            DataFrame with standardized gabeda_core column names

        Raises:
            GabedaValidationError: If required columns are missing
        """
        # Merge custom mapping with defaults (custom takes priority)
        column_mapping = {**DEFAULT_COLUMN_MAPPING}
        if mapping_config:
            column_mapping.update(mapping_config)

        # Create a copy to avoid modifying original
        result_df = df.copy()

        # Track which columns were mapped
        mapped_columns: list[str] = []

        # Apply column mappings
        for backend_col, gabeda_col in column_mapping.items():
            if backend_col in result_df.columns:
                result_df = result_df.rename(columns={backend_col: gabeda_col})
                mapped_columns.append(gabeda_col)

        logger.debug(f"Mapped columns: {mapped_columns}")

        # Validate required columns exist after mapping
        missing_required = [
            col for col in REQUIRED_COLUMNS if col not in result_df.columns
        ]

        if missing_required:
            logger.error(
                f"Missing required columns after mapping: {missing_required}",
                extra={"mapped_columns": mapped_columns},
            )
            raise GabedaValidationError(
                message=f"Missing required columns: {', '.join(missing_required)}",
                missing_columns=missing_required,
            )

        # Handle optional columns - fill with defaults if missing
        for col in INFERABLE_COLUMNS:
            if col not in result_df.columns:
                # gabeda_core will infer these or they'll be NaN
                logger.debug(f"Optional column {col} not present - will be inferred")

        return result_df

    def _validate_data(self, df: pd.DataFrame) -> None:
        """
        Validate DataFrame before processing.

        Args:
            df: DataFrame to validate

        Raises:
            GabedaValidationError: If validation fails
        """
        if df.empty:
            logger.warning("Input DataFrame is empty")
            return

        # Check for required columns
        missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
        if missing:
            raise GabedaValidationError(
                message=f"Missing required columns: {', '.join(missing)}",
                missing_columns=missing,
            )

        # Check for null values in required columns
        for col in REQUIRED_COLUMNS:
            if col in df.columns:
                null_count = df[col].isna().sum()
                if null_count > 0:
                    logger.warning(
                        f"Column {col} has {null_count} null values",
                        extra={"column": col, "null_count": int(null_count)},
                    )

    # =========================================================================
    # Core Processing Methods (AC#2)
    # =========================================================================

    def enrich_transactions(
        self,
        df: pd.DataFrame,
        company_id: str,
        mapping_config: dict[str, str] | None = None,
    ) -> pd.DataFrame:
        """
        Enrich raw transactions with calculated features.

        This method:
        1. Maps backend columns to gabeda_core format
        2. Validates required columns exist
        3. Initializes gabeda context with data
        4. Returns DataFrame ready for aggregation

        Args:
            df: Raw transaction DataFrame from backend
            company_id: Company ID for tenant context (used in logging)
            mapping_config: Optional custom column mapping

        Returns:
            DataFrame with enriched columns ready for aggregation

        Raises:
            GabedaValidationError: If input validation fails
            GabedaProcessingError: If gabeda_core processing fails
        """
        logger.info(
            f"Starting transaction enrichment for company_id={company_id}",
            extra={
                "company_id": company_id,
                "input_rows": len(df),
                "input_columns": list(df.columns),
            },
        )

        # Handle empty DataFrame gracefully
        if df.empty:
            logger.warning("Empty DataFrame provided - returning empty result")
            return df

        try:
            # Step 1: Map columns to gabeda_core format
            mapped_df = self._map_columns(df, mapping_config)

            # Step 2: Validate data
            self._validate_data(mapped_df)

            # Step 3: Create gabeda context for this company
            user_config = {
                "client": company_id,
                "data_schema": {},  # No schema enforcement for backend integration
            }
            context = GabedaContext(user_config=user_config)

            # Step 4: Store preprocessed data in context
            context.set_dataset("preprocessed", mapped_df)

            logger.info(
                f"Transaction enrichment completed for company_id={company_id}",
                extra={
                    "company_id": company_id,
                    "output_rows": len(mapped_df),
                    "output_columns": list(mapped_df.columns),
                },
            )

            return mapped_df

        except GabedaValidationError:
            # Re-raise validation errors as-is
            raise

        except Exception as e:
            logger.error(
                f"Transaction enrichment failed for company_id={company_id}: {e!s}",
                extra={"company_id": company_id, "error": str(e)},
                exc_info=True,
            )
            raise GabedaProcessingError(
                message=f"Failed to enrich transactions: {e!s}",
                original_error=e,
            ) from e

    def get_aggregates(
        self,
        context: GabedaContext,
        model_name: str,
    ) -> pd.DataFrame:
        """
        Retrieve calculated aggregation results from context.

        Args:
            context: GabedaContext containing model outputs
            model_name: Name of the model to retrieve results for

        Returns:
            DataFrame with aggregated results (attrs_df)

        Raises:
            GabedaProcessingError: If model outputs not found
        """
        logger.debug(f"Retrieving aggregates for model: {model_name}")

        try:
            attrs_df = context.get_model_attrs(model_name)

            if attrs_df is None:
                raise GabedaProcessingError(
                    message=f"No aggregates found for model: {model_name}"
                )

            logger.debug(
                f"Retrieved {len(attrs_df)} aggregate rows for model: {model_name}"
            )
            return attrs_df

        except GabedaProcessingError:
            raise

        except Exception as e:
            logger.error(f"Failed to retrieve aggregates: {e!s}")
            raise GabedaProcessingError(
                message=f"Failed to retrieve aggregates for model {model_name}",
                original_error=e,
            ) from e

    def build_model_config(
        self,
        model_name: str,
        features: dict[str, Callable[..., Any]],
        group_by: list[str],
        input_columns: list[str] | None = None,
    ) -> dict[str, Any]:
        """
        Build configuration dict for model execution.

        Args:
            model_name: Name for this model configuration
            features: Dict of feature name -> calculation function
            group_by: List of columns to group by
            input_columns: Optional list of input columns (auto-detected if None)

        Returns:
            cfg_model dict ready for executor
        """
        if input_columns is None:
            input_columns = REQUIRED_COLUMNS.copy()

        return {
            "model_name": model_name,
            "features": features,
            "output_cols": list(features.keys()),
            "group_by": group_by,
            "in_cols": input_columns,
        }


# =============================================================================
# Module-Level Factory Function
# =============================================================================


def get_gabeda_service() -> GabedaService:
    """
    Factory function to get GabedaService instance.

    For use with FastAPI dependency injection:
        @router.get("/analytics")
        def get_analytics(service: GabedaService = Depends(get_gabeda_service)):
            ...

    Returns:
        GabedaService instance
    """
    return GabedaService()
