import uuid
from unittest.mock import patch

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app import crud
from app.core.config import settings
from app.core.security import verify_password
from app.models import User, UserCreate
from tests.utils.utils import random_email, random_lower_string


@pytest.mark.asyncio
async def test_get_users_superuser_me(
    async_client: AsyncClient, async_superuser_token_headers: dict[str, str]
) -> None:
    r = await async_client.get(
        f"{settings.API_V1_STR}/users/me", headers=async_superuser_token_headers
    )
    current_user = r.json()
    assert current_user
    assert current_user["is_active"] is True
    assert current_user["is_superuser"]
    assert current_user["email"] == settings.FIRST_SUPERUSER


@pytest.mark.asyncio
async def test_get_users_normal_user_me(
    async_client: AsyncClient, async_normal_user_token_headers: dict[str, str]
) -> None:
    r = await async_client.get(
        f"{settings.API_V1_STR}/users/me", headers=async_normal_user_token_headers
    )
    current_user = r.json()
    assert current_user
    assert current_user["is_active"] is True
    assert current_user["is_superuser"] is False
    assert current_user["email"] == settings.EMAIL_TEST_USER


@pytest.mark.asyncio
async def test_create_user_new_email(
    async_client: AsyncClient,
    async_superuser_token_headers: dict[str, str],
    async_db: AsyncSession,
) -> None:
    with (
        patch("app.api.routes.users.send_email", return_value=None),
        patch("app.core.config.settings.SMTP_HOST", "smtp.example.com"),
        patch("app.core.config.settings.SMTP_USER", "admin@example.com"),
    ):
        username = random_email()
        password = random_lower_string()
        data = {"email": username, "password": password}
        r = await async_client.post(
            f"{settings.API_V1_STR}/users/",
            headers=async_superuser_token_headers,
            json=data,
        )
        assert 200 <= r.status_code < 300
        created_user = r.json()
        user = await crud.get_user_by_email(session=async_db, email=username)
        assert user
        assert user.email == created_user["email"]


@pytest.mark.asyncio
async def test_get_existing_user(
    async_client: AsyncClient,
    async_superuser_token_headers: dict[str, str],
    async_db: AsyncSession,
) -> None:
    username = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=username, password=password)
    user = await crud.create_user(session=async_db, user_create=user_in)
    user_id = user.id
    r = await async_client.get(
        f"{settings.API_V1_STR}/users/{user_id}",
        headers=async_superuser_token_headers,
    )
    assert 200 <= r.status_code < 300
    api_user = r.json()
    existing_user = await crud.get_user_by_email(session=async_db, email=username)
    assert existing_user
    assert existing_user.email == api_user["email"]


@pytest.mark.asyncio
async def test_get_existing_user_current_user(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    from app.models import Tenant, UserRole

    # Ensure tenant exists for the user
    result = await async_db.execute(select(Tenant).limit(1))
    tenant = result.scalar_one_or_none()
    if not tenant:
        tenant = Tenant()
        async_db.add(tenant)
        await async_db.commit()
        await async_db.refresh(tenant)

    username = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=username, password=password)
    user = await crud.create_user(session=async_db, user_create=user_in)

    # Assign tenant and MANAGER role to user (required to access GET /users/{user_id})
    user.tenant_id = tenant.id
    user.role = (
        UserRole.MANAGER
    )  # User needs at least MANAGER role to access the endpoint
    async_db.add(user)
    await async_db.commit()
    await async_db.refresh(user)
    user_id = user.id

    login_data = {
        "username": username,
        "password": password,
    }
    r = await async_client.post(
        f"{settings.API_V1_STR}/login/access-token", data=login_data
    )
    tokens = r.json()
    a_token = tokens["access_token"]
    headers = {"Authorization": f"Bearer {a_token}"}

    r = await async_client.get(
        f"{settings.API_V1_STR}/users/{user_id}",
        headers=headers,
    )
    assert 200 <= r.status_code < 300
    api_user = r.json()
    existing_user = await crud.get_user_by_email(session=async_db, email=username)
    assert existing_user
    assert existing_user.email == api_user["email"]


@pytest.mark.asyncio
async def test_get_existing_user_permissions_error(
    async_client: AsyncClient, async_normal_user_token_headers: dict[str, str]
) -> None:
    r = await async_client.get(
        f"{settings.API_V1_STR}/users/{uuid.uuid4()}",
        headers=async_normal_user_token_headers,
    )
    assert r.status_code == 403
    response = r.json()
    assert (
        response["detail"]
        == "Insufficient permissions. Required roles: ['owner', 'manager']"
    )


@pytest.mark.asyncio
async def test_create_user_existing_username(
    async_client: AsyncClient,
    async_superuser_token_headers: dict[str, str],
    async_db: AsyncSession,
) -> None:
    username = random_email()
    # username = email
    password = random_lower_string()
    user_in = UserCreate(email=username, password=password)
    await crud.create_user(session=async_db, user_create=user_in)
    data = {"email": username, "password": password}
    r = await async_client.post(
        f"{settings.API_V1_STR}/users/",
        headers=async_superuser_token_headers,
        json=data,
    )
    created_user = r.json()
    assert r.status_code == 400
    assert "_id" not in created_user


@pytest.mark.asyncio
async def test_create_user_by_normal_user(
    async_client: AsyncClient, async_normal_user_token_headers: dict[str, str]
) -> None:
    username = random_email()
    password = random_lower_string()
    data = {"email": username, "password": password}
    r = await async_client.post(
        f"{settings.API_V1_STR}/users/",
        headers=async_normal_user_token_headers,
        json=data,
    )
    assert r.status_code == 403


@pytest.mark.asyncio
async def test_retrieve_users(
    async_client: AsyncClient,
    async_superuser_token_headers: dict[str, str],
    async_db: AsyncSession,
) -> None:
    username = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=username, password=password)
    await crud.create_user(session=async_db, user_create=user_in)

    username2 = random_email()
    password2 = random_lower_string()
    user_in2 = UserCreate(email=username2, password=password2)
    await crud.create_user(session=async_db, user_create=user_in2)

    r = await async_client.get(
        f"{settings.API_V1_STR}/users/", headers=async_superuser_token_headers
    )
    all_users = r.json()

    assert len(all_users["data"]) > 1
    assert "count" in all_users
    for item in all_users["data"]:
        assert "email" in item


@pytest.mark.asyncio
async def test_update_user_me(
    async_client: AsyncClient,
    async_normal_user_token_headers: dict[str, str],
    async_db: AsyncSession,
) -> None:
    full_name = "Updated Name"
    email = random_email()
    data = {"full_name": full_name, "email": email}
    r = await async_client.patch(
        f"{settings.API_V1_STR}/users/me",
        headers=async_normal_user_token_headers,
        json=data,
    )
    assert r.status_code == 200
    updated_user = r.json()
    assert updated_user["email"] == email
    assert updated_user["full_name"] == full_name

    user_query = select(User).where(User.email == email)
    result = await async_db.execute(user_query)
    user_db = result.scalar_one_or_none()
    assert user_db
    assert user_db.email == email
    assert user_db.full_name == full_name


@pytest.mark.asyncio
async def test_update_password_me(
    async_client: AsyncClient,
    async_superuser_token_headers: dict[str, str],
    async_db: AsyncSession,
) -> None:
    new_password = random_lower_string()
    data = {
        "current_password": settings.FIRST_SUPERUSER_PASSWORD,
        "new_password": new_password,
    }
    r = await async_client.patch(
        f"{settings.API_V1_STR}/users/me/password",
        headers=async_superuser_token_headers,
        json=data,
    )
    assert r.status_code == 200
    updated_user = r.json()
    assert updated_user["message"] == "Password updated successfully"

    user_query = select(User).where(User.email == settings.FIRST_SUPERUSER)
    result = await async_db.execute(user_query)
    user_db = result.scalar_one_or_none()
    assert user_db
    assert user_db.email == settings.FIRST_SUPERUSER
    assert verify_password(new_password, user_db.hashed_password)

    # Revert to the old password to keep consistency in test
    old_data = {
        "current_password": new_password,
        "new_password": settings.FIRST_SUPERUSER_PASSWORD,
    }
    r = await async_client.patch(
        f"{settings.API_V1_STR}/users/me/password",
        headers=async_superuser_token_headers,
        json=old_data,
    )
    await async_db.refresh(user_db)

    assert r.status_code == 200
    assert verify_password(settings.FIRST_SUPERUSER_PASSWORD, user_db.hashed_password)


@pytest.mark.asyncio
async def test_update_password_me_incorrect_password(
    async_client: AsyncClient, async_superuser_token_headers: dict[str, str]
) -> None:
    new_password = random_lower_string()
    data = {"current_password": new_password, "new_password": new_password}
    r = await async_client.patch(
        f"{settings.API_V1_STR}/users/me/password",
        headers=async_superuser_token_headers,
        json=data,
    )
    assert r.status_code == 400
    updated_user = r.json()
    assert updated_user["detail"] == "Incorrect password"


@pytest.mark.asyncio
async def test_update_user_me_email_exists(
    async_client: AsyncClient,
    async_normal_user_token_headers: dict[str, str],
    async_db: AsyncSession,
) -> None:
    username = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=username, password=password)
    user = await crud.create_user(session=async_db, user_create=user_in)

    data = {"email": user.email}
    r = await async_client.patch(
        f"{settings.API_V1_STR}/users/me",
        headers=async_normal_user_token_headers,
        json=data,
    )
    assert r.status_code == 409
    assert r.json()["detail"] == "User with this email already exists"


@pytest.mark.asyncio
async def test_update_password_me_same_password_error(
    async_client: AsyncClient, async_superuser_token_headers: dict[str, str]
) -> None:
    data = {
        "current_password": settings.FIRST_SUPERUSER_PASSWORD,
        "new_password": settings.FIRST_SUPERUSER_PASSWORD,
    }
    r = await async_client.patch(
        f"{settings.API_V1_STR}/users/me/password",
        headers=async_superuser_token_headers,
        json=data,
    )
    assert r.status_code == 400
    updated_user = r.json()
    assert (
        updated_user["detail"] == "New password cannot be the same as the current one"
    )


@pytest.mark.asyncio
async def test_register_user(async_client: AsyncClient, async_db: AsyncSession) -> None:
    username = random_email()
    password = random_lower_string()
    full_name = random_lower_string()
    data = {"email": username, "password": password, "full_name": full_name}
    r = await async_client.post(
        f"{settings.API_V1_STR}/users/signup",
        json=data,
    )
    assert r.status_code == 200
    created_user = r.json()
    assert created_user["email"] == username
    assert created_user["full_name"] == full_name

    user_query = select(User).where(User.email == username)
    result = await async_db.execute(user_query)
    user_db = result.scalar_one_or_none()
    assert user_db
    assert user_db.email == username
    assert user_db.full_name == full_name
    assert verify_password(password, user_db.hashed_password)


@pytest.mark.asyncio
async def test_register_user_already_exists_error(async_client: AsyncClient) -> None:
    password = random_lower_string()
    full_name = random_lower_string()
    data = {
        "email": settings.FIRST_SUPERUSER,
        "password": password,
        "full_name": full_name,
    }
    r = await async_client.post(
        f"{settings.API_V1_STR}/users/signup",
        json=data,
    )
    assert r.status_code == 400
    assert r.json()["detail"] == "The user with this email already exists in the system"


@pytest.mark.asyncio
async def test_update_user(
    async_client: AsyncClient,
    async_superuser_token_headers: dict[str, str],
    async_db: AsyncSession,
) -> None:
    username = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=username, password=password)
    user = await crud.create_user(session=async_db, user_create=user_in)

    data = {"full_name": "Updated_full_name"}
    r = await async_client.patch(
        f"{settings.API_V1_STR}/users/{user.id}",
        headers=async_superuser_token_headers,
        json=data,
    )
    assert r.status_code == 200
    updated_user = r.json()

    assert updated_user["full_name"] == "Updated_full_name"

    user_query = select(User).where(User.email == username)
    result = await async_db.execute(user_query)
    user_db = result.scalar_one_or_none()
    await async_db.refresh(user_db)
    assert user_db
    assert user_db.full_name == "Updated_full_name"


@pytest.mark.asyncio
async def test_update_user_not_exists(
    async_client: AsyncClient, async_superuser_token_headers: dict[str, str]
) -> None:
    data = {"full_name": "Updated_full_name"}
    r = await async_client.patch(
        f"{settings.API_V1_STR}/users/{uuid.uuid4()}",
        headers=async_superuser_token_headers,
        json=data,
    )
    assert r.status_code == 404
    assert r.json()["detail"] == "The user with this id does not exist in the system"


@pytest.mark.asyncio
async def test_update_user_email_exists(
    async_client: AsyncClient,
    async_superuser_token_headers: dict[str, str],
    async_db: AsyncSession,
) -> None:
    username = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=username, password=password)
    user = await crud.create_user(session=async_db, user_create=user_in)

    username2 = random_email()
    password2 = random_lower_string()
    user_in2 = UserCreate(email=username2, password=password2)
    user2 = await crud.create_user(session=async_db, user_create=user_in2)

    data = {"email": user2.email}
    r = await async_client.patch(
        f"{settings.API_V1_STR}/users/{user.id}",
        headers=async_superuser_token_headers,
        json=data,
    )
    assert r.status_code == 409
    assert r.json()["detail"] == "User with this email already exists"


@pytest.mark.asyncio
async def test_delete_user_me(
    async_client: AsyncClient, async_db: AsyncSession
) -> None:
    from app.models import Tenant

    # Ensure tenant exists for the user
    result = await async_db.execute(select(Tenant).limit(1))
    tenant = result.scalar_one_or_none()
    if not tenant:
        tenant = Tenant()
        async_db.add(tenant)
        await async_db.commit()
        await async_db.refresh(tenant)

    username = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=username, password=password)
    user = await crud.create_user(session=async_db, user_create=user_in)

    # Assign tenant to user
    user.tenant_id = tenant.id
    async_db.add(user)
    await async_db.commit()
    await async_db.refresh(user)
    user_id = user.id

    login_data = {
        "username": username,
        "password": password,
    }
    r = await async_client.post(
        f"{settings.API_V1_STR}/login/access-token", data=login_data
    )
    tokens = r.json()
    a_token = tokens["access_token"]
    headers = {"Authorization": f"Bearer {a_token}"}

    r = await async_client.delete(
        f"{settings.API_V1_STR}/users/me",
        headers=headers,
    )
    assert r.status_code == 200
    deleted_user = r.json()
    assert deleted_user["message"] == "User deleted successfully"

    user_query = select(User).where(User.id == user_id)
    result = await async_db.execute(user_query)
    user_db = result.scalar_one_or_none()
    assert user_db is None


@pytest.mark.asyncio
async def test_delete_user_me_as_superuser(
    async_client: AsyncClient, async_superuser_token_headers: dict[str, str]
) -> None:
    r = await async_client.delete(
        f"{settings.API_V1_STR}/users/me",
        headers=async_superuser_token_headers,
    )
    assert r.status_code == 403
    response = r.json()
    assert response["detail"] == "Super users are not allowed to delete themselves"


@pytest.mark.asyncio
async def test_delete_user_super_user(
    async_client: AsyncClient,
    async_superuser_token_headers: dict[str, str],
    async_db: AsyncSession,
) -> None:
    username = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=username, password=password)
    user = await crud.create_user(session=async_db, user_create=user_in)
    user_id = user.id
    r = await async_client.delete(
        f"{settings.API_V1_STR}/users/{user_id}",
        headers=async_superuser_token_headers,
    )
    assert r.status_code == 200
    deleted_user = r.json()
    assert deleted_user["message"] == "User deleted successfully"
    result = await async_db.execute(select(User).where(User.id == user_id))
    user_db = result.scalar_one_or_none()
    assert user_db is None


@pytest.mark.asyncio
async def test_delete_user_not_found(
    async_client: AsyncClient, async_superuser_token_headers: dict[str, str]
) -> None:
    r = await async_client.delete(
        f"{settings.API_V1_STR}/users/{uuid.uuid4()}",
        headers=async_superuser_token_headers,
    )
    assert r.status_code == 404
    assert r.json()["detail"] == "User not found"


@pytest.mark.asyncio
async def test_delete_user_current_super_user_error(
    async_client: AsyncClient,
    async_superuser_token_headers: dict[str, str],
    async_db: AsyncSession,
) -> None:
    super_user = await crud.get_user_by_email(
        session=async_db, email=settings.FIRST_SUPERUSER
    )
    assert super_user
    user_id = super_user.id

    r = await async_client.delete(
        f"{settings.API_V1_STR}/users/{user_id}",
        headers=async_superuser_token_headers,
    )
    assert r.status_code == 403
    assert r.json()["detail"] == "Super users are not allowed to delete themselves"


@pytest.mark.asyncio
async def test_delete_user_without_privileges(
    async_client: AsyncClient,
    async_normal_user_token_headers: dict[str, str],
    async_db: AsyncSession,
) -> None:
    username = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=username, password=password)
    user = await crud.create_user(session=async_db, user_create=user_in)

    r = await async_client.delete(
        f"{settings.API_V1_STR}/users/{user.id}",
        headers=async_normal_user_token_headers,
    )
    assert r.status_code == 403
    assert r.json()["detail"] == "Insufficient permissions. Required roles: ['owner']"
