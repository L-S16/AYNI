"""
gabeda_core Test Configuration

This conftest.py sets up PYTHONPATH and provides shared fixtures
for testing gabeda_core in isolation from FastAPI/backend dependencies.

KNOWN ISSUES (to be fixed in Story 4.5-3):
1. matplotlib unused import in groupby.py:10 - mocked here
2. openpyxl missing from backend venv - mocked here

These mocks allow testing without installing additional dependencies.
"""
import sys
from pathlib import Path
from unittest.mock import MagicMock

# =============================================================================
# DEPENDENCY MOCKS (Workarounds for missing/unused dependencies)
# These will be removed in Story 4.5-3 when dependencies are fixed
# =============================================================================

# Mock matplotlib BEFORE any gabeda imports (unused import in groupby.py:10)
matplotlib_mock = MagicMock()
matplotlib_mock.pylab = MagicMock()
matplotlib_mock.pylab.f = MagicMock()
sys.modules["matplotlib"] = matplotlib_mock
sys.modules["matplotlib.pylab"] = matplotlib_mock.pylab

# Mock openpyxl (used by export module, not in backend venv)
openpyxl_mock = MagicMock()
openpyxl_mock.worksheet = MagicMock()
openpyxl_mock.worksheet.worksheet = MagicMock()
openpyxl_mock.worksheet.worksheet.Worksheet = MagicMock()
openpyxl_mock.styles = MagicMock()
openpyxl_mock.utils = MagicMock()
sys.modules["openpyxl"] = openpyxl_mock
sys.modules["openpyxl.worksheet"] = openpyxl_mock.worksheet
sys.modules["openpyxl.worksheet.worksheet"] = openpyxl_mock.worksheet.worksheet
sys.modules["openpyxl.styles"] = openpyxl_mock.styles
sys.modules["openpyxl.utils"] = openpyxl_mock.utils

# =============================================================================
# PYTHONPATH Setup (AC#1: Tests execute with PYTHONPATH pointing to /gabeda_core/src)
# =============================================================================

# Get the gabeda_core root directory (parent of tests/)
GABEDA_ROOT = Path(__file__).parent.parent
SRC_PATH = GABEDA_ROOT / "src"
TESTS_PATH = GABEDA_ROOT / "tests"
FIXTURES_PATH = TESTS_PATH / "fixtures"

# Add src to Python path for imports
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

# NOW we can import pytest and other deps
import pandas as pd
import pytest


# Verify no FastAPI/backend dependencies are imported
def _check_no_backend_dependencies():
    """Ensure no FastAPI or backend dependencies are available."""
    forbidden = ["fastapi", "sqlalchemy", "starlette", "celery", "redis"]
    imported = set(sys.modules.keys())
    violations = [pkg for pkg in forbidden if pkg in imported]
    if violations:
        raise ImportError(
            f"Backend dependencies found in test environment: {violations}. "
            "Tests must run in isolation from backend."
        )


# =============================================================================
# Fixtures Path
# =============================================================================


@pytest.fixture(scope="session")
def fixtures_path() -> Path:
    """Return path to test fixtures directory."""
    return FIXTURES_PATH


@pytest.fixture(scope="session")
def gabeda_root() -> Path:
    """Return path to gabeda_core root directory."""
    return GABEDA_ROOT


@pytest.fixture(scope="session")
def src_path() -> Path:
    """Return path to gabeda_core src directory."""
    return SRC_PATH


# =============================================================================
# Sample Data Fixtures (AC#6)
# =============================================================================


@pytest.fixture(scope="session")
def valid_transactions_df() -> pd.DataFrame:
    """Sample DataFrame with all required columns - valid input."""
    return pd.DataFrame(
        {
            "in_dt": pd.to_datetime(
                ["2024-01-15", "2024-01-15", "2024-01-16", "2024-01-17", "2024-01-18"]
            ),
            "in_trans_id": ["T001", "T002", "T003", "T004", "T005"],
            "in_product_id": ["PROD-A", "PROD-B", "PROD-A", "PROD-C", "PROD-B"],
            "in_quantity": [5, 3, 2, 10, 7],
            "in_price_total": [25000, 15000, 10000, 50000, 35000],
            "in_customer_id": ["CUST-1", "CUST-2", "CUST-1", "CUST-3", "CUST-2"],
            "in_category": ["Retail", "Wholesale", "Retail", "Retail", "Wholesale"],
        }
    )


@pytest.fixture(scope="session")
def partial_transactions_df() -> pd.DataFrame:
    """Sample DataFrame with only required columns - tests inference."""
    return pd.DataFrame(
        {
            "in_dt": pd.to_datetime(["2024-01-15", "2024-01-16", "2024-01-17"]),
            "in_trans_id": ["T001", "T002", "T003"],
            "in_product_id": ["PROD-A", "PROD-B", "PROD-C"],
            "in_quantity": [5, 3, 8],
            "in_price_total": [25000, 15000, 40000],
        }
    )


@pytest.fixture(scope="session")
def invalid_transactions_df() -> pd.DataFrame:
    """Sample DataFrame with invalid data - tests validation errors."""
    return pd.DataFrame(
        {
            "in_dt": ["2024-01-15", "invalid-date", "2024-01-16", None, "2024-01-17"],
            "in_trans_id": [
                "T001",
                "T001",
                "T003",
                "T004",
                None,
            ],  # duplicate T001, null
            "in_product_id": ["PROD-A", "PROD-B", None, "PROD-D", "PROD-E"],  # null
            "in_quantity": [5, -3, 0, 10, 7],  # negative, zero
            "in_price_total": [
                25000,
                None,
                10000,
                "invalid",
                35000,
            ],  # null, non-numeric
        }
    )


@pytest.fixture(scope="session")
def minimal_config() -> dict:
    """Minimal configuration for testing."""
    return {
        "data_in": None,
        "model": "test_model",
        "group_by": None,
        "output_cols": [],
    }


@pytest.fixture(scope="session")
def sample_user_config() -> dict:
    """Sample user configuration matching gabeda pattern."""
    return {
        "models_folder": "models",
        "default_float": 0.0,
        "verbose": False,
        "debug": False,
    }


# =============================================================================
# Module Import Helpers
# =============================================================================


@pytest.fixture(scope="session")
def gabeda_core_module():
    """Import and return the gabeda core module classes."""
    from gabeda.core import constants
    from gabeda.core.config import ConfigManager
    from gabeda.core.context import GabedaContext

    return {
        "GabedaContext": GabedaContext,
        "ConfigManager": ConfigManager,
        "constants": constants,
    }


@pytest.fixture(scope="session")
def gabeda_execution_module():
    """Import and return the gabeda execution module classes."""
    from gabeda.execution.calculator import FeatureCalculator
    from gabeda.execution.groupby import GroupByProcessor

    return {
        "GroupByProcessor": GroupByProcessor,
        "FeatureCalculator": FeatureCalculator,
    }


@pytest.fixture(scope="session")
def gabeda_preprocessing_module():
    """Import and return the gabeda preprocessing module classes."""
    from gabeda.preprocessing.loaders import DataLoader
    from gabeda.preprocessing.schema import SchemaProcessor
    from gabeda.preprocessing.synthetic import SyntheticEnricher
    from gabeda.preprocessing.validators import DataValidator

    return {
        "DataLoader": DataLoader,
        "DataValidator": DataValidator,
        "SchemaProcessor": SchemaProcessor,
        "SyntheticEnricher": SyntheticEnricher,
    }


@pytest.fixture(scope="session")
def gabeda_features_module():
    """Import and return the gabeda features module classes."""
    from gabeda.features.resolver import DependencyResolver
    from gabeda.features.store import FeatureStore

    return {
        "DependencyResolver": DependencyResolver,
        "FeatureStore": FeatureStore,
    }


# =============================================================================
# Test Markers
# =============================================================================


def pytest_configure(config):
    """Configure pytest markers."""
    config.addinivalue_line(
        "markers", "slow: marks tests as slow (deselect with '-m \"not slow\"')"
    )
    config.addinivalue_line("markers", "integration: marks tests as integration tests")
    config.addinivalue_line(
        "markers", "critical: marks tests as critical (4-case logic, etc.)"
    )
    config.addinivalue_line(
        "markers", "matplotlib_required: marks tests that require matplotlib"
    )


# =============================================================================
# Test Discovery Verification
# =============================================================================


def pytest_collection_modifyitems(session, config, items):
    """Log import errors during collection for documentation."""
    # This hook helps track which tests fail due to imports
    for item in items:
        # Mark critical tests for 4-case logic
        if "groupby_cases" in item.name or "4_case" in item.name.lower():
            item.add_marker(pytest.mark.critical)
