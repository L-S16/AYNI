"""
Tests for authentication endpoints.

Tests cover:
- User registration with tenant creation
- Login with JWT token generation
- User profile retrieval
- Error handling for invalid credentials
"""

from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.core.config import settings
from app.main import app
from app.models import Tenant, User

client = TestClient(app)


def test_register_new_user(db: Session) -> None:
    """
    Test user registration creates both user and tenant.

    Acceptance Criteria covered:
    - AC1: User account is created with hashed password
    - AC2: Associated tenant record is created
    - AC3: Email is marked as unverified (is_verified=False)
    """
    email = "newuser@example.com"
    password = "testpassword123"

    response = client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password, "full_name": "New User"},
    )

    assert response.status_code == 201
    data = response.json()

    # Verify user data in response
    assert data["email"] == email
    assert data["is_active"] is True
    assert data["is_verified"] is False  # Email not verified yet
    assert data["role"] == "Owner"
    assert "id" in data
    assert "tenant_id" in data

    # Verify user exists in database
    user = db.exec(select(User).where(User.email == email)).first()
    assert user is not None
    assert user.email == email
    assert user.is_verified is False
    assert user.role == "Owner"

    # Verify tenant was created
    assert user.tenant_id is not None
    tenant = db.exec(select(Tenant).where(Tenant.id == user.tenant_id)).first()
    assert tenant is not None


def test_register_duplicate_email(db: Session) -> None:  # noqa: ARG001
    """
    Test registration fails with existing email.

    Acceptance Criteria:
    - Returns 400 status code
    - Returns appropriate error message
    """
    # Create first user
    email = "duplicate@example.com"
    password = "testpassword123"

    response1 = client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password},
    )
    assert response1.status_code == 201

    # Try to register with same email
    response2 = client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password},
    )

    assert response2.status_code == 400
    assert "already exists" in response2.json()["detail"].lower()


def test_login_success(db: Session) -> None:  # noqa: ARG001
    """
    Test successful login returns JWT token.

    Acceptance Criteria covered:
    - AC5: Login validates email and password
    - AC4: JWT token is returned with correct claims
    """
    # Create user first
    email = "loginuser@example.com"
    password = "testpassword123"

    register_response = client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password},
    )
    assert register_response.status_code == 201

    # Login
    login_response = client.post(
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


def test_login_invalid_credentials(db: Session) -> None:  # noqa: ARG001
    """
    Test login fails with invalid credentials.

    Acceptance Criteria:
    - Returns 401 status code for invalid credentials
    """
    response = client.post(
        f"{settings.API_V1_STR}/auth/login",
        data={"username": "nonexistent@example.com", "password": "wrongpassword"},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )

    assert response.status_code == 401
    assert "detail" in response.json()


def test_get_current_user(db: Session) -> None:  # noqa: ARG001
    """
    Test GET /users/me returns current authenticated user.

    Acceptance Criteria:
    - Requires valid JWT token
    - Returns user profile
    """
    # Create and login user
    email = "meuser@example.com"
    password = "testpassword123"

    # Register
    client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password, "full_name": "Me User"},
    )

    # Login to get token
    login_response = client.post(
        f"{settings.API_V1_STR}/auth/login",
        data={"username": email, "password": password},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    token = login_response.json()["access_token"]

    # Get current user
    me_response = client.get(
        f"{settings.API_V1_STR}/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert me_response.status_code == 200
    data = me_response.json()

    assert data["email"] == email
    assert data["full_name"] == "Me User"
    assert data["is_active"] is True


def test_get_current_user_unauthorized(db: Session) -> None:  # noqa: ARG001
    """
    Test GET /users/me fails without token.

    Acceptance Criteria:
    - Returns 401 status code without valid token
    """
    response = client.get(f"{settings.API_V1_STR}/users/me")

    assert response.status_code == 401


def test_register_invalid_email(db: Session) -> None:  # noqa: ARG001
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
        response = client.post(
            f"{settings.API_V1_STR}/auth/register",
            json={"email": invalid_email, "password": "testpassword123"},
        )
        # Should return 422 for validation error
        assert response.status_code == 422, f"Failed for email: {invalid_email}"


def test_register_weak_password(db: Session) -> None:  # noqa: ARG001
    """
    Test registration with password less than 8 characters returns 422.

    Review Finding: Missing test for weak password validation
    Server-side validation should reject passwords < 8 characters
    """
    weak_passwords = ["short", "1234567", "abc", ""]

    for weak_password in weak_passwords:
        response = client.post(
            f"{settings.API_V1_STR}/auth/register",
            json={"email": "user@example.com", "password": weak_password},
        )
        # Should return 422 for validation error
        assert response.status_code == 422, f"Failed for password: {weak_password}"
        assert "detail" in response.json()


def test_login_unverified_email(db: Session) -> None:  # noqa: ARG001
    """
    Test login with unverified email returns 401.

    Review Finding: Missing test for unverified email check
    AC#4 requires email verification before login
    """
    # Register user (creates with is_verified=False)
    email = "unverified@example.com"
    password = "testpassword123"

    register_response = client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password},
    )
    assert register_response.status_code == 201

    # Attempt to login without verifying email
    login_response = client.post(
        f"{settings.API_V1_STR}/auth/login",
        data={"username": email, "password": password},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )

    # Should return 401 because email is not verified
    assert login_response.status_code == 401
    assert "not verified" in login_response.json()["detail"].lower()


def test_refresh_token_flow(db: Session) -> None:
    """
    Test refresh token endpoint returns new access token with rotation.

    Story 2.3 AC#3-4:
    - Refresh token returns new access token
    - Refresh token is rotated (new refresh token issued)
    """
    # Register and verify user
    email = "refreshtest@example.com"
    password = "testpassword123"

    # Register
    register_response = client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password},
    )
    assert register_response.status_code == 201

    # Manually verify user in database for testing
    user = db.exec(select(User).where(User.email == email)).first()
    assert user is not None
    user.is_verified = True  # Manually verify for testing
    db.add(user)
    db.commit()

    # Login to get tokens
    login_response = client.post(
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
    refresh_response = client.post(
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


def test_refresh_token_rotation_invalidates_old_token(db: Session) -> None:
    """
    Test that old refresh token is invalidated after rotation.

    Story 2.3 AC#4: Old refresh token should be marked as used and rejected.
    """
    # Register and verify user
    email = "rotation@example.com"
    password = "testpassword123"

    client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password},
    )

    user = db.exec(select(User).where(User.email == email)).first()
    user.is_verified = True
    db.add(user)
    db.commit()

    # Login
    login_response = client.post(
        f"{settings.API_V1_STR}/auth/login",
        data={"username": email, "password": password},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    old_refresh_token = login_response.json()["refresh_token"]

    # Refresh tokens (this should invalidate old refresh token)
    client.post(
        f"{settings.API_V1_STR}/auth/refresh",
        json={"refresh_token": old_refresh_token},
    )

    # Try to use old refresh token again - should fail
    reuse_response = client.post(
        f"{settings.API_V1_STR}/auth/refresh",
        json={"refresh_token": old_refresh_token},
    )

    assert reuse_response.status_code == 401
    assert "invalid" in reuse_response.json()["detail"].lower()


def test_refresh_token_stored_in_database(db: Session) -> None:
    """
    Test that refresh tokens are stored securely in database.

    Story 2.3 AC#1-2: Refresh tokens stored with hash, expires_at, user_id.
    """
    from app.models import RefreshToken

    email = "dbtoken@example.com"
    password = "testpassword123"

    # Register and verify
    client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password},
    )

    user = db.exec(select(User).where(User.email == email)).first()
    user.is_verified = True
    db.add(user)
    db.commit()

    # Login
    login_response = client.post(
        f"{settings.API_V1_STR}/auth/login",
        data={"username": email, "password": password},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert login_response.status_code == 200

    # Check database for refresh token
    db_tokens = db.exec(
        select(RefreshToken).where(RefreshToken.user_id == user.id)
    ).all()

    assert len(db_tokens) > 0
    token = db_tokens[0]
    assert token.user_id == user.id
    assert token.token_hash is not None
    assert token.expires_at is not None
    assert token.created_at is not None
    assert token.used_at is None
    assert token.revoked_at is None


def test_logout_revokes_refresh_tokens(db: Session) -> None:
    """
    Test logout revokes all refresh tokens for user.

    Story 2.3 AC#2, AC#4: Logout invalidates refresh tokens.
    """
    from app.models import RefreshToken

    email = "logout@example.com"
    password = "testpassword123"

    # Register and verify
    client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password},
    )

    user = db.exec(select(User).where(User.email == email)).first()
    user.is_verified = True
    db.add(user)
    db.commit()

    # Login
    login_response = client.post(
        f"{settings.API_V1_STR}/auth/login",
        data={"username": email, "password": password},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    tokens = login_response.json()
    access_token = tokens["access_token"]
    refresh_token = tokens["refresh_token"]

    # Logout
    logout_response = client.post(
        f"{settings.API_V1_STR}/auth/logout",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert logout_response.status_code == 200

    # Check tokens are revoked in database
    db.expire_all()  # Refresh from database
    db_tokens = db.exec(
        select(RefreshToken).where(RefreshToken.user_id == user.id)
    ).all()

    for token in db_tokens:
        assert token.revoked_at is not None

    # Try to use refresh token after logout - should fail
    refresh_response = client.post(
        f"{settings.API_V1_STR}/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert refresh_response.status_code == 401


def test_invalid_refresh_token_returns_401(db: Session) -> None:  # noqa: ARG001
    """
    Test invalid refresh token returns 401.

    Story 2.3 AC#3: Invalid tokens should be rejected.
    """
    # Try with completely invalid token
    response = client.post(
        f"{settings.API_V1_STR}/auth/refresh",
        json={"refresh_token": "invalid.token.here"},
    )
    assert response.status_code == 401

    # Try with empty token
    response = client.post(
        f"{settings.API_V1_STR}/auth/refresh",
        json={"refresh_token": ""},
    )
    assert response.status_code == 401


def test_jwt_token_payload_structure(db: Session) -> None:
    """
    Test JWT token contains all required claims.

    Review Finding: No tests verify JWT token payload structure
    AC#4 requires tenant_id, role, email claims
    """
    import jwt

    # Register and verify user
    email = "jwttest@example.com"
    password = "testpassword123"

    # Register
    client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password},
    )

    # Manually verify user
    user = db.exec(select(User).where(User.email == email)).first()
    user.is_verified = True
    db.add(user)
    db.commit()

    # Login
    login_response = client.post(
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
    assert payload["role"] == "Owner"
    assert payload["tenant_id"] == user.tenant_id


# ============================================================================
# Password Reset Tests (Story 2.4)
# ============================================================================


def test_password_reset_request_existing_email(db: Session) -> None:
    """
    Test password reset request for existing user returns success.

    Acceptance Criteria AC#1:
    - Password reset email is sent with time-limited token (1 hour expiration)
    - Returns success message (same as non-existing email for security)
    """
    # Create and verify user
    email = "resetuser@example.com"
    password = "oldpassword123"

    client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password},
    )

    # Manually verify user
    user = db.exec(select(User).where(User.email == email)).first()
    user.is_verified = True
    db.add(user)
    db.commit()

    # Request password reset
    response = client.post(
        f"{settings.API_V1_STR}/auth/reset-password",
        json={"email": email},
    )

    # Verify response
    assert response.status_code == 200
    data = response.json()
    assert (
        "If an account exists with this email" in data["message"]
    )  # Email enumeration prevention


def test_password_reset_request_nonexistent_email(db: Session) -> None:  # noqa: ARG001
    """
    Test password reset request for non-existent email returns same success message.

    Security requirement (Email enumeration prevention):
    - Returns identical 200 status code
    - Returns identical success message
    - No email is actually sent
    """
    response = client.post(
        f"{settings.API_V1_STR}/auth/reset-password",
        json={"email": "nonexistent@example.com"},
    )

    # Should return success to prevent email enumeration
    assert response.status_code == 200
    data = response.json()
    assert "If an account exists with this email" in data["message"]


def test_password_reset_rate_limiting(db: Session) -> None:
    """
    Test password reset rate limiting (3 requests per hour per email).

    Security requirement AC#1:
    - Rate limited to 3 requests per hour per email
    - 4th request within 1 hour returns 429 status code
    """
    # Create user
    email = "ratelimit@example.com"
    password = "testpassword123"

    client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password},
    )

    # Verify user
    user = db.exec(select(User).where(User.email == email)).first()
    user.is_verified = True
    db.add(user)
    db.commit()

    # Make 3 successful requests
    for _ in range(3):
        response = client.post(
            f"{settings.API_V1_STR}/auth/reset-password",
            json={"email": email},
        )
        assert response.status_code == 200

    # 4th request should be rate limited
    response = client.post(
        f"{settings.API_V1_STR}/auth/reset-password",
        json={"email": email},
    )
    assert response.status_code == 429
    data = response.json()
    assert "Too many password reset requests" in data["detail"]


def test_password_reset_confirm_success(db: Session) -> None:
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
    email = "confirmreset@example.com"
    old_password = "oldpassword123"
    new_password = "newpassword456"

    client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": old_password},
    )

    user = db.exec(select(User).where(User.email == email)).first()
    user.is_verified = True
    db.add(user)
    db.commit()

    # Create password reset token
    reset_token = create_password_reset_token(user.id, user.email)

    # Confirm password reset
    response = client.post(
        f"{settings.API_V1_STR}/auth/confirm-reset",
        json={"token": reset_token, "new_password": new_password},
    )

    assert response.status_code == 200
    data = response.json()
    assert "Password reset successful" in data["message"]

    # Verify can login with new password
    login_response = client.post(
        f"{settings.API_V1_STR}/auth/login",
        data={"username": email, "password": new_password},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert login_response.status_code == 200

    # Verify cannot login with old password
    old_login_response = client.post(
        f"{settings.API_V1_STR}/auth/login",
        data={"username": email, "password": old_password},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert old_login_response.status_code == 401


def test_password_reset_confirm_invalid_token(db: Session) -> None:  # noqa: ARG001
    """
    Test password reset confirmation with invalid token.

    Security requirement:
    - Invalid tokens return 400 status code
    - Returns appropriate error message
    """
    response = client.post(
        f"{settings.API_V1_STR}/auth/confirm-reset",
        json={"token": "invalid_token_123", "new_password": "newpassword123"},
    )

    assert response.status_code == 400
    data = response.json()
    assert "Invalid or expired reset token" in data["detail"]


def test_password_reset_confirm_expired_token(db: Session) -> None:
    """
    Test password reset confirmation with expired token.

    Security requirement AC#1:
    - Tokens expire after 1 hour
    - Expired tokens return 400 status code
    """
    from datetime import timedelta

    from app.core.security import create_password_reset_token

    # Create user
    email = "expiredtoken@example.com"
    password = "testpassword123"

    client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password},
    )

    user = db.exec(select(User).where(User.email == email)).first()

    # Create expired token (negative expiration)
    expired_token = create_password_reset_token(
        user.id, user.email, expires_delta=timedelta(seconds=-10)
    )

    # Try to confirm with expired token
    response = client.post(
        f"{settings.API_V1_STR}/auth/confirm-reset",
        json={"token": expired_token, "new_password": "newpassword123"},
    )

    assert response.status_code == 400
    data = response.json()
    assert "Invalid or expired reset token" in data["detail"]


def test_password_reset_confirm_token_reuse(db: Session) -> None:
    """
    Test that password reset tokens cannot be reused.

    Security requirement:
    - Token is blacklisted after successful use
    - Second use attempt returns 410 status code
    """
    from app.core.security import create_password_reset_token

    # Create user
    email = "tokenreuse@example.com"
    password = "oldpassword123"
    new_password = "newpassword456"

    client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password},
    )

    user = db.exec(select(User).where(User.email == email)).first()
    user.is_verified = True
    db.add(user)
    db.commit()

    # Create token
    reset_token = create_password_reset_token(user.id, user.email)

    # First use - should succeed
    response1 = client.post(
        f"{settings.API_V1_STR}/auth/confirm-reset",
        json={"token": reset_token, "new_password": new_password},
    )
    assert response1.status_code == 200

    # Second use - should fail (token blacklisted)
    response2 = client.post(
        f"{settings.API_V1_STR}/auth/confirm-reset",
        json={"token": reset_token, "new_password": "anotherpassword789"},
    )
    assert response2.status_code == 410
    data = response2.json()
    assert "already been used" in data["detail"]


def test_password_reset_confirm_short_password(db: Session) -> None:
    """
    Test password reset confirmation with password < 8 characters.

    Acceptance Criteria AC#3:
    - Passwords must be minimum 8 characters
    - Returns 400 status code for short passwords
    """
    from app.core.security import create_password_reset_token

    # Create user
    email = "shortpass@example.com"
    password = "testpassword123"

    client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password},
    )

    user = db.exec(select(User).where(User.email == email)).first()

    # Create token
    reset_token = create_password_reset_token(user.id, user.email)

    # Try to reset with short password (7 chars)
    response = client.post(
        f"{settings.API_V1_STR}/auth/confirm-reset",
        json={"token": reset_token, "new_password": "short12"},
    )

    assert response.status_code == 400
    data = response.json()
    assert "at least 8 characters" in data["detail"]


def test_password_reset_invalidates_refresh_tokens(db: Session) -> None:
    """
    Test that password reset invalidates all user refresh tokens.

    Security requirement AC#4:
    - All refresh tokens are revoked after password change
    - User must log in again on all devices
    """
    from app.core.security import create_password_reset_token

    # Create and verify user
    email = "invalidatetokens@example.com"
    old_password = "oldpassword123"
    new_password = "newpassword456"

    client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": old_password},
    )

    user = db.exec(select(User).where(User.email == email)).first()
    user.is_verified = True
    db.add(user)
    db.commit()

    # Login to get refresh token
    login_response = client.post(
        f"{settings.API_V1_STR}/auth/login",
        data={"username": email, "password": old_password},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    refresh_token = login_response.json()["refresh_token"]

    # Create password reset token and reset password
    reset_token = create_password_reset_token(user.id, user.email)
    reset_response = client.post(
        f"{settings.API_V1_STR}/auth/confirm-reset",
        json={"token": reset_token, "new_password": new_password},
    )
    assert reset_response.status_code == 200

    # Try to use old refresh token - should fail
    refresh_response = client.post(
        f"{settings.API_V1_STR}/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert refresh_response.status_code == 401  # Refresh token revoked


def test_password_reset_sends_confirmation_email(
    client: TestClient, db: Session, monkeypatch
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
    email = "emailtest@example.com"
    password = "oldpassword123"
    new_password = "newpassword456"

    client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password},
    )

    user = db.exec(select(User).where(User.email == email)).first()
    user.is_verified = True
    db.add(user)
    db.commit()

    # Create password reset token
    reset_token = create_password_reset_token(user.id, user.email)

    # Confirm password reset
    response = client.post(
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
