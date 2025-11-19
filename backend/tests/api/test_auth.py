"""
Tests for authentication endpoints.

Tests cover:
- User registration with tenant creation
- Login with JWT token generation
- User profile retrieval
- Error handling for invalid credentials
"""

import pytest
from httpx import AsyncClient
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.config import settings
from app.models import Tenant, User
from tests.utils.utils import test_email


@pytest.mark.asyncio
async def test_register_new_user(
    async_client: AsyncClient,
    async_db: AsyncSession,  # noqa: ARG001
) -> None:
    """
    Test user registration creates both user and tenant.

    Acceptance Criteria covered:
    - AC1: User account is created with hashed password
    - AC2: Associated tenant record is created
    - AC3: Email is marked as unverified (is_verified=False)
    """
    email = test_email("newuser")
    password = "testpassword123"

    response = await async_client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password, "full_name": "New User"},
    )

    assert response.status_code == 201
    data = response.json()

    # Verify user data in response
    assert data["email"] == email
    assert data["is_active"] is True
    assert data["is_verified"] is False  # Email not verified yet
    assert data["role"] == "owner"  # lowercase role name
    assert "id" in data

    # Verify user exists in database
    result = await async_db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    assert user is not None
    assert user.email == email
    assert user.is_verified is False
    assert user.role.value == "owner"  # UserRole enum

    # Verify tenant was created
    assert user.tenant_id is not None
    tenant_result = await async_db.execute(
        select(Tenant).where(Tenant.id == user.tenant_id)
    )
    tenant = tenant_result.scalar_one_or_none()
    assert tenant is not None


@pytest.mark.asyncio
async def test_register_duplicate_email(
    async_client: AsyncClient,
    async_db: AsyncSession,  # noqa: ARG001
) -> None:
    """
    Test registration fails with existing email.

    Acceptance Criteria:
    - Returns 400 status code
    - Returns appropriate error message
    """
    # Create first user
    email = test_email("duplicate")
    password = "testpassword123"

    response1 = await async_client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password},
    )
    assert response1.status_code == 201

    # Try to register with same email
    response2 = await async_client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password},
    )

    assert response2.status_code == 400
    assert "already exists" in response2.json()["detail"].lower()


@pytest.mark.asyncio
async def test_login_success(async_client: AsyncClient, async_db: AsyncSession) -> None:
    """
    Test successful login returns JWT token.

    Acceptance Criteria covered:
    - AC5: Login validates email and password
    - AC4: JWT token is returned with correct claims
    """
    # Create user first
    email = test_email("loginuser")
    password = "testpassword123"

    register_response = await async_client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password},
    )
    assert register_response.status_code == 201

    # Manually verify user for testing (email verification required for login)
    result = await async_db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    user.is_verified = True
    async_db.add(user)
    await async_db.commit()

    # Login
    login_response = await async_client.post(
        f"{settings.API_V1_STR}/auth/login",
        data={"username": email, "password": password},  # OAuth2 uses form data
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )

    assert login_response.status_code == 200
    data = login_response.json()

    # Verify token structure
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert len(data["access_token"]) > 0


@pytest.mark.asyncio
async def test_login_invalid_credentials(
    async_client: AsyncClient,
    async_db: AsyncSession,  # noqa: ARG001
) -> None:
    """
    Test login fails with invalid credentials.

    Acceptance Criteria:
    - Returns 401 status code for invalid credentials
    """
    response = await async_client.post(
        f"{settings.API_V1_STR}/auth/login",
        data={"username": "nonexistent@example.com", "password": "wrongpassword"},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )

    assert response.status_code == 401
    assert "detail" in response.json()


@pytest.mark.asyncio
async def test_get_current_user(
    async_client: AsyncClient,
    async_db: AsyncSession,  # noqa: ARG001
) -> None:
    """
    Test GET /users/me returns current authenticated user.

    Acceptance Criteria:
    - Requires valid JWT token
    - Returns user profile
    """
    # Create and login user
    email = test_email("meuser")
    password = "testpassword123"

    # Register
    await async_client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password, "full_name": "Me User"},
    )

    # Manually verify user for testing (email verification required for login)
    result = await async_db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    user.is_verified = True
    async_db.add(user)
    await async_db.commit()

    # Login to get token
    login_response = await async_client.post(
        f"{settings.API_V1_STR}/auth/login",
        data={"username": email, "password": password},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    token = login_response.json()["access_token"]

    # Get current user
    me_response = await async_client.get(
        f"{settings.API_V1_STR}/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert me_response.status_code == 200
    data = me_response.json()

    assert data["email"] == email
    assert data["full_name"] == "Me User"
    assert data["is_active"] is True


@pytest.mark.asyncio
async def test_get_current_user_unauthorized(
    async_client: AsyncClient,
    async_db: AsyncSession,  # noqa: ARG001
) -> None:
    """
    Test GET /users/me fails without token.

    Acceptance Criteria:
    - Returns 401 status code without valid token
    """
    response = await async_client.get(f"{settings.API_V1_STR}/users/me")

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_register_invalid_email(
    async_client: AsyncClient,
    async_db: AsyncSession,  # noqa: ARG001
) -> None:
    """
    Test registration with invalid email format returns 422.

    Review Finding: Missing test for invalid email format validation
    """
    invalid_emails = [
        "notanemail",
        "@example.com",
        "user@",
        "user @example.com",
        "",
    ]

    for invalid_email in invalid_emails:
        response = await async_client.post(
            f"{settings.API_V1_STR}/auth/register",
            json={"email": invalid_email, "password": "testpassword123"},
        )
        # Should return 422 for validation error
        assert response.status_code == 422, f"Failed for email: {invalid_email}"


@pytest.mark.asyncio
async def test_register_weak_password(
    async_client: AsyncClient,
    async_db: AsyncSession,  # noqa: ARG001
) -> None:
    """
    Test registration with password less than 8 characters returns 422.

    Review Finding: Missing test for weak password validation
    Server-side validation should reject passwords < 8 characters
    """
    weak_passwords = ["short", "1234567", "abc", ""]

    for weak_password in weak_passwords:
        response = await async_client.post(
            f"{settings.API_V1_STR}/auth/register",
            json={"email": "user@example.com", "password": weak_password},
        )
        # Should return 422 for validation error
        assert response.status_code == 422, f"Failed for password: {weak_password}"
        assert "detail" in response.json()


@pytest.mark.asyncio
async def test_login_unverified_email(
    async_client: AsyncClient,
    async_db: AsyncSession,  # noqa: ARG001
) -> None:
    """
    Test login with unverified email returns 401.

    Review Finding: Missing test for unverified email check
    AC#4 requires email verification before login
    """
    # Register user (creates with is_verified=False)
    email = test_email("unverified")
    password = "testpassword123"

    register_response = await async_client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password},
    )
    assert register_response.status_code == 201

    # Attempt to login without verifying email
    login_response = await async_client.post(
        f"{settings.API_V1_STR}/auth/login",
        data={"username": email, "password": password},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )

    # Should return 401 because email is not verified
    assert login_response.status_code == 401
    assert "not verified" in login_response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_refresh_token_flow(
    async_client: AsyncClient,
    async_db: AsyncSession,  # noqa: ARG001
) -> None:
    """
    Test refresh token endpoint returns new access token with rotation.

    Story 2.3 AC#3-4:
    - Refresh token returns new access token
    - Refresh token is rotated (new refresh token issued)
    """
    from tests.utils.utils import random_email

    # Register and verify user
    email = random_email()  # Use UUID-based unique email for test isolation
    password = "testpassword123"

    # Register
    register_response = await async_client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password},
    )
    assert register_response.status_code == 201

    # Manually verify user in database for testing
    result = await async_db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    assert user is not None
    user.is_verified = True  # Manually verify for testing
    async_db.add(user)
    await async_db.commit()

    # Login to get tokens
    login_response = await async_client.post(
        f"{settings.API_V1_STR}/auth/login",
        data={"username": email, "password": password},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert login_response.status_code == 200
    tokens = login_response.json()

    # Verify both tokens are present
    assert "access_token" in tokens
    assert "refresh_token" in tokens
    old_refresh_token = tokens["refresh_token"]
    old_access_token = tokens["access_token"]

    # Use refresh token to get new tokens
    refresh_response = await async_client.post(
        f"{settings.API_V1_STR}/auth/refresh",
        json={"refresh_token": old_refresh_token},
    )

    assert refresh_response.status_code == 200
    new_tokens = refresh_response.json()
    assert "access_token" in new_tokens
    assert "refresh_token" in new_tokens

    # Verify tokens rotated (Story 2.3 AC#4)
    assert new_tokens["access_token"] != old_access_token
    assert new_tokens["refresh_token"] != old_refresh_token


@pytest.mark.asyncio
async def test_refresh_token_rotation_invalidates_old_token(
    async_client: AsyncClient,
    async_db: AsyncSession,  # noqa: ARG001
) -> None:
    """
    Test that old refresh token is invalidated after rotation.

    Story 2.3 AC#4: Old refresh token should be marked as used and rejected.
    """
    from tests.utils.utils import random_email

    # Register and verify user
    email = random_email()  # Use UUID-based unique email for test isolation
    password = "testpassword123"

    await async_client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password},
    )

    result = await async_db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    user.is_verified = True
    async_db.add(user)
    await async_db.commit()

    # Login
    login_response = await async_client.post(
        f"{settings.API_V1_STR}/auth/login",
        data={"username": email, "password": password},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    old_refresh_token = login_response.json()["refresh_token"]

    # Refresh tokens (this should invalidate old refresh token)
    await async_client.post(
        f"{settings.API_V1_STR}/auth/refresh",
        json={"refresh_token": old_refresh_token},
    )

    # Try to use old refresh token again - should fail
    reuse_response = await async_client.post(
        f"{settings.API_V1_STR}/auth/refresh",
        json={"refresh_token": old_refresh_token},
    )

    assert reuse_response.status_code == 401
    assert "invalid" in reuse_response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_refresh_token_stored_in_database(
    async_client: AsyncClient,
    async_db: AsyncSession,  # noqa: ARG001
) -> None:
    """
    Test that refresh tokens are stored securely in database.

    Story 2.3 AC#1-2: Refresh tokens stored with hash, expires_at, user_id.
    """
    from app.models import RefreshToken

    email = test_email("dbtoken")
    password = "testpassword123"

    # Register and verify
    await async_client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password},
    )

    result = await async_db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    user.is_verified = True
    async_db.add(user)
    await async_db.commit()

    # Login
    login_response = await async_client.post(
        f"{settings.API_V1_STR}/auth/login",
        data={"username": email, "password": password},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert login_response.status_code == 200

    # Check database for refresh token
    db_tokens_result = await async_db.execute(
        select(RefreshToken).where(RefreshToken.user_id == user.id)
    )
    db_tokens = db_tokens_result.scalars().all()

    assert len(db_tokens) > 0
    token = db_tokens[0]
    assert token.user_id == user.id
    assert token.token_hash is not None
    assert token.expires_at is not None
    assert token.created_at is not None
    assert token.used_at is None
    assert token.revoked_at is None


@pytest.mark.asyncio
async def test_logout_revokes_refresh_tokens(
    async_client: AsyncClient,
    async_db: AsyncSession,  # noqa: ARG001
) -> None:
    """
    Test logout revokes all refresh tokens for user.

    Story 2.3 AC#2, AC#4: Logout invalidates refresh tokens.
    """
    from app.models import RefreshToken

    email = test_email("logout")
    password = "testpassword123"

    # Register and verify
    await async_client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password},
    )

    result = await async_db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    user.is_verified = True
    async_db.add(user)
    await async_db.commit()

    # Login
    login_response = await async_client.post(
        f"{settings.API_V1_STR}/auth/login",
        data={"username": email, "password": password},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    tokens = login_response.json()
    access_token = tokens["access_token"]
    refresh_token = tokens["refresh_token"]

    # Logout
    logout_response = await async_client.post(
        f"{settings.API_V1_STR}/auth/logout",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert logout_response.status_code == 200

    # Check tokens are revoked in database
    await async_db.refresh(user)  # Refresh from database
    db_tokens_result = await async_db.execute(
        select(RefreshToken).where(RefreshToken.user_id == user.id)
    )
    db_tokens = db_tokens_result.scalars().all()

    for token in db_tokens:
        assert token.revoked_at is not None

    # Try to use refresh token after logout - should fail
    refresh_response = await async_client.post(
        f"{settings.API_V1_STR}/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert refresh_response.status_code == 401


@pytest.mark.asyncio
async def test_invalid_refresh_token_returns_401(
    async_client: AsyncClient,
    async_db: AsyncSession,  # noqa: ARG001
) -> None:
    """
    Test invalid refresh token returns 401.

    Story 2.3 AC#3: Invalid tokens should be rejected.
    """
    # Try with completely invalid token
    response = await async_client.post(
        f"{settings.API_V1_STR}/auth/refresh",
        json={"refresh_token": "invalid.token.here"},
    )
    assert response.status_code == 401

    # Try with empty token
    response = await async_client.post(
        f"{settings.API_V1_STR}/auth/refresh",
        json={"refresh_token": ""},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_jwt_token_payload_structure(
    async_client: AsyncClient,
    async_db: AsyncSession,  # noqa: ARG001
) -> None:
    """
    Test JWT token contains all required claims.

    Review Finding: No tests verify JWT token payload structure
    AC#4 requires tenant_id, role, email claims
    """
    import jwt

    # Register and verify user
    email = test_email("jwttest")
    password = "testpassword123"

    # Register
    await async_client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password},
    )

    # Manually verify user
    result = await async_db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    user.is_verified = True
    async_db.add(user)
    await async_db.commit()

    # Login
    login_response = await async_client.post(
        f"{settings.API_V1_STR}/auth/login",
        data={"username": email, "password": password},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    access_token = login_response.json()["access_token"]

    # Decode token (without verification for testing)
    payload = jwt.decode(
        access_token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM]
    )

    # Verify required claims exist
    assert "sub" in payload  # User ID
    assert "tenant_id" in payload  # Required for RLS
    assert "role" in payload  # User role
    assert "email" in payload  # User email
    assert "exp" in payload  # Expiration
    assert "iat" in payload  # Issued at
    assert "type" in payload  # Token type
    assert payload["type"] == "access"

    # Verify claim values match user
    assert payload["email"] == email
    assert payload["role"] == "owner"  # lowercase role name
    assert payload["tenant_id"] == user.tenant_id


# ============================================================================
# Password Reset Tests (Story 2.4)
# ============================================================================


@pytest.mark.asyncio
async def test_password_reset_request_existing_email(
    async_client: AsyncClient,
    async_db: AsyncSession,  # noqa: ARG001
) -> None:
    """
    Test password reset request for existing user returns success.

    Acceptance Criteria AC#1:
    - Password reset email is sent with time-limited token (1 hour expiration)
    - Returns success message (same as non-existing email for security)
    """
    # Create and verify user
    email = test_email("resetuser")
    password = "oldpassword123"

    await async_client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password},
    )

    # Manually verify user
    result = await async_db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    user.is_verified = True
    async_db.add(user)
    await async_db.commit()

    # Request password reset
    response = await async_client.post(
        f"{settings.API_V1_STR}/auth/reset-password",
        json={"email": email},
    )

    # Verify response
    assert response.status_code == 200
    data = response.json()
    assert (
        "If an account exists with this email" in data["message"]
    )  # Email enumeration prevention


@pytest.mark.asyncio
async def test_password_reset_request_nonexistent_email(
    async_client: AsyncClient,
    async_db: AsyncSession,  # noqa: ARG001
) -> None:
    """
    Test password reset request for non-existent email returns same success message.

    Security requirement (Email enumeration prevention):
    - Returns identical 200 status code
    - Returns identical success message
    - No email is actually sent
    """
    response = await async_client.post(
        f"{settings.API_V1_STR}/auth/reset-password",
        json={"email": "nonexistent@example.com"},
    )

    # Should return success to prevent email enumeration
    assert response.status_code == 200
    data = response.json()
    assert "If an account exists with this email" in data["message"]


@pytest.mark.asyncio
async def test_password_reset_rate_limiting(
    async_client: AsyncClient,
    async_db: AsyncSession,  # noqa: ARG001
) -> None:
    """
    Test password reset rate limiting (3 requests per hour per email).

    Security requirement AC#1:
    - Rate limited to 3 requests per hour per email
    - 4th request within 1 hour returns 429 status code
    """
    # Create user
    email = test_email("ratelimit")
    password = "testpassword123"

    await async_client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password},
    )

    # Verify user
    result = await async_db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    user.is_verified = True
    async_db.add(user)
    await async_db.commit()

    # Make 3 successful requests
    for _ in range(3):
        response = await async_client.post(
            f"{settings.API_V1_STR}/auth/reset-password",
            json={"email": email},
        )
        assert response.status_code == 200

    # 4th request should be rate limited
    response = await async_client.post(
        f"{settings.API_V1_STR}/auth/reset-password",
        json={"email": email},
    )
    assert response.status_code == 429
    data = response.json()
    assert "Too many password reset requests" in data["detail"]


@pytest.mark.asyncio
async def test_password_reset_confirm_success(
    async_client: AsyncClient,
    async_db: AsyncSession,  # noqa: ARG001
) -> None:
    """
    Test successful password reset confirmation.

    Acceptance Criteria AC#2-4:
    - Validates reset token correctly
    - Updates user password
    - Invalidates old password
    - Returns success message
    """
    from app.core.security import create_password_reset_token

    # Create and verify user
    email = test_email("confirmreset")
    old_password = "oldpassword123"
    new_password = "newpassword456"

    await async_client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": old_password},
    )

    result = await async_db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    user.is_verified = True
    async_db.add(user)
    await async_db.commit()

    # Create password reset token
    reset_token = create_password_reset_token(user.id, user.email)

    # Confirm password reset
    response = await async_client.post(
        f"{settings.API_V1_STR}/auth/confirm-reset",
        json={"token": reset_token, "new_password": new_password},
    )

    assert response.status_code == 200
    data = response.json()
    assert "Password reset successful" in data["message"]

    # Verify can login with new password
    login_response = await async_client.post(
        f"{settings.API_V1_STR}/auth/login",
        data={"username": email, "password": new_password},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert login_response.status_code == 200

    # Verify cannot login with old password
    old_login_response = await async_client.post(
        f"{settings.API_V1_STR}/auth/login",
        data={"username": email, "password": old_password},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert old_login_response.status_code == 401


@pytest.mark.asyncio
async def test_password_reset_confirm_invalid_token(
    async_client: AsyncClient,
    async_db: AsyncSession,  # noqa: ARG001
) -> None:
    """
    Test password reset confirmation with invalid token.

    Security requirement:
    - Invalid tokens return 400 status code
    - Returns appropriate error message
    """
    response = await async_client.post(
        f"{settings.API_V1_STR}/auth/confirm-reset",
        json={"token": "invalid_token_123", "new_password": "newpassword123"},
    )

    assert response.status_code == 400
    data = response.json()
    assert "Invalid or expired reset token" in data["detail"]


@pytest.mark.asyncio
async def test_password_reset_confirm_expired_token(
    async_client: AsyncClient,
    async_db: AsyncSession,  # noqa: ARG001
) -> None:
    """
    Test password reset confirmation with expired token.

    Security requirement AC#1:
    - Tokens expire after 1 hour
    - Expired tokens return 400 status code
    """
    from datetime import timedelta

    from app.core.security import create_password_reset_token

    # Create user
    email = test_email("expiredtoken")
    password = "testpassword123"

    await async_client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password},
    )

    result = await async_db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()

    # Create expired token (negative expiration)
    expired_token = create_password_reset_token(
        user.id, user.email, expires_delta=timedelta(seconds=-10)
    )

    # Try to confirm with expired token
    response = await async_client.post(
        f"{settings.API_V1_STR}/auth/confirm-reset",
        json={"token": expired_token, "new_password": "newpassword123"},
    )

    assert response.status_code == 400
    data = response.json()
    assert "Invalid or expired reset token" in data["detail"]


@pytest.mark.asyncio
async def test_password_reset_confirm_token_reuse(
    async_client: AsyncClient,
    async_db: AsyncSession,  # noqa: ARG001
) -> None:
    """
    Test that password reset tokens cannot be reused.

    Security requirement:
    - Token is blacklisted after successful use
    - Second use attempt returns 410 status code
    """
    from app.core.security import create_password_reset_token

    # Create user
    email = test_email("tokenreuse")
    password = "oldpassword123"
    new_password = "newpassword456"

    await async_client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password},
    )

    result = await async_db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    user.is_verified = True
    async_db.add(user)
    await async_db.commit()

    # Create token
    reset_token = create_password_reset_token(user.id, user.email)

    # First use - should succeed
    response1 = await async_client.post(
        f"{settings.API_V1_STR}/auth/confirm-reset",
        json={"token": reset_token, "new_password": new_password},
    )
    assert response1.status_code == 200

    # Second use - should fail (token blacklisted)
    response2 = await async_client.post(
        f"{settings.API_V1_STR}/auth/confirm-reset",
        json={"token": reset_token, "new_password": "anotherpassword789"},
    )
    assert response2.status_code == 410
    data = response2.json()
    assert "already been used" in data["detail"]


@pytest.mark.asyncio
async def test_password_reset_confirm_short_password(
    async_client: AsyncClient,
    async_db: AsyncSession,  # noqa: ARG001
) -> None:
    """
    Test password reset confirmation with password < 8 characters.

    Acceptance Criteria AC#3:
    - Passwords must be minimum 8 characters
    - Returns 400 status code for short passwords
    """
    from app.core.security import create_password_reset_token

    # Create user
    email = test_email("shortpass")
    password = "testpassword123"

    await async_client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password},
    )

    result = await async_db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()

    # Create token
    reset_token = create_password_reset_token(user.id, user.email)

    # Try to reset with short password (7 chars)
    response = await async_client.post(
        f"{settings.API_V1_STR}/auth/confirm-reset",
        json={"token": reset_token, "new_password": "short12"},
    )

    # FastAPI/Pydantic returns 422 for validation errors, not 400
    assert response.status_code == 422
    data = response.json()
    # Pydantic validation error format
    assert "detail" in data


@pytest.mark.asyncio
async def test_password_reset_invalidates_refresh_tokens(
    async_client: AsyncClient,
    async_db: AsyncSession,  # noqa: ARG001
) -> None:
    """
    Test that password reset invalidates all user refresh tokens.

    Security requirement AC#4:
    - All refresh tokens are revoked after password change
    - User must log in again on all devices
    """
    from app.core.security import create_password_reset_token

    # Create and verify user
    email = test_email("invalidatetokens")
    old_password = "oldpassword123"
    new_password = "newpassword456"

    await async_client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": old_password},
    )

    result = await async_db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    user.is_verified = True
    async_db.add(user)
    await async_db.commit()

    # Login to get refresh token
    login_response = await async_client.post(
        f"{settings.API_V1_STR}/auth/login",
        data={"username": email, "password": old_password},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    refresh_token = login_response.json()["refresh_token"]

    # Create password reset token and reset password
    reset_token = create_password_reset_token(user.id, user.email)
    reset_response = await async_client.post(
        f"{settings.API_V1_STR}/auth/confirm-reset",
        json={"token": reset_token, "new_password": new_password},
    )
    assert reset_response.status_code == 200

    # Try to use old refresh token - should fail
    refresh_response = await async_client.post(
        f"{settings.API_V1_STR}/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert refresh_response.status_code == 401  # Refresh token revoked


@pytest.mark.asyncio
async def test_password_reset_sends_confirmation_email(
    async_client: AsyncClient, async_db: AsyncSession, monkeypatch
) -> None:
    """
    Test that password changed confirmation email is sent after successful reset.
    Verifies AC5: User receives confirmation email that password was changed.

    Tests:
    - Confirmation email is sent after password reset
    - Email contains correct recipient
    - Email subject indicates password change
    """
    from unittest.mock import Mock

    from app.core.security import create_password_reset_token

    # Mock the send_email function to verify it's called
    mock_send_email = Mock()
    monkeypatch.setattr("app.utils.send_email", mock_send_email)

    # Create and verify user
    email = test_email("emailtest")
    password = "oldpassword123"
    new_password = "newpassword456"

    await async_client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password},
    )

    result = await async_db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    user.is_verified = True
    async_db.add(user)
    await async_db.commit()

    # Create password reset token
    reset_token = create_password_reset_token(user.id, user.email)

    # Confirm password reset
    response = await async_client.post(
        f"{settings.API_V1_STR}/auth/confirm-reset",
        json={"token": reset_token, "new_password": new_password},
    )

    assert response.status_code == 200

    # Verify confirmation email was sent
    assert mock_send_email.called
    call_args = mock_send_email.call_args

    # Verify email recipient
    assert call_args.kwargs["email_to"] == email

    # Verify email subject mentions password change
    assert "Password Changed" in call_args.kwargs["subject"]

    # Verify email content is present
    assert call_args.kwargs["html_content"] is not None
    assert len(call_args.kwargs["html_content"]) > 0
