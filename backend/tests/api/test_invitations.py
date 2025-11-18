"""
Tests for user invitation system.

Tests cover:
- Invitation creation (owner-only)
- Invitation listing and filtering
- Invitation cancellation and resend
- Registration with invitation token
- Multi-tenant isolation
- RBAC enforcement
- Expiration handling
"""

import uuid
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.config import settings
from app.models import InvitationStatus, Tenant, User, UserInvitation, UserRole


@pytest.mark.asyncio
async def test_owner_can_create_invitation(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test owner can create invitation with valid email and role.

    Acceptance Criteria covered:
    - AC1: Owner can invite users via email
    - AC3: Owner can specify role for invited user
    """
    # Create tenant and owner user
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    from app.core.security import get_password_hash

    owner_email = f"owner-{uuid.uuid4()}@example.com"
    owner = User(
        email=owner_email,
        hashed_password=get_password_hash("password123"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant.id,
        full_name="Test Owner",
    )
    async_db.add(owner)
    await async_db.commit()
    await async_db.refresh(owner)

    # Create JWT token for owner
    from app.core.security import create_access_token

    access_token = create_access_token(
        subject=str(owner.id),
        expires_delta=timedelta(minutes=30),
        tenant_id=owner.tenant_id,
        role=owner.role.value,
        email=owner.email,
    )
    headers = {"Authorization": f"Bearer {access_token}"}

    # Mock Celery task to avoid sending real emails
    with patch("app.workers.tasks.send_invitation_email_task.delay") as mock_task:
        mock_task.return_value = None

        invite_email = f"invitee-{uuid.uuid4()}@example.com"
        response = await async_client.post(
            f"{settings.API_V1_STR}/users/invite",
            json={"email": invite_email, "role": "manager"},
            headers=headers,
        )

    assert response.status_code == 200
    data = response.json()

    # Verify response data
    assert data["email"] == invite_email
    assert data["role"] == "manager"
    assert data["status"] == "pending"
    assert "id" in data
    # Note: token not included in response for security (sent via email only)
    assert "expires_at" in data
    assert "invited_by_email" in data
    assert data["invited_by_email"] == owner_email

    # Verify invitation in database
    result = await async_db.execute(
        select(UserInvitation).where(UserInvitation.email == invite_email)
    )
    invitation = result.scalar_one_or_none()
    assert invitation is not None
    assert invitation.email == invite_email
    assert invitation.role == UserRole.MANAGER
    assert invitation.status == InvitationStatus.PENDING
    assert invitation.tenant_id == tenant.id
    assert invitation.invited_by == owner.id

    # Verify expiration is 7 days from now (within 1 minute tolerance)
    expected_expiry = datetime.utcnow() + timedelta(days=7)
    time_diff = abs((invitation.expires_at - expected_expiry).total_seconds())
    assert time_diff < 60  # Within 1 minute

    # Verify email task was queued
    mock_task.assert_called_once()


@pytest.mark.asyncio
async def test_non_owner_cannot_create_invitation(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test non-owner user cannot create invitations (RBAC enforcement).

    Acceptance Criteria covered:
    - RBAC: Only owners can invite users
    """
    # Create tenant and manager user
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    from app.core.security import get_password_hash

    manager_email = f"manager-{uuid.uuid4()}@example.com"
    manager = User(
        email=manager_email,
        hashed_password=get_password_hash("password123"),
        role=UserRole.MANAGER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant.id,
        full_name="Test Manager",
    )
    async_db.add(manager)
    await async_db.commit()
    await async_db.refresh(manager)

    # Create JWT token for manager
    from app.core.security import create_access_token

    access_token = create_access_token(
        subject=str(manager.id),
        expires_delta=timedelta(minutes=30),
        tenant_id=manager.tenant_id,
        role=manager.role.value,
        email=manager.email,
    )
    headers = {"Authorization": f"Bearer {access_token}"}

    # Attempt to create invitation as manager
    invite_email = f"invitee-{uuid.uuid4()}@example.com"
    response = await async_client.post(
        f"{settings.API_V1_STR}/users/invite",
        json={"email": invite_email, "role": "analyst"},
        headers=headers,
    )

    # Expect 403 Forbidden
    assert response.status_code == 403
    assert "permission" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_invitation_duplicate_email_fails(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test invitation creation fails for duplicate email (user already exists).

    Acceptance Criteria covered:
    - Validation: Cannot invite existing users
    """
    # Create tenant and owner user
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    from app.core.security import get_password_hash

    owner_email = f"owner-{uuid.uuid4()}@example.com"
    owner = User(
        email=owner_email,
        hashed_password=get_password_hash("password123"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant.id,
        full_name="Test Owner",
    )
    async_db.add(owner)
    await async_db.commit()
    await async_db.refresh(owner)

    # Create existing user in same tenant
    existing_email = f"existing-{uuid.uuid4()}@example.com"
    existing_user = User(
        email=existing_email,
        hashed_password=get_password_hash("password123"),
        role=UserRole.ANALYST,
        is_active=True,
        is_verified=True,
        tenant_id=tenant.id,
        full_name="Existing User",
    )
    async_db.add(existing_user)
    await async_db.commit()

    # Create JWT token for owner
    from app.core.security import create_access_token

    access_token = create_access_token(
        subject=str(owner.id),
        expires_delta=timedelta(minutes=30),
        tenant_id=owner.tenant_id,
        role=owner.role.value,
        email=owner.email,
    )
    headers = {"Authorization": f"Bearer {access_token}"}

    # Try to invite existing user
    with patch("app.workers.tasks.send_invitation_email_task.delay"):
        response = await async_client.post(
            f"{settings.API_V1_STR}/users/invite",
            json={"email": existing_email, "role": "manager"},
            headers=headers,
        )

    # Expect 409 Conflict
    assert response.status_code == 409
    assert "already exists" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_register_with_invitation_token(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test invited user can register with invitation token and is automatically added to company.

    Acceptance Criteria covered:
    - AC2: Invited user can register and is automatically added to company
    - AC3: User role is set from invitation
    """
    # Create tenant and owner user
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    from app.core.security import get_password_hash

    owner_email = f"owner-{uuid.uuid4()}@example.com"
    owner = User(
        email=owner_email,
        hashed_password=get_password_hash("password123"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant.id,
        full_name="Test Owner",
    )
    async_db.add(owner)
    await async_db.commit()
    await async_db.refresh(owner)

    # Create invitation
    invite_email = f"invitee-{uuid.uuid4()}@example.com"
    invitation_token = str(uuid.uuid4())
    invitation = UserInvitation(
        email=invite_email,
        token=invitation_token,
        tenant_id=tenant.id,
        role=UserRole.ANALYST,
        invited_by=owner.id,
        status=InvitationStatus.PENDING,
        expires_at=datetime.utcnow() + timedelta(days=7),
    )
    async_db.add(invitation)
    await async_db.commit()
    await async_db.refresh(invitation)

    # Register with invitation token
    with patch("app.utils.send_email"):
        response = await async_client.post(
            f"{settings.API_V1_STR}/auth/register",
            json={
                "email": invite_email,
                "password": "newuserpassword",
                "full_name": "Invited User",
            },
            params={"invitation_token": invitation_token},
        )

    assert response.status_code == 201
    data = response.json()

    # Verify user data
    assert data["email"] == invite_email
    assert data["role"] == "analyst"
    assert data["is_active"] is True
    assert data["is_verified"] is False  # Email verification still required

    # Verify user in database
    result = await async_db.execute(select(User).where(User.email == invite_email))
    user = result.scalar_one_or_none()
    assert user is not None
    assert user.email == invite_email
    assert user.role == UserRole.ANALYST
    assert user.tenant_id == tenant.id

    # Verify invitation status updated to ACCEPTED
    await async_db.refresh(invitation)
    assert invitation.status == InvitationStatus.ACCEPTED


@pytest.mark.asyncio
async def test_register_with_expired_invitation(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test registration with expired invitation token fails with 410 error.

    Acceptance Criteria covered:
    - AC4: Invitation status tracked (expired invitations rejected)
    """
    # Create tenant and owner user
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    from app.core.security import get_password_hash

    owner_email = f"owner-{uuid.uuid4()}@example.com"
    owner = User(
        email=owner_email,
        hashed_password=get_password_hash("password123"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant.id,
        full_name="Test Owner",
    )
    async_db.add(owner)
    await async_db.commit()
    await async_db.refresh(owner)

    # Create expired invitation
    invite_email = f"invitee-{uuid.uuid4()}@example.com"
    invitation_token = str(uuid.uuid4())
    invitation = UserInvitation(
        email=invite_email,
        token=invitation_token,
        tenant_id=tenant.id,
        role=UserRole.MANAGER,
        invited_by=owner.id,
        status=InvitationStatus.PENDING,
        expires_at=datetime.utcnow() - timedelta(days=1),  # Expired yesterday
    )
    async_db.add(invitation)
    await async_db.commit()

    # Try to register with expired token
    response = await async_client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={
            "email": invite_email,
            "password": "newuserpassword",
            "full_name": "Invited User",
        },
        params={"invitation_token": invitation_token},
    )

    # Expect 410 Gone
    assert response.status_code == 410
    assert "expired" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_register_with_email_mismatch(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test registration fails if email doesn't match invitation email.

    Security test: Prevents invitation token hijacking.
    """
    # Create tenant and owner user
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    from app.core.security import get_password_hash

    owner_email = f"owner-{uuid.uuid4()}@example.com"
    owner = User(
        email=owner_email,
        hashed_password=get_password_hash("password123"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant.id,
        full_name="Test Owner",
    )
    async_db.add(owner)
    await async_db.commit()
    await async_db.refresh(owner)

    # Create invitation
    invite_email = f"invitee-{uuid.uuid4()}@example.com"
    invitation_token = str(uuid.uuid4())
    invitation = UserInvitation(
        email=invite_email,
        token=invitation_token,
        tenant_id=tenant.id,
        role=UserRole.VIEWER,
        invited_by=owner.id,
        status=InvitationStatus.PENDING,
        expires_at=datetime.utcnow() + timedelta(days=7),
    )
    async_db.add(invitation)
    await async_db.commit()

    # Try to register with different email
    wrong_email = f"wrong-{uuid.uuid4()}@example.com"
    response = await async_client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={
            "email": wrong_email,
            "password": "newuserpassword",
            "full_name": "Wrong User",
        },
        params={"invitation_token": invitation_token},
    )

    # Expect 400 Bad Request
    assert response.status_code == 400
    assert "email" in response.json()["detail"].lower()
    assert "match" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_owner_can_list_pending_invitations(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test owner can list pending invitations for their company.

    Acceptance Criteria covered:
    - AC5: Owner can view invitations
    - AC6: GET /api/users/invitations endpoint exists
    """
    # Create tenant and owner user
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    from app.core.security import get_password_hash

    owner_email = f"owner-{uuid.uuid4()}@example.com"
    owner = User(
        email=owner_email,
        hashed_password=get_password_hash("password123"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant.id,
        full_name="Test Owner",
    )
    async_db.add(owner)
    await async_db.commit()
    await async_db.refresh(owner)

    # Create invitations
    pending_email = f"pending-{uuid.uuid4()}@example.com"
    pending_invitation = UserInvitation(
        email=pending_email,
        token=str(uuid.uuid4()),
        tenant_id=tenant.id,
        role=UserRole.MANAGER,
        invited_by=owner.id,
        status=InvitationStatus.PENDING,
        expires_at=datetime.utcnow() + timedelta(days=7),
    )
    async_db.add(pending_invitation)

    # Create accepted invitation (should not appear by default)
    accepted_email = f"accepted-{uuid.uuid4()}@example.com"
    accepted_invitation = UserInvitation(
        email=accepted_email,
        token=str(uuid.uuid4()),
        tenant_id=tenant.id,
        role=UserRole.ANALYST,
        invited_by=owner.id,
        status=InvitationStatus.ACCEPTED,
        expires_at=datetime.utcnow() + timedelta(days=7),
    )
    async_db.add(accepted_invitation)

    # Create cancelled invitation (should not appear by default)
    cancelled_email = f"cancelled-{uuid.uuid4()}@example.com"
    cancelled_invitation = UserInvitation(
        email=cancelled_email,
        token=str(uuid.uuid4()),
        tenant_id=tenant.id,
        role=UserRole.VIEWER,
        invited_by=owner.id,
        status=InvitationStatus.CANCELLED,
        expires_at=datetime.utcnow() + timedelta(days=7),
    )
    async_db.add(cancelled_invitation)

    await async_db.commit()

    # Create JWT token for owner
    from app.core.security import create_access_token

    access_token = create_access_token(
        subject=str(owner.id),
        expires_delta=timedelta(minutes=30),
        tenant_id=owner.tenant_id,
        role=owner.role.value,
        email=owner.email,
    )
    headers = {"Authorization": f"Bearer {access_token}"}

    # List invitations (default: pending + accepted only)
    response = await async_client.get(
        f"{settings.API_V1_STR}/users/invitations",
        headers=headers,
    )

    assert response.status_code == 200
    response_data = response.json()

    # Response is UserInvitationsPublic schema with data and count
    assert "data" in response_data
    assert "count" in response_data
    invitations = response_data["data"]

    # Should only show PENDING and ACCEPTED invitations (2 total)
    assert len(invitations) == 2
    assert response_data["count"] == 2
    emails = [inv["email"] for inv in invitations]
    assert pending_email in emails
    assert accepted_email in emails
    assert cancelled_email not in emails


@pytest.mark.asyncio
async def test_tenant_isolation_invitations(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test owner cannot see invitations from other tenants (multi-tenant isolation).

    Security test: Verifies tenant isolation.
    """
    # Create two tenants with owners
    tenant1 = Tenant()
    tenant2 = Tenant()
    async_db.add_all([tenant1, tenant2])
    await async_db.commit()
    await async_db.refresh(tenant1)
    await async_db.refresh(tenant2)

    from app.core.security import get_password_hash

    # Owner 1
    owner1_email = f"owner1-{uuid.uuid4()}@example.com"
    owner1 = User(
        email=owner1_email,
        hashed_password=get_password_hash("password123"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant1.id,
        full_name="Test Owner 1",
    )
    async_db.add(owner1)

    # Owner 2
    owner2_email = f"owner2-{uuid.uuid4()}@example.com"
    owner2 = User(
        email=owner2_email,
        hashed_password=get_password_hash("password123"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant2.id,
        full_name="Test Owner 2",
    )
    async_db.add(owner2)

    await async_db.commit()
    await async_db.refresh(owner1)
    await async_db.refresh(owner2)

    # Create invitation for tenant 1
    tenant1_invite_email = f"tenant1-invite-{uuid.uuid4()}@example.com"
    tenant1_invitation = UserInvitation(
        email=tenant1_invite_email,
        token=str(uuid.uuid4()),
        tenant_id=tenant1.id,
        role=UserRole.MANAGER,
        invited_by=owner1.id,
        status=InvitationStatus.PENDING,
        expires_at=datetime.utcnow() + timedelta(days=7),
    )
    async_db.add(tenant1_invitation)

    # Create invitation for tenant 2
    tenant2_invite_email = f"tenant2-invite-{uuid.uuid4()}@example.com"
    tenant2_invitation = UserInvitation(
        email=tenant2_invite_email,
        token=str(uuid.uuid4()),
        tenant_id=tenant2.id,
        role=UserRole.ANALYST,
        invited_by=owner2.id,
        status=InvitationStatus.PENDING,
        expires_at=datetime.utcnow() + timedelta(days=7),
    )
    async_db.add(tenant2_invitation)

    await async_db.commit()

    # Create JWT token for owner1
    from app.core.security import create_access_token

    access_token = create_access_token(
        subject=str(owner1.id),
        expires_delta=timedelta(minutes=30),
        tenant_id=owner1.tenant_id,
        role=owner1.role.value,
        email=owner1.email,
    )
    headers = {"Authorization": f"Bearer {access_token}"}

    # Owner 1 lists invitations - should only see tenant 1 invitations
    response = await async_client.get(
        f"{settings.API_V1_STR}/users/invitations",
        headers=headers,
    )

    assert response.status_code == 200
    response_data = response.json()

    # Response is UserInvitationsPublic schema
    assert "data" in response_data
    invitations = response_data["data"]

    # Should only see tenant 1 invitation
    assert len(invitations) == 1
    assert invitations[0]["email"] == tenant1_invite_email
    # Should NOT see tenant 2 invitation
    emails = [inv["email"] for inv in invitations]
    assert tenant2_invite_email not in emails


@pytest.mark.asyncio
async def test_owner_can_cancel_pending_invitation(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test owner can cancel pending invitation.

    Acceptance Criteria covered:
    - AC5: Owner can cancel pending invitations
    - AC6: DELETE /api/users/invitations/{id} endpoint exists
    """
    # Create tenant and owner user
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    from app.core.security import get_password_hash

    owner_email = f"owner-{uuid.uuid4()}@example.com"
    owner = User(
        email=owner_email,
        hashed_password=get_password_hash("password123"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant.id,
        full_name="Test Owner",
    )
    async_db.add(owner)
    await async_db.commit()
    await async_db.refresh(owner)

    # Create pending invitation
    invite_email = f"pending-{uuid.uuid4()}@example.com"
    invitation = UserInvitation(
        email=invite_email,
        token=str(uuid.uuid4()),
        tenant_id=tenant.id,
        role=UserRole.MANAGER,
        invited_by=owner.id,
        status=InvitationStatus.PENDING,
        expires_at=datetime.utcnow() + timedelta(days=7),
    )
    async_db.add(invitation)
    await async_db.commit()
    await async_db.refresh(invitation)

    # Create JWT token for owner
    from app.core.security import create_access_token

    access_token = create_access_token(
        subject=str(owner.id),
        expires_delta=timedelta(minutes=30),
        tenant_id=owner.tenant_id,
        role=owner.role.value,
        email=owner.email,
    )
    headers = {"Authorization": f"Bearer {access_token}"}

    # Cancel invitation
    response = await async_client.delete(
        f"{settings.API_V1_STR}/users/invitations/{invitation.id}",
        headers=headers,
    )

    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert "cancelled" in data["message"].lower()

    # Verify invitation status updated
    await async_db.refresh(invitation)
    assert invitation.status == InvitationStatus.CANCELLED


@pytest.mark.asyncio
async def test_owner_can_resend_invitation_with_expiration_reset(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test owner can resend invitation and expiration is reset to +7 days.

    Acceptance Criteria covered:
    - AC5: Owner can resend pending invitations
    - Expiration reset functionality
    """
    # Create tenant and owner user
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    from app.core.security import get_password_hash

    owner_email = f"owner-{uuid.uuid4()}@example.com"
    owner = User(
        email=owner_email,
        hashed_password=get_password_hash("password123"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant.id,
        full_name="Test Owner",
    )
    async_db.add(owner)
    await async_db.commit()
    await async_db.refresh(owner)

    # Create pending invitation with expiration in 1 day
    invite_email = f"pending-{uuid.uuid4()}@example.com"
    old_expiration = datetime.utcnow() + timedelta(days=1)
    invitation = UserInvitation(
        email=invite_email,
        token=str(uuid.uuid4()),
        tenant_id=tenant.id,
        role=UserRole.ANALYST,
        invited_by=owner.id,
        status=InvitationStatus.PENDING,
        expires_at=old_expiration,
    )
    async_db.add(invitation)
    await async_db.commit()
    await async_db.refresh(invitation)

    # Create JWT token for owner
    from app.core.security import create_access_token

    access_token = create_access_token(
        subject=str(owner.id),
        expires_delta=timedelta(minutes=30),
        tenant_id=owner.tenant_id,
        role=owner.role.value,
        email=owner.email,
    )
    headers = {"Authorization": f"Bearer {access_token}"}

    # Resend invitation
    with patch("app.workers.tasks.send_invitation_email_task.delay") as mock_task:
        mock_task.return_value = None

        response = await async_client.post(
            f"{settings.API_V1_STR}/users/invitations/{invitation.id}/resend",
            headers=headers,
        )

    assert response.status_code == 200
    data = response.json()

    # Verify response shows updated expiration
    assert "expires_at" in data
    new_expiry_str = data["expires_at"]

    # Verify invitation expiration reset in database
    await async_db.refresh(invitation)
    expected_expiry = datetime.utcnow() + timedelta(days=7)
    time_diff = abs((invitation.expires_at - expected_expiry).total_seconds())
    assert time_diff < 60  # Within 1 minute

    # Verify expiration was actually updated (should be ~6 days later than old)
    days_extended = (invitation.expires_at - old_expiration).days
    assert days_extended >= 5  # Should be about 6 days

    # Verify email task was queued
    mock_task.assert_called_once()


@pytest.mark.asyncio
async def test_owner_cannot_cancel_other_tenant_invitation(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test owner cannot cancel invitation from different tenant (security).

    Security test: Verifies tenant isolation for cancellation.
    """
    # Create two tenants with owners
    tenant1 = Tenant()
    tenant2 = Tenant()
    async_db.add_all([tenant1, tenant2])
    await async_db.commit()
    await async_db.refresh(tenant1)
    await async_db.refresh(tenant2)

    from app.core.security import get_password_hash

    # Owner 1
    owner1_email = f"owner1-{uuid.uuid4()}@example.com"
    owner1 = User(
        email=owner1_email,
        hashed_password=get_password_hash("password123"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant1.id,
        full_name="Test Owner 1",
    )
    async_db.add(owner1)

    # Owner 2
    owner2_email = f"owner2-{uuid.uuid4()}@example.com"
    owner2 = User(
        email=owner2_email,
        hashed_password=get_password_hash("password123"),
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
        tenant_id=tenant2.id,
        full_name="Test Owner 2",
    )
    async_db.add(owner2)

    await async_db.commit()
    await async_db.refresh(owner1)
    await async_db.refresh(owner2)

    # Create invitation for tenant 2
    tenant2_invite_email = f"tenant2-invite-{uuid.uuid4()}@example.com"
    tenant2_invitation = UserInvitation(
        email=tenant2_invite_email,
        token=str(uuid.uuid4()),
        tenant_id=tenant2.id,
        role=UserRole.MANAGER,
        invited_by=owner2.id,
        status=InvitationStatus.PENDING,
        expires_at=datetime.utcnow() + timedelta(days=7),
    )
    async_db.add(tenant2_invitation)
    await async_db.commit()
    await async_db.refresh(tenant2_invitation)

    # Create JWT token for owner1
    from app.core.security import create_access_token

    access_token = create_access_token(
        subject=str(owner1.id),
        expires_delta=timedelta(minutes=30),
        tenant_id=owner1.tenant_id,
        role=owner1.role.value,
        email=owner1.email,
    )
    headers = {"Authorization": f"Bearer {access_token}"}

    # Owner 1 tries to cancel tenant 2's invitation
    response = await async_client.delete(
        f"{settings.API_V1_STR}/users/invitations/{tenant2_invitation.id}",
        headers=headers,
    )

    # Expect 403 Forbidden
    assert response.status_code == 403
    detail = response.json()["detail"].lower()
    assert "cannot" in detail or "forbidden" in detail or "company" in detail

    # Verify invitation status unchanged
    await async_db.refresh(tenant2_invitation)
    assert tenant2_invitation.status == InvitationStatus.PENDING
