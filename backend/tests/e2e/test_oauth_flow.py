"""
E2E tests for Google OAuth authorization code flow (Story 3-0-9).

This test suite validates the complete OAuth flow with mocked Google provider,
ensuring that:
1. The backend returns JSON responses (not RedirectResponse)
2. All 7 steps of the OAuth authorization code flow work correctly
3. Users are created with proper verification status
4. OAuth accounts are linked correctly
5. Generated tokens are valid and functional

This test would have caught the Story 3-0-6 OAuth callback issue where the
backend incorrectly returned RedirectResponse instead of JSON.

Test Strategy:
- Mock external Google OAuth API calls only (not internal app components)
- Use real database, Redis, and FastAPI app (integration-style E2E)
- Validate response format explicitly (Content-Type header, JSON parsing)
- Verify database state after OAuth flow completes
- Test error scenarios (invalid code, expired state, etc.)

Performance Target: < 5 seconds per test
Coverage: All 7 OAuth flow steps + 4 error scenarios
"""

from unittest.mock import AsyncMock, patch
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi import status
from httpx import AsyncClient
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.models import OAuthAccount, User
from tests.utils.utils import random_email


@pytest.mark.e2e
@pytest.mark.smoke
@pytest.mark.asyncio
async def test_complete_oauth_authorization_code_flow(
    async_client: AsyncClient,
    async_db: AsyncSession,
    clear_redis: Redis,
) -> None:
    """
    Test complete OAuth authorization code flow (all 7 steps).

    This E2E test validates the full OAuth flow:
    1. GET /auth/google/authorize → authorization URL with state
    2. (Simulated) User authorizes on Google consent screen
    3. Mock Google token exchange (fetch_token)
    4. Mock Google userinfo endpoint (get userinfo)
    5. GET /auth/google/callback → JSON response with tokens
    6. Verify user created with is_verified=True
    7. Verify generated tokens work with /users/me

    CRITICAL REGRESSION TEST:
    This test explicitly validates the backend returns JSON (not RedirectResponse),
    which would have caught the Story 3-0-6 OAuth callback issue.

    Success Criteria (AC#2, AC#3):
    - All 7 steps execute successfully
    - Response Content-Type is 'application/json'
    - Response contains access_token, refresh_token, token_type
    - User created with correct OAuth account linkage
    - Tokens are valid for protected endpoints
    """
    # ==============================================================================
    # STEP 1: Get authorization URL from backend
    # ==============================================================================
    response = await async_client.get("/api/v1/auth/google/authorize")

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "authorization_url" in data
    assert data["authorization_url"].startswith("https://accounts.google.com")

    # Extract state parameter from authorization URL
    parsed_url = urlparse(data["authorization_url"])
    query_params = parse_qs(parsed_url.query)
    state = query_params["state"][0]
    assert len(state) > 0, "State parameter should be generated"

    # ==============================================================================
    # STEP 2: (Simulated) User authorizes on Google consent screen
    # ==============================================================================
    # In real flow, user would:
    # 1. Be redirected to Google OAuth consent screen
    # 2. Authorize the application
    # 3. Google redirects back with authorization code
    #
    # For testing, we skip this step and generate a fake authorization code
    fake_authorization_code = "fake_google_auth_code_12345"

    # ==============================================================================
    # STEP 3: Mock Google OAuth API responses
    # ==============================================================================
    # Mock data that would come from Google
    test_email = random_email()  # Use unique email for test isolation
    mock_token_response = {
        "access_token": "fake_google_access_token",
        "refresh_token": "fake_google_refresh_token",
        "expires_in": 3600,
        "token_type": "Bearer",
    }

    mock_userinfo = {
        "sub": "1234567890",  # Google user ID
        "email": test_email,
        "email_verified": True,
        "name": "Test OAuth User",
        "given_name": "Test",
        "family_name": "User",
        "picture": "https://example.com/photo.jpg",
    }

    # ==============================================================================
    # STEP 4-5: Call OAuth callback with mocked Google API
    # ==============================================================================
    with patch("app.core.oauth.google_oauth_client") as mock_oauth_client:
        # Mock get_access_token (exchanges code for token)
        mock_oauth_client.get_access_token = AsyncMock(return_value=mock_token_response)

        # Mock get_id_email (gets user ID and email from token)
        mock_oauth_client.get_id_email = AsyncMock(
            return_value=(mock_userinfo["sub"], mock_userinfo["email"])
        )

        # Mock the userinfo endpoint (httpx.AsyncClient)
        with patch("httpx.AsyncClient") as mock_httpx_client_class:
            # Create mock for the context manager (__aenter__ and __aexit__)
            mock_httpx_instance = AsyncMock()
            mock_httpx_client_class.return_value.__aenter__.return_value = (
                mock_httpx_instance
            )
            mock_httpx_client_class.return_value.__aexit__.return_value = AsyncMock()

            # Mock the .get() method of the client instance
            mock_get_response = AsyncMock()
            mock_get_response.json = lambda: mock_userinfo
            mock_get_response.raise_for_status = lambda: None
            mock_httpx_instance.get = AsyncMock(return_value=mock_get_response)

            # Call callback endpoint with authorization code and state
            response = await async_client.get(
                f"/api/v1/auth/google/callback?code={fake_authorization_code}&state={state}"
            )

    # ==============================================================================
    # STEP 5: Validate JSON response format (CRITICAL for Story 3-0-6 regression)
    # ==============================================================================
    assert response.status_code == status.HTTP_200_OK, (
        f"Expected 200 OK, got {response.status_code}. " f"Response: {response.text}"
    )

    # CRITICAL: Verify response is JSON, not RedirectResponse
    content_type = response.headers.get("content-type", "")
    assert "application/json" in content_type, (
        f"Expected Content-Type to contain 'application/json', "
        f"got '{content_type}'. This indicates backend may be returning "
        f"RedirectResponse instead of JSON (Story 3-0-6 issue)."
    )

    # Parse JSON response (would fail if backend returned redirect HTML)
    data = response.json()
    assert "access_token" in data, "Response missing access_token field"
    assert "refresh_token" in data, "Response missing refresh_token field"
    assert "token_type" in data, "Response missing token_type field"
    assert data["token_type"] == "bearer", "Token type should be 'bearer'"

    # Store tokens for Step 7
    access_token = data["access_token"]

    # ==============================================================================
    # STEP 6: Verify user created in database with OAuth account
    # ==============================================================================
    # Query User table
    result = await async_db.execute(select(User).where(User.email == test_email))
    user = result.scalar_one_or_none()

    assert user is not None, f"User not created for email: {test_email}"
    assert (
        user.is_verified is True
    ), "OAuth users should be auto-verified (email confirmed by Google)"
    assert user.email == test_email
    assert (
        user.full_name == mock_userinfo["name"]
    ), "User name not set from Google profile"

    # Query OAuthAccount table
    result = await async_db.execute(
        select(OAuthAccount).where(OAuthAccount.user_id == user.id)
    )
    oauth_account = result.scalar_one_or_none()

    assert (
        oauth_account is not None
    ), f"OAuth account not created for user_id: {user.id}"
    assert oauth_account.oauth_name == "google", "OAuth provider should be 'google'"
    assert oauth_account.account_email == test_email
    assert (
        oauth_account.account_id == mock_userinfo["sub"]
    ), "OAuth account_id should match Google sub (user ID)"

    # ==============================================================================
    # STEP 7: Verify tokens work with protected endpoints
    # ==============================================================================
    # Call /users/me to verify access token is valid
    response = await async_client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )

    assert response.status_code == status.HTTP_200_OK, (
        f"Generated access token failed to authenticate. "
        f"Status: {response.status_code}, Response: {response.text}"
    )

    user_data = response.json()
    assert user_data["email"] == test_email
    assert user_data["is_verified"] is True

    # ==============================================================================
    # TEST COMPLETE: All 7 OAuth steps validated successfully
    # ==============================================================================


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_oauth_callback_invalid_authorization_code(
    async_client: AsyncClient,
    clear_redis: Redis,
) -> None:
    """
    Test OAuth callback with invalid authorization code (AC#4).

    Error Scenario: Google rejects authorization code during token exchange
    Expected: Backend returns 400 Bad Request with clear error message
    """
    # Step 1: Get valid state from authorize endpoint
    response = await async_client.get("/api/v1/auth/google/authorize")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    parsed_url = urlparse(data["authorization_url"])
    query_params = parse_qs(parsed_url.query)
    state = query_params["state"][0]

    # Step 2: Mock Google OAuth to raise error on invalid code
    with patch("app.core.oauth.google_oauth_client") as mock_oauth_client:
        # Simulate Google API rejecting invalid authorization code
        mock_oauth_client.get_access_token = AsyncMock(
            side_effect=Exception("invalid_grant: Invalid authorization code")
        )

        # Call callback with invalid code
        response = await async_client.get(
            f"/api/v1/auth/google/callback?code=INVALID_CODE&state={state}"
        )

    # Verify error response
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    data = response.json()
    assert "detail" in data
    assert "failed to authenticate" in data["detail"].lower()


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_oauth_callback_expired_state(
    async_client: AsyncClient,
) -> None:
    """
    Test OAuth callback with expired/invalid state parameter (AC#4).

    Error Scenario: State parameter not found in Redis (expired or never existed)
    Expected: Backend returns 400 Bad Request (CSRF protection)
    Security: Prevents CSRF attacks
    """
    fake_code = "fake_auth_code"
    expired_state = "expired_state_parameter_xyz"

    # Mock Google OAuth client (won't be called due to state validation)
    with patch("app.core.oauth.google_oauth_client") as mock_oauth_client:
        mock_oauth_client.get_access_token = AsyncMock()

        # Call callback with expired/invalid state
        response = await async_client.get(
            f"/api/v1/auth/google/callback?code={fake_code}&state={expired_state}"
        )

    # Verify CSRF protection triggered
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    data = response.json()
    assert "detail" in data
    assert "invalid or expired state" in data["detail"].lower()


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_oauth_callback_google_api_error(
    async_client: AsyncClient,
    clear_redis: Redis,
) -> None:
    """
    Test OAuth callback when Google userinfo API returns error (AC#4).

    Error Scenario: Google userinfo endpoint returns 500 Internal Server Error
    Expected: Backend handles gracefully and returns 400 Bad Request
    """
    # Step 1: Get valid state
    response = await async_client.get("/api/v1/auth/google/authorize")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    parsed_url = urlparse(data["authorization_url"])
    query_params = parse_qs(parsed_url.query)
    state = query_params["state"][0]

    # Step 2: Mock successful token exchange but failed userinfo fetch
    with patch("app.core.oauth.google_oauth_client") as mock_oauth_client:
        mock_oauth_client.get_access_token = AsyncMock(
            return_value={
                "access_token": "fake_token",
                "expires_in": 3600,
                "token_type": "Bearer",
            }
        )

        # Mock get_id_email to raise error (simulating Google API failure)
        mock_oauth_client.get_id_email = AsyncMock(
            side_effect=Exception("Google API error: Service unavailable")
        )

        # Call callback
        response = await async_client.get(
            f"/api/v1/auth/google/callback?code=fake_code&state={state}"
        )

    # Verify error handling
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    data = response.json()
    assert "detail" in data


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_oauth_callback_missing_parameters(
    async_client: AsyncClient,
) -> None:
    """
    Test OAuth callback with missing required parameters (AC#4).

    Error Scenario: Missing code or state query parameters
    Expected: Backend returns 422 Unprocessable Entity (FastAPI validation error)
    """
    # Test missing code parameter
    response = await async_client.get("/api/v1/auth/google/callback?state=some_state")
    assert response.status_code in [
        status.HTTP_422_UNPROCESSABLE_ENTITY,
        status.HTTP_400_BAD_REQUEST,
    ], "Missing 'code' parameter should trigger validation error"

    # Test missing state parameter
    response = await async_client.get("/api/v1/auth/google/callback?code=some_code")
    assert response.status_code in [
        status.HTTP_422_UNPROCESSABLE_ENTITY,
        status.HTTP_400_BAD_REQUEST,
    ], "Missing 'state' parameter should trigger validation error"

    # Test missing both parameters
    response = await async_client.get("/api/v1/auth/google/callback")
    assert response.status_code in [
        status.HTTP_422_UNPROCESSABLE_ENTITY,
        status.HTTP_400_BAD_REQUEST,
    ], "Missing both parameters should trigger validation error"


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_oauth_flow_account_merging_existing_user(
    async_client: AsyncClient,
    async_db: AsyncSession,
    clear_redis: Redis,
) -> None:
    """
    Test OAuth flow when user already exists with email/password (account merging).

    Scenario: User registered with email/password, then logs in with Google OAuth
    Expected:
    - OAuth account linked to existing user
    - User not duplicated
    - Both auth methods work for same user
    """
    # Create existing user with email/password
    test_email = random_email()
    existing_user = User(
        email=test_email,
        hashed_password="$2b$12$fake_hash",  # Fake bcrypt hash
        is_verified=False,  # Not verified yet
        full_name="Existing User",
    )
    async_db.add(existing_user)
    await async_db.commit()
    await async_db.refresh(existing_user)

    # Now complete OAuth flow with same email
    response = await async_client.get("/api/v1/auth/google/authorize")
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    parsed_url = urlparse(data["authorization_url"])
    query_params = parse_qs(parsed_url.query)
    state = query_params["state"][0]

    # Mock Google OAuth responses
    mock_token_response = {
        "access_token": "fake_token",
        "refresh_token": "fake_refresh",
        "expires_in": 3600,
        "token_type": "Bearer",
    }

    mock_userinfo = {
        "sub": "google_user_id_123",
        "email": test_email,  # Same email as existing user
        "email_verified": True,
        "name": "OAuth Name",
    }

    with patch("app.core.oauth.google_oauth_client") as mock_oauth_client:
        mock_oauth_client.get_access_token = AsyncMock(return_value=mock_token_response)
        mock_oauth_client.get_id_email = AsyncMock(
            return_value=(mock_userinfo["sub"], mock_userinfo["email"])
        )

        with patch("httpx.AsyncClient") as mock_httpx_client_class:
            mock_httpx_instance = AsyncMock()
            mock_httpx_client_class.return_value.__aenter__.return_value = (
                mock_httpx_instance
            )
            mock_httpx_client_class.return_value.__aexit__.return_value = AsyncMock()

            mock_get_response = AsyncMock()
            mock_get_response.json = lambda: mock_userinfo
            mock_get_response.raise_for_status = lambda: None
            mock_httpx_instance.get = AsyncMock(return_value=mock_get_response)

            response = await async_client.get(
                f"/api/v1/auth/google/callback?code=fake_code&state={state}"
            )

    # Verify successful response
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert "access_token" in data

    # Verify only ONE user exists (not duplicated)
    result = await async_db.execute(select(User).where(User.email == test_email))
    users = result.scalars().all()
    assert len(users) == 1, "User should not be duplicated during account merging"

    user = users[0]
    assert user.id == existing_user.id, "OAuth should link to existing user"

    # Verify OAuth account was linked
    result = await async_db.execute(
        select(OAuthAccount).where(OAuthAccount.user_id == user.id)
    )
    oauth_account = result.scalar_one_or_none()
    assert oauth_account is not None, "OAuth account should be linked to existing user"
    assert oauth_account.oauth_name == "google"
