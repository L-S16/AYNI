from unittest.mock import patch

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app import crud
from app.core.config import settings
from app.core.security import verify_password
from app.models import Tenant, UserCreate
from app.utils import generate_password_reset_token
from tests.utils.utils import random_email, random_lower_string


@pytest.mark.asyncio
async def test_get_access_token(
    async_client: AsyncClient,
    async_db_session_init,  # noqa: ARG001
) -> None:
    login_data = {
        "username": settings.FIRST_SUPERUSER,
        "password": settings.FIRST_SUPERUSER_PASSWORD,
    }
    r = await async_client.post(
        f"{settings.API_V1_STR}/login/access-token", data=login_data
    )
    tokens = r.json()
    assert r.status_code == 200
    assert "access_token" in tokens
    assert tokens["access_token"]


@pytest.mark.asyncio
async def test_get_access_token_incorrect_password(
    async_client: AsyncClient,
    async_db_session_init,  # noqa: ARG001
) -> None:
    login_data = {
        "username": settings.FIRST_SUPERUSER,
        "password": "incorrect",
    }
    r = await async_client.post(
        f"{settings.API_V1_STR}/login/access-token", data=login_data
    )
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_use_access_token(
    async_client: AsyncClient, async_superuser_token_headers: dict[str, str]
) -> None:
    r = await async_client.post(
        f"{settings.API_V1_STR}/login/test-token",
        headers=async_superuser_token_headers,
    )
    result = r.json()
    assert r.status_code == 200
    assert "email" in result


@pytest.mark.asyncio
async def test_recovery_password(
    async_client: AsyncClient, async_normal_user_token_headers: dict[str, str]
) -> None:
    with (
        patch("app.api.routes.login.send_email", return_value=None),
        patch("app.core.config.settings.SMTP_HOST", "smtp.example.com"),
        patch("app.core.config.settings.SMTP_USER", "admin@example.com"),
    ):
        email = "test@example.com"
        r = await async_client.post(
            f"{settings.API_V1_STR}/password-recovery/{email}",
            headers=async_normal_user_token_headers,
        )
        assert r.status_code == 200
        assert r.json() == {"message": "Password recovery email sent"}


@pytest.mark.asyncio
async def test_recovery_password_user_not_exits(
    async_client: AsyncClient, async_normal_user_token_headers: dict[str, str]
) -> None:
    email = "jVgQr@example.com"
    r = await async_client.post(
        f"{settings.API_V1_STR}/password-recovery/{email}",
        headers=async_normal_user_token_headers,
    )
    assert r.status_code == 404


@pytest.mark.asyncio
async def test_reset_password(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    # Ensure tenant exists for the user
    result = await async_db.execute(select(Tenant).limit(1))
    tenant = result.scalar_one_or_none()
    if not tenant:
        tenant = Tenant()
        async_db.add(tenant)
        await async_db.commit()
        await async_db.refresh(tenant)

    email = random_email()
    password = random_lower_string()
    new_password = random_lower_string()

    user_create = UserCreate(
        email=email,
        full_name="Test User",
        password=password,
        is_active=True,
        is_superuser=False,
    )
    user = await crud.create_user(session=async_db, user_create=user_create)

    # Assign tenant to user
    user.tenant_id = tenant.id
    async_db.add(user)
    await async_db.commit()
    await async_db.refresh(user)

    token = generate_password_reset_token(email=email)

    # Get authentication headers by logging in
    login_data = {"username": email, "password": password}
    r = await async_client.post(
        f"{settings.API_V1_STR}/login/access-token", data=login_data
    )
    response = r.json()
    auth_token = response["access_token"]
    headers = {"Authorization": f"Bearer {auth_token}"}

    data = {"new_password": new_password, "token": token}

    r = await async_client.post(
        f"{settings.API_V1_STR}/reset-password/",
        headers=headers,
        json=data,
    )

    assert r.status_code == 200
    assert r.json() == {"message": "Password updated successfully"}

    await async_db.refresh(user)
    assert verify_password(new_password, user.hashed_password)


@pytest.mark.asyncio
async def test_reset_password_invalid_token(
    async_client: AsyncClient, async_superuser_token_headers: dict[str, str]
) -> None:
    data = {"new_password": "changethis", "token": "invalid"}
    r = await async_client.post(
        f"{settings.API_V1_STR}/reset-password/",
        headers=async_superuser_token_headers,
        json=data,
    )
    response = r.json()

    assert "detail" in response
    assert r.status_code == 400
    assert response["detail"] == "Invalid token"


@pytest.mark.asyncio
async def test_login_inactive_user(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """Test login with inactive user account."""
    # Create inactive user
    email = random_email()
    password = random_lower_string()
    user_create = UserCreate(
        email=email,
        password=password,
    )
    user = await crud.create_user(session=async_db, user_create=user_create)

    # Manually set user as inactive
    user.is_active = False
    async_db.add(user)
    await async_db.commit()

    # Try to login
    login_data = {"username": email, "password": password}
    r = await async_client.post(
        f"{settings.API_V1_STR}/login/access-token", data=login_data
    )
    assert r.status_code == 400
    assert r.json()["detail"] == "Inactive user"


@pytest.mark.asyncio
async def test_reset_password_user_not_found(
    async_client: AsyncClient, async_superuser_token_headers: dict[str, str]
) -> None:
    """Test reset password with non-existent user email."""
    fake_email = "nonexistent@example.com"
    token = generate_password_reset_token(email=fake_email)

    data = {"new_password": "newpassword123", "token": token}
    r = await async_client.post(
        f"{settings.API_V1_STR}/reset-password/",
        headers=async_superuser_token_headers,
        json=data,
    )
    assert r.status_code == 404
    assert "does not exist" in r.json()["detail"]


@pytest.mark.asyncio
async def test_reset_password_inactive_user(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """Test reset password with inactive user."""
    email = random_email()
    password = random_lower_string()
    user_create = UserCreate(
        email=email,
        password=password,
    )
    user = await crud.create_user(session=async_db, user_create=user_create)

    # Manually set user as inactive
    user.is_active = False
    async_db.add(user)
    await async_db.commit()

    token = generate_password_reset_token(email=email)

    data = {"new_password": "newpassword123", "token": token}
    r = await async_client.post(
        f"{settings.API_V1_STR}/reset-password/",
        json=data,
    )
    assert r.status_code == 400
    assert r.json()["detail"] == "Inactive user"


@pytest.mark.asyncio
async def test_password_recovery_html_content(
    async_client: AsyncClient,
    async_superuser_token_headers: dict[str, str],
) -> None:
    """Test HTML password recovery endpoint (superuser only)."""
    with (
        patch("app.api.routes.login.send_email", return_value=None),
        patch("app.core.config.settings.SMTP_HOST", "smtp.example.com"),
        patch("app.core.config.settings.SMTP_USER", "admin@example.com"),
    ):
        email = settings.FIRST_SUPERUSER

        r = await async_client.post(
            f"{settings.API_V1_STR}/password-recovery-html-content/{email}",
            headers=async_superuser_token_headers,
        )
        assert r.status_code == 200
        # Should return HTML content
        assert "text/html" in r.headers["content-type"]


@pytest.mark.asyncio
async def test_password_recovery_html_content_user_not_found(
    async_client: AsyncClient,
    async_superuser_token_headers: dict[str, str],
) -> None:
    """Test HTML password recovery with non-existent user."""
    email = "nonexistent@example.com"

    r = await async_client.post(
        f"{settings.API_V1_STR}/password-recovery-html-content/{email}",
        headers=async_superuser_token_headers,
    )
    assert r.status_code == 404
    assert "does not exist" in r.json()["detail"]
