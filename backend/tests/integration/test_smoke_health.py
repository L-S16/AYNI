"""
Smoke tests for health check and infrastructure endpoints.

These tests verify:
- API health endpoint responds correctly
- Database connectivity and latency
- Redis connectivity and latency

Target: < 10 seconds execution time
"""

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.fixture(scope="module")
async def async_test_client() -> AsyncClient:
    """Create async HTTP client for smoke tests"""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest.mark.smoke
@pytest.mark.asyncio
class TestHealthChecksAndInfrastructure:
    """Smoke tests for health checks and infrastructure (AC#3)"""

    async def test_basic_health_endpoint(self, async_test_client: AsyncClient):
        """Test GET /health returns 200 OK"""
        response = await async_test_client.get("/health")

        assert (
            response.status_code == 200
        ), f"Expected 200, got {response.status_code}: {response.text}"

        data = response.json()
        assert data == {"status": "healthy"}

    async def test_detailed_health_endpoint(self, async_test_client: AsyncClient):
        """Test GET /api/v1/health with database and Redis checks"""
        response = await async_test_client.get("/api/v1/health")

        # Should return 200 (healthy) or 503 (unhealthy but responding)
        assert response.status_code in [
            200,
            503,
        ], f"Expected 200 or 503, got {response.status_code}: {response.text}"

        data = response.json()

        # Verify response structure
        assert "status" in data
        assert "timestamp" in data
        assert "services" in data

        services = data["services"]

        # Verify database service
        assert "database" in services
        assert "status" in services["database"]

        if services["database"]["status"] == "healthy":
            # Database is healthy, verify latency
            assert "latency_ms" in services["database"]
            latency = services["database"]["latency_ms"]

            # Verify latency < 100ms (performance requirement from AC#3)
            assert (
                latency < 100
            ), f"Database latency {latency}ms exceeds 100ms threshold"

        # Verify Redis service
        assert "redis" in services
        assert "status" in services["redis"]

        if services["redis"]["status"] == "healthy":
            # Redis is healthy, verify latency
            assert "latency_ms" in services["redis"]
            latency = services["redis"]["latency_ms"]

            # Verify latency < 100ms (performance requirement from AC#3)
            assert latency < 100, f"Redis latency {latency}ms exceeds 100ms threshold"

    async def test_health_endpoint_accessible_without_auth(
        self, async_test_client: AsyncClient
    ):
        """Test health endpoints don't require authentication"""
        # Basic health
        response = await async_test_client.get("/health")
        assert response.status_code == 200

        # Detailed health
        response = await async_test_client.get("/api/v1/health")
        assert response.status_code in [200, 503]

        # Neither should return 401 Unauthorized
        assert response.status_code != 401
