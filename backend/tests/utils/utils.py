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
