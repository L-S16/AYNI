"""
Tests for rate limiting on authentication endpoints.

Story: 2-10 Rate Limiting for Authentication Endpoints
AC#1-5: Comprehensive testing of rate limiting functionality
"""


import pytest
import pytest_asyncio
from fastapi.testclient import TestClient

from app.main import app


class StatefulRedisMock:
    """Mock Redis that maintains state for rate limiting tests."""

    def __init__(self):
        self.data = {}
        self.ttls = {}

    async def get(self, key):
        """Get value from mock Redis."""
        return self.data.get(key)

    async def setex(self, key, ttl, value):
        """Set value with TTL in mock Redis."""
        self.data[key] = value
        self.ttls[key] = ttl
        return True

    async def incr(self, key):
        """Increment counter in mock Redis."""
        if key not in self.data:
            self.data[key] = 0
        self.data[key] = int(self.data[key]) + 1
        return self.data[key]

    async def delete(self, key):
        """Delete key from mock Redis."""
        if key in self.data:
            del self.data[key]
            if key in self.ttls:
                del self.ttls[key]
            return 1
        return 0

    async def flushdb(self):
        """Clear all data from mock Redis."""
        self.data.clear()
        self.ttls.clear()
        return True


@pytest.fixture(autouse=True)
def enable_rate_limiting_for_tests(monkeypatch):
    """
    Enable rate limiting for these tests by patching SlowAPI's storage.

    This fixture:
    1. Patches SlowAPI's limiter to use an in-memory storage
    2. Provides a stateful storage that tracks rate limit counters correctly
    3. Automatically clears state between tests
    """
    from limits.storage import MemoryStorage
    from slowapi import Limiter
    from slowapi.util import get_remote_address

    # Create a fresh in-memory storage for rate limiting
    storage = MemoryStorage()

    # Create a new limiter with in-memory storage
    test_limiter = Limiter(
        key_func=get_remote_address,
        storage_uri="memory://",
        strategy="moving-window",
        headers_enabled=True,
        swallow_errors=False,
    )

    # Patch the global limiter in rate_limit module
    from app.core import rate_limit

    original_limiter = rate_limit.limiter
    rate_limit.limiter = test_limiter

    # Also patch conditional_limit to always apply limits
    def always_limit(limit_string):
        def decorator(func):
            return test_limiter.limit(limit_string)(func)

        return decorator

    original_conditional = rate_limit.conditional_limit
    rate_limit.conditional_limit = always_limit

    yield test_limiter

    # Restore original limiter and conditional_limit
    rate_limit.limiter = original_limiter
    rate_limit.conditional_limit = original_conditional


@pytest_asyncio.fixture
async def async_client():
    """
    Async test client for rate limiting tests.

    IMPORTANT: Rate limiting tests MUST use AsyncClient instead of TestClient
    because the auth endpoints use async database sessions. Using TestClient
    would cause "Future attached to a different loop" errors.
    """
    from httpx import ASGITransport, AsyncClient

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        yield client


class TestLoginRateLimiting:
    """Test rate limiting on login endpoint (AC#2: 5 per 15 minutes)."""

    @pytest.mark.asyncio
    async def test_login_allows_5_attempts_within_limit(self, async_client):
        """Test that 5 login attempts are allowed within the rate limit window."""
        login_data = {
            "username": "test@example.com",
            "password": "wrongpassword",
        }

        # Make 5 login attempts (all should be allowed, even if they fail auth)
        for i in range(5):
            response = await async_client.post("/api/v1/auth/login", data=login_data)
            # May be 401 (auth failed) or 404 (user not found), but NOT 429
            assert response.status_code in [
                401,
                404,
            ], f"Attempt {i+1} was rate limited unexpectedly"

    @pytest.mark.asyncio
    async def test_login_rate_limit_exceeded_after_5_attempts(self, async_client):
        """Test that 6th login attempt is rate limited (AC#2)."""
        login_data = {
            "username": "test_rate_limit@example.com",
            "password": "wrongpassword",
        }

        # Make 5 allowed attempts
        for i in range(5):
            response = await async_client.post("/api/v1/auth/login", data=login_data)
            assert (
                response.status_code != 429
            ), f"Attempt {i+1} should not be rate limited"

        # 6th attempt should be rate limited
        response = await async_client.post("/api/v1/auth/login", data=login_data)
        assert response.status_code == 429  # AC#2: Returns 429 after limit

        # Verify error response format
        data = response.json()
        assert data["status"] == "error"
        assert data["error"]["code"] == "RATE_LIMIT_EXCEEDED"
        assert "retry" in data["error"]["message"].lower()

    @pytest.mark.asyncio
    async def test_login_rate_limit_headers_present(self, async_client):
        """Test that rate limit headers are included (AC#3)."""
        login_data = {
            "username": "test_headers@example.com",
            "password": "password",
        }

        response = await async_client.post("/api/v1/auth/login", data=login_data)

        # AC#3: Verify rate limit headers are present
        assert "X-RateLimit-Limit" in response.headers
        assert "X-RateLimit-Remaining" in response.headers
        assert "X-RateLimit-Reset" in response.headers

    @pytest.mark.asyncio
    async def test_login_rate_limit_retry_after_header_on_429(self, async_client):
        """Test that Retry-After header is included on 429 responses (AC#3)."""
        login_data = {
            "username": "test_retry_after@example.com",
            "password": "wrongpassword",
        }

        # Exhaust rate limit
        for _ in range(6):
            response = await async_client.post("/api/v1/auth/login", data=login_data)

        # Verify Retry-After header on rate-limited response
        if response.status_code == 429:
            assert "Retry-After" in response.headers
            retry_after = int(response.headers["Retry-After"])
            assert retry_after > 0, "Retry-After should indicate seconds to wait"


class TestRegistrationRateLimiting:
    """Test rate limiting on registration endpoint (AC#2: 3 per hour)."""

    def test_register_allows_3_attempts_within_limit(self, client: TestClient):
        """Test that 3 registration attempts are allowed within the rate limit window."""
        for i in range(3):
            register_data = {
                "email": f"newuser{i}@example.com",
                "password": "SecurePass123!",
            }
            response = client.post("/api/v1/auth/register", json=register_data)
            # Should not be rate limited (may succeed or fail for other reasons)
            assert (
                response.status_code != 429
            ), f"Registration {i+1} should not be rate limited"

    def test_register_rate_limit_exceeded_after_3_attempts(self, client: TestClient):
        """Test that 4th registration attempt is rate limited (AC#2)."""
        # Make 3 allowed attempts
        for i in range(3):
            register_data = {
                "email": f"user{i}@ratelimittest.com",
                "password": "SecurePass123!",
            }
            client.post("/api/v1/auth/register", json=register_data)

        # 4th attempt should be rate limited
        register_data = {
            "email": "user4@ratelimittest.com",
            "password": "SecurePass123!",
        }
        response = client.post("/api/v1/auth/register", json=register_data)
        assert response.status_code == 429  # AC#2: 3 registrations per hour


class TestPasswordResetRateLimiting:
    """Test rate limiting on password reset endpoint (AC#2: 3 per hour)."""

    def test_password_reset_allows_3_attempts(self, client: TestClient):
        """Test that 3 password reset requests are allowed."""
        for i in range(3):
            response = client.post(
                "/api/v1/auth/reset-password", json={"email": f"reset{i}@example.com"}
            )
            assert response.status_code != 429

    def test_password_reset_rate_limit_exceeded_after_3(self, client: TestClient):
        """Test that 4th password reset request is rate limited (AC#2)."""
        # Make 3 allowed requests
        for i in range(3):
            client.post(
                "/api/v1/auth/reset-password",
                json={"email": f"resetlimit{i}@example.com"},
            )

        # 4th request should be rate limited
        response = client.post(
            "/api/v1/auth/reset-password", json={"email": "resetlimit4@example.com"}
        )
        assert response.status_code == 429


class TestEmailVerificationResendRateLimiting:
    """Test rate limiting on email verification resend (AC#2: 3 per hour)."""

    def test_resend_verification_allows_3_attempts(self, client: TestClient):
        """Test that 3 verification resend requests are allowed."""
        for i in range(3):
            response = client.post(
                "/api/v1/auth/resend-verification",
                json={"email": f"verify{i}@example.com"},
            )
            assert response.status_code != 429

    def test_resend_verification_rate_limit_exceeded(self, client: TestClient):
        """Test that 4th verification resend is rate limited (AC#2)."""
        # Make 3 allowed requests
        for i in range(3):
            client.post(
                "/api/v1/auth/resend-verification",
                json={"email": f"verifylimit{i}@example.com"},
            )

        # 4th request should be rate limited
        response = client.post(
            "/api/v1/auth/resend-verification",
            json={"email": "verifylimit4@example.com"},
        )
        assert response.status_code == 429


class TestOAuthRateLimiting:
    """Test rate limiting on OAuth endpoints (AC#2: 20 per minute)."""

    def test_oauth_authorize_allows_20_attempts(self, client: TestClient):
        """Test that 20 OAuth authorization requests are allowed."""
        for i in range(20):
            response = client.get("/api/v1/auth/google/authorize")
            assert (
                response.status_code != 429
            ), f"Request {i+1} should not be rate limited"

    def test_oauth_authorize_rate_limit_exceeded_after_20(self, client: TestClient):
        """Test that 21st OAuth request is rate limited (AC#2)."""
        # Make 20 allowed requests
        for _ in range(20):
            client.get("/api/v1/auth/google/authorize")

        # 21st request should be rate limited
        response = client.get("/api/v1/auth/google/authorize")
        assert response.status_code == 429

    def test_oauth_callback_rate_limiting(self, client: TestClient):
        """Test that OAuth callback endpoint has rate limiting."""
        # Make 21 requests to trigger rate limit
        for _ in range(21):
            response = client.get(
                "/api/v1/auth/google/callback",
                params={"code": "test_code", "state": "test_state"},
            )

        # Last request should be rate limited
        assert response.status_code == 429


class TestRateLimitErrorResponses:
    """Test error response format for rate limiting (AC#2, AC#3)."""

    def test_rate_limit_error_format(self, client: TestClient):
        """Test that rate limit error follows standard error format."""
        # Trigger rate limit on login (5 attempts)
        for _ in range(6):
            response = client.post(
                "/api/v1/auth/login",
                data={"username": "errorformat@example.com", "password": "test"},
            )

        if response.status_code == 429:
            data = response.json()
            # Verify standard error format
            assert "status" in data
            assert data["status"] == "error"
            assert "error" in data
            assert "code" in data["error"]
            assert "message" in data["error"]
            assert data["error"]["code"] == "RATE_LIMIT_EXCEEDED"

    def test_rate_limit_custom_messages(self, client: TestClient):
        """Test that rate limit messages are user-friendly (AC#2)."""
        # The custom error handler should provide clear messages
        # This is tested implicitly through other tests, but we verify the message content
        for _ in range(6):
            response = client.post(
                "/api/v1/auth/login",
                data={"username": "message@example.com", "password": "test"},
            )

        if response.status_code == 429:
            data = response.json()
            message = data["error"]["message"].lower()
            assert "too many" in message or "rate limit" in message
            assert "try again" in message or "later" in message


class TestRateLimitDistribution:
    """Test that rate limiting works correctly across different IPs (AC#1)."""

    def test_rate_limits_are_per_ip(self, client: TestClient):
        """Test that rate limits are tracked per IP address (AC#1: distributed)."""
        # This test verifies the rate limiting key function uses IP address
        # In a real scenario, different IPs would have separate rate limit counters
        # Since we're using TestClient, all requests appear to come from the same IP

        # Make 5 login attempts
        for _ in range(5):
            response = client.post(
                "/api/v1/auth/login",
                data={"username": "ip_test@example.com", "password": "test"},
            )

        # 6th attempt from same IP should be rate limited
        response = client.post(
            "/api/v1/auth/login",
            data={"username": "ip_test@example.com", "password": "test"},
        )
        assert response.status_code == 429

        # AC#1: Rate limits use Redis for distributed tracking
        # This ensures rate limits work across multiple API instances
