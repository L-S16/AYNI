import random
import string
import uuid

from httpx import AsyncClient

from app.core.config import settings


def random_lower_string() -> str:
    return "".join(random.choices(string.ascii_lowercase, k=32))


def random_email() -> str:
    """Generate a guaranteed unique email address using UUID."""
    unique_id = uuid.uuid4().hex[:12]  # Use first 12 chars of UUID
    return f"test-{unique_id}@example.com"


def test_email(test_name: str) -> str:
    """
    Generate a test-specific email with random suffix for traceability.

    Format: {test_name}_{random_3_digits}@example.com

    Examples:
        - test_email("newuser") -> "newuser_847@example.com"
        - test_email("login") -> "login_293@example.com"

    This approach provides:
    - Traceability: Email prefix identifies which test created it
    - Uniqueness: Random suffix prevents collisions between test runs
    - Pattern matching: Cleanup scripts can target @example.com domain

    IMPORTANT: When adding new test_name prefixes, update the cleanup script:
    - File: scripts/cleanup_test_data.py
    - Variable: test_name_prefixes list
    This ensures the cleanup script can safely delete only test emails.

    Args:
        test_name: Descriptive name for the test (e.g., "newuser", "login", "reset")

    Returns:
        Email address in format: {test_name}_{random_digits}@example.com
    """
    random_suffix = random.randint(100, 999)
    return f"{test_name}_{random_suffix}@example.com"


async def get_superuser_token_headers(client: AsyncClient) -> dict[str, str]:
    """Get authentication headers for superuser (async)."""
    # Use manually created test user (brownbullforest@gmail.com)
    # This bypasses async/sync fixture initialization issues
    login_data = {
        "username": "brownbullforest@gmail.com",
        "password": "password.123",
    }
    r = await client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data=login_data,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    tokens = r.json()
    a_token = tokens["access_token"]
    headers = {"Authorization": f"Bearer {a_token}"}
    return headers
