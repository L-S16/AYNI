"""
Shared fixtures and configuration for smoke tests.

Environment Variables:
    FRONTEND_URL: Frontend deployment URL (default: production Render URL)
    BACKEND_URL: Backend deployment URL (default: production Railway URL)
    SMOKE_TEST_TIMEOUT: HTTP request timeout in seconds (default: 10)
    SMOKE_TEST_EMAIL: Test account email (default: smoketest@masmecrece.com)
    SMOKE_TEST_PASSWORD: Test account password (from GitHub Secrets)
"""

from __future__ import annotations

import os

import pytest

# Production URLs (defaults)
FRONTEND_URL = os.getenv("FRONTEND_URL", "https://ayni-frontend.onrender.com")
BACKEND_URL = os.getenv("BACKEND_URL", "https://ayni-backend-production.up.railway.app")

# Timeout for HTTP requests
TIMEOUT = float(os.getenv("SMOKE_TEST_TIMEOUT", "10"))

# Test account credentials (Story 6-0.2)
SMOKE_TEST_EMAIL = os.getenv("SMOKE_TEST_EMAIL", "smoketest@masmecrece.com")
SMOKE_TEST_PASSWORD = os.getenv("SMOKE_TEST_PASSWORD")
SMOKE_TEST_COMPANY_ID = os.getenv("SMOKE_TEST_COMPANY_ID", "1")  # Demo company ID


@pytest.fixture
def frontend_url() -> str:
    """Get frontend URL from environment or default."""
    return FRONTEND_URL


@pytest.fixture
def backend_url() -> str:
    """Get backend URL from environment or default."""
    return BACKEND_URL


@pytest.fixture
def timeout() -> float:
    """Get HTTP timeout from environment or default."""
    return TIMEOUT


@pytest.fixture
def smoke_test_email() -> str:
    """Get smoke test email from environment or default."""
    return SMOKE_TEST_EMAIL


@pytest.fixture
def smoke_test_password() -> str | None:
    """Get smoke test password from environment (GitHub Secrets)."""
    return SMOKE_TEST_PASSWORD


@pytest.fixture
def auth_credentials_configured() -> bool:
    """Check if auth credentials are configured."""
    return bool(SMOKE_TEST_PASSWORD)


@pytest.fixture
def smoke_test_company_id() -> str:
    """Get smoke test company ID from environment or default."""
    return SMOKE_TEST_COMPANY_ID
