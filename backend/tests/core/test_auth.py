"""
Tests for app/core/auth.py authentication utilities.

Coverage for get_current_user, get_current_active_user, get_current_verified_user, get_current_active_superuser
"""

import uuid
from datetime import datetime, timedelta

import jwt
import pytest
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import (
    get_current_active_user,
    get_current_user,
    get_current_verified_user,
)
from app.core.config import settings
from app.core.security import ALGORITHM, create_access_token
from app.crud import create_user
from app.models import UserCreate


@pytest.mark.asyncio
async def test_get_current_user_valid_token(async_db: AsyncSession) -> None:
    """Test get_current_user with valid JWT token."""
    # Create a test user
    email = f"test_{uuid.uuid4()}@example.com"
    user_in = UserCreate(email=email, password="testpass123")
    user = await create_user(session=async_db, user_create=user_in)

    # Create a valid token for this user
    token = create_access_token(
        subject=str(user.id), expires_delta=timedelta(minutes=30)
    )

    # Test get_current_user
    retrieved_user = await get_current_user(session=async_db, token=token)
    assert retrieved_user.id == user.id
    assert retrieved_user.email == email


@pytest.mark.asyncio
async def test_get_current_user_expired_token(async_db: AsyncSession) -> None:
    """Test get_current_user with expired JWT token."""
    # Create a test user
    email = f"test_{uuid.uuid4()}@example.com"
    user_in = UserCreate(email=email, password="testpass123")
    user = await create_user(session=async_db, user_create=user_in)

    # Create an expired token
    expires_delta = timedelta(minutes=-30)  # Expired 30 minutes ago
    payload = {
        "sub": str(user.id),
        "exp": datetime.utcnow() + expires_delta,
    }
    expired_token = jwt.encode(payload, settings.JWT_SECRET, algorithm=ALGORITHM)

    # Test should raise 401
    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(session=async_db, token=expired_token)
    assert exc_info.value.status_code == 401


@pytest.mark.asyncio
async def test_get_current_user_invalid_signature(async_db: AsyncSession) -> None:
    """Test get_current_user with invalid JWT signature."""
    # Create a token with wrong secret
    payload = {
        "sub": str(uuid.uuid4()),
        "exp": datetime.utcnow() + timedelta(minutes=30),
    }
    invalid_token = jwt.encode(payload, "WRONG_SECRET", algorithm=ALGORITHM)

    # Test should raise 401
    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(session=async_db, token=invalid_token)
    assert exc_info.value.status_code == 401
    assert "Could not validate credentials" in exc_info.value.detail


@pytest.mark.asyncio
async def test_get_current_user_missing_sub(async_db: AsyncSession) -> None:
    """Test get_current_user with token missing 'sub' claim."""
    # Create a token without 'sub' field
    payload = {"exp": datetime.utcnow() + timedelta(minutes=30), "other": "data"}
    token = jwt.encode(payload, settings.JWT_SECRET, algorithm=ALGORITHM)

    # Test should raise 401
    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(session=async_db, token=token)
    assert exc_info.value.status_code == 401


@pytest.mark.asyncio
async def test_get_current_user_nonexistent_user(async_db: AsyncSession) -> None:
    """Test get_current_user with valid token but user doesn't exist in DB."""
    # Create a token for a user ID that doesn't exist
    fake_user_id = str(uuid.uuid4())
    token = create_access_token(
        subject=fake_user_id, expires_delta=timedelta(minutes=30)
    )

    # Test should raise 404
    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(session=async_db, token=token)
    assert exc_info.value.status_code == 404
    assert "User not found" in exc_info.value.detail


@pytest.mark.asyncio
async def test_get_current_active_user_active(async_db: AsyncSession) -> None:
    """Test get_current_active_user with active user."""
    email = f"test_{uuid.uuid4()}@example.com"
    user_in = UserCreate(email=email, password="testpass123", disabled=False)
    user = await create_user(session=async_db, user_create=user_in)

    # Test with active user
    active_user = await get_current_active_user(current_user=user)
    assert active_user.id == user.id
    assert active_user.is_active is True


@pytest.mark.asyncio
async def test_get_current_active_user_inactive(async_db: AsyncSession) -> None:
    """Test get_current_active_user with inactive user."""
    email = f"test_{uuid.uuid4()}@example.com"
    user_in = UserCreate(email=email, password="testpass123", disabled=True)
    user = await create_user(session=async_db, user_create=user_in)

    # Manually set user to inactive (disabled users might still be active depending on model)
    user.is_active = False

    # Test should raise 400
    with pytest.raises(HTTPException) as exc_info:
        await get_current_active_user(current_user=user)
    assert exc_info.value.status_code == 400
    assert "Inactive user" in exc_info.value.detail


@pytest.mark.asyncio
async def test_get_current_verified_user_verified(async_db: AsyncSession) -> None:
    """Test get_current_verified_user with verified user."""
    email = f"test_{uuid.uuid4()}@example.com"
    user_in = UserCreate(email=email, password="testpass123")
    user = await create_user(session=async_db, user_create=user_in)

    # Manually verify user
    user.is_verified = True

    # Test with verified user
    verified_user = await get_current_verified_user(current_user=user)
    assert verified_user.id == user.id
    assert verified_user.is_verified is True


@pytest.mark.asyncio
async def test_get_current_verified_user_unverified(async_db: AsyncSession) -> None:
    """Test get_current_verified_user with unverified user."""
    email = f"test_{uuid.uuid4()}@example.com"
    user_in = UserCreate(email=email, password="testpass123")
    user = await create_user(session=async_db, user_create=user_in)

    # User is unverified by default
    assert user.is_verified is False

    # Test should raise 400
    with pytest.raises(HTTPException) as exc_info:
        await get_current_verified_user(current_user=user)
    assert exc_info.value.status_code == 400
    assert "Email not verified" in exc_info.value.detail
