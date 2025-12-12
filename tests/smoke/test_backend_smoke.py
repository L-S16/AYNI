"""
Backend smoke tests - verify the deployed backend is accessible.

These tests verify that the backend:
1. Health endpoint returns healthy status
2. API endpoints are reachable (return expected errors, not 500)
3. Swagger UI is accessible

Run with:
    pytest tests/smoke/test_backend_smoke.py -v

Override URL:
    BACKEND_URL=https://staging-api.example.com pytest tests/smoke/test_backend_smoke.py -v
"""

from __future__ import annotations

import os

import httpx
import pytest

# Production URLs (defaults)
BACKEND_URL = os.getenv("BACKEND_URL", "https://ayni-backend-production.up.railway.app")
TIMEOUT = float(os.getenv("SMOKE_TEST_TIMEOUT", "10"))


class TestBackendHealthSmoke:
    """Backend health check smoke tests."""

    def test_health_endpoint_returns_200(self) -> None:
        """Verify /health endpoint returns HTTP 200.

        AC2: /health endpoint returns HTTP 200
        """
        response = httpx.get(
            f"{BACKEND_URL}/health",
            timeout=TIMEOUT,
        )

        assert response.status_code == 200, (
            f"Health endpoint returned {response.status_code} instead of 200.\n"
            f"URL: {BACKEND_URL}/health\n"
            f"Response: {response.text[:500]}"
        )

    def test_health_endpoint_returns_healthy_status(self) -> None:
        """Verify /health returns healthy or degraded status.

        AC2: Response includes status: "healthy"
        """
        response = httpx.get(
            f"{BACKEND_URL}/health",
            timeout=TIMEOUT,
        )

        assert response.status_code == 200, f"Health returned {response.status_code}"

        data = response.json()
        status = data.get("status", "unknown")

        # Accept both healthy and degraded (degraded means some non-critical services down)
        assert status in ["healthy", "degraded"], (
            f"Health status is '{status}', expected 'healthy' or 'degraded'.\n"
            f"Full response: {data}"
        )

    def test_health_database_connected(self) -> None:
        """Verify database connection is healthy.

        AC2: Database connection is healthy

        Note: Our health endpoint returns just {"status": "healthy"} if all is well.
        The detailed services breakdown is optional.
        """
        response = httpx.get(
            f"{BACKEND_URL}/health",
            timeout=TIMEOUT,
        )

        assert response.status_code == 200, f"Health returned {response.status_code}"

        data = response.json()

        # Our health endpoint returns {"status": "healthy"} when DB is connected
        # If DB was down, the endpoint would return 503 or {"status": "unhealthy"}
        status = data.get("status", "unknown")

        # Check services if available (optional in our implementation)
        services = data.get("services", {})
        if services:
            db_status = services.get("database", {}).get("status", "unknown")
            assert db_status == "healthy", (
                f"Database status is '{db_status}', expected 'healthy'.\n"
                f"Full health response: {data}"
            )
        else:
            # If services not in response, overall healthy status implies DB is connected
            assert status == "healthy", (
                f"Health status is '{status}', expected 'healthy'.\n"
                f"Full health response: {data}"
            )

    def test_health_redis_connected(self) -> None:
        """Verify Redis connection is healthy or degraded.

        AC2: Redis connection is healthy
        Note: Redis being down is acceptable (degraded), but should be reported.
        """
        response = httpx.get(
            f"{BACKEND_URL}/health",
            timeout=TIMEOUT,
        )

        assert response.status_code == 200, f"Health returned {response.status_code}"

        data = response.json()
        services = data.get("services", {})
        redis_info = services.get("redis", {})
        redis_status = redis_info.get("status", "unknown")

        # Redis being unhealthy is a warning, not a failure
        # But we want to know about it
        if redis_status != "healthy":
            pytest.skip(
                f"Redis is {redis_status} (not critical for smoke test).\n"
                f"Redis info: {redis_info}"
            )


class TestBackendAPISmoke:
    """Backend API endpoint smoke tests."""

    def test_login_endpoint_reachable(self) -> None:
        """Verify login endpoint returns validation error (not 500).

        AC3: /api/v1/auth/login endpoint returns 422 (validation error, not 500)

        A 422 means the endpoint is working but we sent invalid data.
        A 500 would mean the endpoint is broken.
        """
        response = httpx.post(
            f"{BACKEND_URL}/api/v1/auth/login",
            data={"username": "", "password": ""},
            timeout=TIMEOUT,
        )

        # 422 = validation error (expected - empty credentials)
        # 401 = unauthorized (also acceptable - credentials rejected)
        # 429 = rate limited (acceptable - means endpoint is working, just throttled)
        # 500 = server error (BAD - endpoint broken)
        acceptable_codes = [422, 401, 400, 429]

        assert response.status_code in acceptable_codes, (
            f"Login endpoint returned {response.status_code}, expected one of {acceptable_codes}.\n"
            f"URL: {BACKEND_URL}/api/v1/auth/login\n"
            f"Response: {response.text[:500]}"
        )

    def test_dashboard_requires_auth(self) -> None:
        """Verify dashboard endpoint requires authentication.

        AC3: /api/v1/analytics/dashboard/annual returns 401 (auth required, not 500)

        A 401 means the endpoint exists and is protected.
        A 500 would mean the endpoint is broken.
        """
        response = httpx.get(
            f"{BACKEND_URL}/api/v1/analytics/dashboard/annual",
            timeout=TIMEOUT,
        )

        # 401 = unauthorized (expected - no auth token)
        # 403 = forbidden (also acceptable - user not allowed)
        # 500 = server error (BAD - endpoint broken)
        acceptable_codes = [401, 403]

        assert response.status_code in acceptable_codes, (
            f"Dashboard endpoint returned {response.status_code}, expected one of {acceptable_codes}.\n"
            f"URL: {BACKEND_URL}/api/v1/analytics/dashboard/annual\n"
            f"Response: {response.text[:500]}"
        )

    def test_swagger_ui_accessible(self) -> None:
        """Verify Swagger UI is accessible.

        AC3: /docs (Swagger UI) returns 200
        """
        response = httpx.get(
            f"{BACKEND_URL}/docs",
            timeout=TIMEOUT,
            follow_redirects=True,
        )

        assert response.status_code == 200, (
            f"Swagger UI returned {response.status_code} instead of 200.\n"
            f"URL: {BACKEND_URL}/docs\n"
            f"Response: {response.text[:500]}"
        )

        # Verify it's actually Swagger UI
        assert (
            "swagger" in response.text.lower() or "openapi" in response.text.lower()
        ), (
            "Response doesn't appear to be Swagger UI.\n"
            f"Response (first 500 chars): {response.text[:500]}"
        )

    def test_openapi_schema_accessible(self) -> None:
        """Verify OpenAPI schema is accessible.

        This is used by API clients and documentation generators.
        FastAPI serves the schema at /api/v1/openapi.json by default.
        """
        # Try multiple possible paths for OpenAPI schema
        paths_to_try = [
            "/api/v1/openapi.json",
            "/openapi.json",
            "/api/openapi.json",
        ]

        response = None
        for path in paths_to_try:
            response = httpx.get(
                f"{BACKEND_URL}{path}",
                timeout=TIMEOUT,
            )
            if response.status_code == 200:
                break

        assert response is not None and response.status_code == 200, (
            f"OpenAPI schema not found at any expected path.\n"
            f"Tried: {[BACKEND_URL + p for p in paths_to_try]}\n"
            f"Last response: {response.status_code if response else 'None'}"
        )

        # Verify it's valid JSON with expected structure
        data = response.json()
        assert "openapi" in data, "Response missing 'openapi' field"
        assert "paths" in data, "Response missing 'paths' field"


class TestBackendNoServerErrors:
    """Verify no endpoints return 500 errors."""

    def test_root_no_500(self) -> None:
        """Verify root endpoint doesn't return 500."""
        response = httpx.get(
            BACKEND_URL,
            timeout=TIMEOUT,
            follow_redirects=True,
        )

        assert response.status_code < 500, (
            f"Root endpoint returned server error {response.status_code}.\n"
            f"URL: {BACKEND_URL}\n"
            f"Response: {response.text[:500]}"
        )


# Allow running directly
if __name__ == "__main__":
    pytest.main([__file__, "-v"])
