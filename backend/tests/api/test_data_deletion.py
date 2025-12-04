"""
Tests for Data Deletion Endpoints - Story 4.5.1.

Story 4.5.1: Data Deletion by Time Period
Test Coverage:
- AC#1: RBAC - only owner/manager can delete
- AC#2: Available periods listing (months/days with data)
- AC#3: Deletion preview with impact summary
- AC#5: Two-step confirmation (type "ELIMINAR")
- AC#6: Actual deletion execution
- AC#7: Audit logging
"""

import uuid
from datetime import datetime, timedelta

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import text
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.config import settings
from app.models import AuditLog, Company, Location, Tenant, Transaction, User, UserRole
from app.services.audit_service import AuditService
from tests.utils.utils import test_email as create_test_email

# ============================================================================
# Test Fixtures for Data Deletion Testing
# ============================================================================


@pytest_asyncio.fixture
async def deletion_test_setup(async_db: AsyncSession, async_client: AsyncClient):
    """
    Create a complete test setup with:
    - Tenant
    - Company
    - Location
    - User (owner)
    - Sample transactions for different periods
    """
    # Create tenant
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.flush()

    # Create company
    company = Company(
        tenant_id=tenant.id,
        name="Test Company for Deletion",
        country="CL",
        identifier=f"99.{uuid.uuid4().hex[:3]}.{uuid.uuid4().hex[:3]}-K",
        industry="Restaurant",
    )
    async_db.add(company)
    await async_db.flush()

    # Create location
    location = Location(
        company_id=company.id,
        name="Test Location",
        address="Test Address, Santiago",
        is_primary=True,
    )
    async_db.add(location)
    await async_db.flush()

    # Create test user (owner)
    email = create_test_email("deletion-test-owner")
    password = "testpassword123"

    # Register user
    register_response = await async_client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password, "full_name": "Deletion Test User"},
    )
    assert register_response.status_code == 201
    user_id = register_response.json()["id"]

    # Fetch and update user
    result = await async_db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one()
    user.is_verified = True
    user.tenant_id = tenant.id
    user.role = UserRole.OWNER
    async_db.add(user)
    await async_db.commit()

    # Create UserCompany record for RBAC
    from app.models import UserCompany

    user_company = UserCompany(
        user_id=user.id,
        company_id=company.id,
        role="owner",
    )
    async_db.add(user_company)
    await async_db.commit()

    # Login to get token
    login_response = await async_client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data={"username": email, "password": password},
    )
    assert login_response.status_code == 200
    token = login_response.json()["access_token"]

    # Create sample transactions for January 2024 (10 transactions)
    jan_2024 = datetime(2024, 1, 15, 10, 0, 0)
    for i in range(10):
        tx = Transaction(
            company_id=company.id,
            location_id=location.id,
            transaction_dt=jan_2024 + timedelta(hours=i),
            transaction_id=f"TX-JAN-{i:03d}",
            product_id=f"PROD-{i:03d}",
            quantity=1.0,
            price_total=1000.0 + (i * 100),
        )
        async_db.add(tx)

    # Create sample transactions for February 2024 (5 transactions)
    feb_2024 = datetime(2024, 2, 20, 10, 0, 0)
    for i in range(5):
        tx = Transaction(
            company_id=company.id,
            location_id=location.id,
            transaction_dt=feb_2024 + timedelta(hours=i),
            transaction_id=f"TX-FEB-{i:03d}",
            product_id=f"PROD-{i:03d}",
            quantity=2.0,
            price_total=2000.0 + (i * 200),
        )
        async_db.add(tx)

    # Create transactions for a specific day (2024-01-15)
    jan_15_2024 = datetime(2024, 1, 15, 8, 0, 0)
    for i in range(3):
        tx = Transaction(
            company_id=company.id,
            location_id=location.id,
            transaction_dt=jan_15_2024 + timedelta(minutes=i * 30),
            transaction_id=f"TX-JAN15-{i:03d}",
            product_id=f"PROD-DAY-{i:03d}",
            quantity=1.0,
            price_total=500.0,
        )
        async_db.add(tx)

    await async_db.commit()

    return {
        "tenant": tenant,
        "company": company,
        "location": location,
        "user": user,
        "token": token,
        "email": email,
        "password": password,
    }


@pytest_asyncio.fixture
async def viewer_user_setup(
    async_db: AsyncSession, async_client: AsyncClient, deletion_test_setup
):
    """Create a viewer user for the same company (should be denied access)."""
    company = deletion_test_setup["company"]
    tenant = deletion_test_setup["tenant"]

    # Create viewer user
    email = create_test_email("deletion-test-viewer")
    password = "testpassword123"

    register_response = await async_client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password, "full_name": "Viewer User"},
    )
    assert register_response.status_code == 201
    user_id = register_response.json()["id"]

    # Update user with viewer role
    result = await async_db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one()
    user.is_verified = True
    user.tenant_id = tenant.id
    user.role = UserRole.VIEWER
    async_db.add(user)
    await async_db.commit()

    # Create UserCompany record with viewer role
    from app.models import UserCompany

    user_company = UserCompany(
        user_id=user.id,
        company_id=company.id,
        role="viewer",
    )
    async_db.add(user_company)
    await async_db.commit()

    # Login
    login_response = await async_client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data={"username": email, "password": password},
    )
    token = login_response.json()["access_token"]

    return {"user": user, "token": token}


# ============================================================================
# AC#1: RBAC Tests - Only Owner/Manager Can Delete
# ============================================================================


@pytest.mark.asyncio
async def test_viewer_cannot_access_available_periods(
    async_client: AsyncClient,
    deletion_test_setup,
    viewer_user_setup,
):
    """Test that viewer role cannot access deletion endpoints (AC#1)."""
    location = deletion_test_setup["location"]
    viewer_token = viewer_user_setup["token"]

    response = await async_client.get(
        f"{settings.API_V1_STR}/data/locations/{location.id}/available-periods",
        headers={"Authorization": f"Bearer {viewer_token}"},
    )

    # Should return 403 Forbidden
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_viewer_cannot_preview_deletion(
    async_client: AsyncClient,
    deletion_test_setup,
    viewer_user_setup,
):
    """Test that viewer role cannot preview deletion (AC#1)."""
    location = deletion_test_setup["location"]
    viewer_token = viewer_user_setup["token"]

    response = await async_client.post(
        f"{settings.API_V1_STR}/data/locations/{location.id}/deletion-preview",
        json={"deletion_type": "month", "period": "2024-01"},
        headers={"Authorization": f"Bearer {viewer_token}"},
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_viewer_cannot_delete_transactions(
    async_client: AsyncClient,
    deletion_test_setup,
    viewer_user_setup,
):
    """Test that viewer role cannot delete transactions (AC#1)."""
    location = deletion_test_setup["location"]
    viewer_token = viewer_user_setup["token"]

    response = await async_client.delete(
        f"{settings.API_V1_STR}/data/locations/{location.id}/transactions",
        json={
            "deletion_type": "month",
            "period": "2024-01",
            "confirmation_text": "ELIMINAR",
        },
        headers={"Authorization": f"Bearer {viewer_token}"},
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_owner_can_access_endpoints(
    async_client: AsyncClient,
    deletion_test_setup,
):
    """Test that owner role can access all deletion endpoints (AC#1)."""
    location = deletion_test_setup["location"]
    token = deletion_test_setup["token"]

    # Test available periods
    response = await async_client.get(
        f"{settings.API_V1_STR}/data/locations/{location.id}/available-periods",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200


# ============================================================================
# AC#2: Available Periods Listing
# ============================================================================


@pytest.mark.asyncio
async def test_get_available_months(
    async_client: AsyncClient,
    deletion_test_setup,
):
    """Test listing available months with transaction data (AC#2)."""
    location = deletion_test_setup["location"]
    token = deletion_test_setup["token"]

    response = await async_client.get(
        f"{settings.API_V1_STR}/data/locations/{location.id}/available-periods",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    data = response.json()

    assert data["status"] == "success"
    assert "data" in data

    periods_data = data["data"]
    assert periods_data["location_id"] == location.id
    assert "months" in periods_data
    assert len(periods_data["months"]) >= 2  # January and February 2024

    # Verify month format
    months = {m["period"] for m in periods_data["months"]}
    assert "2024-01" in months
    assert "2024-02" in months


@pytest.mark.asyncio
async def test_get_available_days_for_month(
    async_client: AsyncClient,
    deletion_test_setup,
):
    """Test listing available days within a month (AC#2)."""
    location = deletion_test_setup["location"]
    token = deletion_test_setup["token"]

    response = await async_client.get(
        f"{settings.API_V1_STR}/data/locations/{location.id}/available-periods",
        params={"month": "2024-01"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    data = response.json()

    periods_data = data["data"]
    assert periods_data["selected_month"] == "2024-01"
    assert "days" in periods_data
    assert len(periods_data["days"]) > 0

    # Verify day format
    days = {d["period"] for d in periods_data["days"]}
    assert "2024-01-15" in days


@pytest.mark.asyncio
async def test_available_periods_spanish_labels(
    async_client: AsyncClient,
    deletion_test_setup,
):
    """Test that period labels are in Spanish (AC#2)."""
    location = deletion_test_setup["location"]
    token = deletion_test_setup["token"]

    response = await async_client.get(
        f"{settings.API_V1_STR}/data/locations/{location.id}/available-periods",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    data = response.json()

    # Check for Spanish month names
    months = data["data"]["months"]
    jan_month = next((m for m in months if m["period"] == "2024-01"), None)
    assert jan_month is not None
    assert "Enero" in jan_month["label"]


# ============================================================================
# AC#3: Deletion Preview with Impact Summary
# ============================================================================


@pytest.mark.asyncio
async def test_preview_month_deletion(
    async_client: AsyncClient,
    deletion_test_setup,
):
    """Test previewing deletion impact for a month (AC#3)."""
    location = deletion_test_setup["location"]
    token = deletion_test_setup["token"]

    response = await async_client.post(
        f"{settings.API_V1_STR}/data/locations/{location.id}/deletion-preview",
        json={"deletion_type": "month", "period": "2024-01"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    data = response.json()

    assert data["status"] == "success"
    preview = data["data"]

    assert preview["location_id"] == location.id
    assert preview["deletion_type"] == "month"
    assert preview["period"] == "2024-01"
    assert preview["transaction_count"] >= 10  # At least 10 January transactions
    assert preview["revenue_total"] > 0
    assert "warning_message" in preview
    assert "Enero" in preview["period_label"]  # Spanish month name


@pytest.mark.asyncio
async def test_preview_day_deletion(
    async_client: AsyncClient,
    deletion_test_setup,
):
    """Test previewing deletion impact for a specific day (AC#3)."""
    location = deletion_test_setup["location"]
    token = deletion_test_setup["token"]

    response = await async_client.post(
        f"{settings.API_V1_STR}/data/locations/{location.id}/deletion-preview",
        json={"deletion_type": "day", "period": "2024-01-15"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    data = response.json()

    preview = data["data"]
    assert preview["deletion_type"] == "day"
    assert preview["period"] == "2024-01-15"
    assert preview["transaction_count"] >= 3  # At least 3 transactions on Jan 15


@pytest.mark.asyncio
async def test_preview_invalid_period_format(
    async_client: AsyncClient,
    deletion_test_setup,
):
    """Test that invalid period format returns 400 (AC#3)."""
    location = deletion_test_setup["location"]
    token = deletion_test_setup["token"]

    # Invalid month format
    response = await async_client.post(
        f"{settings.API_V1_STR}/data/locations/{location.id}/deletion-preview",
        json={"deletion_type": "month", "period": "01-2024"},  # Wrong format
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 400
    assert "inválido" in response.json()["detail"].lower()


# ============================================================================
# AC#5: Two-Step Confirmation
# ============================================================================


@pytest.mark.asyncio
async def test_delete_requires_confirmation_text(
    async_client: AsyncClient,
    deletion_test_setup,
):
    """Test that deletion requires typing 'ELIMINAR' (AC#5)."""
    location = deletion_test_setup["location"]
    token = deletion_test_setup["token"]

    # Try with wrong confirmation text
    response = await async_client.delete(
        f"{settings.API_V1_STR}/data/locations/{location.id}/transactions",
        json={
            "deletion_type": "month",
            "period": "2024-02",  # Use February to not affect other tests
            "confirmation_text": "DELETE",  # Wrong text
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 400
    assert "ELIMINAR" in response.json()["detail"]


@pytest.mark.asyncio
async def test_delete_confirmation_case_insensitive(
    async_client: AsyncClient,
    async_db: AsyncSession,
    deletion_test_setup,
):
    """Test that 'eliminar' (lowercase) also works (AC#5)."""
    location = deletion_test_setup["location"]
    token = deletion_test_setup["token"]

    # Create some transactions to delete for this test
    test_date = datetime(2025, 3, 15, 10, 0, 0)
    for i in range(2):
        tx = Transaction(
            company_id=deletion_test_setup["company"].id,
            location_id=location.id,
            transaction_dt=test_date + timedelta(hours=i),
            transaction_id=f"TX-CASE-TEST-{i:03d}",
            product_id=f"PROD-CASE-{i:03d}",
            quantity=1.0,
            price_total=100.0,
        )
        async_db.add(tx)
    await async_db.commit()

    # Try with lowercase
    response = await async_client.delete(
        f"{settings.API_V1_STR}/data/locations/{location.id}/transactions",
        json={
            "deletion_type": "month",
            "period": "2025-03",
            "confirmation_text": "eliminar",  # Lowercase
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200


# ============================================================================
# AC#6: Actual Deletion Execution
# ============================================================================


@pytest.mark.asyncio
async def test_delete_transactions_by_month(
    async_client: AsyncClient,
    async_db: AsyncSession,
    deletion_test_setup,
):
    """Test successful deletion of transactions for a month (AC#6)."""
    location = deletion_test_setup["location"]
    company = deletion_test_setup["company"]
    token = deletion_test_setup["token"]

    # Create specific transactions for deletion test
    test_date = datetime(2025, 6, 15, 10, 0, 0)
    for i in range(5):
        tx = Transaction(
            company_id=company.id,
            location_id=location.id,
            transaction_dt=test_date + timedelta(hours=i),
            transaction_id=f"TX-DEL-TEST-{i:03d}",
            product_id=f"PROD-DEL-{i:03d}",
            quantity=1.0,
            price_total=1000.0,
        )
        async_db.add(tx)
    await async_db.commit()

    # Verify transactions exist
    count_query = text(
        """
        SELECT COUNT(*) FROM transaction
        WHERE location_id = :location_id
        AND transaction_dt >= '2025-06-01'
        AND transaction_dt < '2025-07-01'
    """
    )
    result = await async_db.execute(count_query, {"location_id": location.id})
    initial_count = result.scalar()
    assert initial_count == 5

    # Execute deletion
    response = await async_client.delete(
        f"{settings.API_V1_STR}/data/locations/{location.id}/transactions",
        json={
            "deletion_type": "month",
            "period": "2025-06",
            "confirmation_text": "ELIMINAR",
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    data = response.json()

    assert data["status"] == "success"
    result_data = data["data"]
    assert result_data["success"] is True
    assert result_data["rows_deleted"] == 5
    assert "audit_log_id" in result_data

    # Verify transactions were deleted
    result = await async_db.execute(count_query, {"location_id": location.id})
    final_count = result.scalar()
    assert final_count == 0


@pytest.mark.asyncio
async def test_delete_transactions_by_day(
    async_client: AsyncClient,
    async_db: AsyncSession,
    deletion_test_setup,
):
    """Test successful deletion of transactions for a specific day (AC#6)."""
    location = deletion_test_setup["location"]
    company = deletion_test_setup["company"]
    token = deletion_test_setup["token"]

    # Create transactions for a specific day
    test_date = datetime(2025, 7, 20, 10, 0, 0)
    for i in range(3):
        tx = Transaction(
            company_id=company.id,
            location_id=location.id,
            transaction_dt=test_date + timedelta(hours=i),
            transaction_id=f"TX-DAY-DEL-{i:03d}",
            product_id=f"PROD-DAY-DEL-{i:03d}",
            quantity=1.0,
            price_total=500.0,
        )
        async_db.add(tx)
    await async_db.commit()

    # Execute deletion
    response = await async_client.delete(
        f"{settings.API_V1_STR}/data/locations/{location.id}/transactions",
        json={
            "deletion_type": "day",
            "period": "2025-07-20",
            "confirmation_text": "ELIMINAR",
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    data = response.json()

    assert data["data"]["success"] is True
    assert data["data"]["rows_deleted"] == 3


@pytest.mark.asyncio
async def test_delete_no_transactions_returns_404(
    async_client: AsyncClient,
    deletion_test_setup,
):
    """Test that deleting non-existent period returns 404 (AC#6)."""
    location = deletion_test_setup["location"]
    token = deletion_test_setup["token"]

    response = await async_client.delete(
        f"{settings.API_V1_STR}/data/locations/{location.id}/transactions",
        json={
            "deletion_type": "month",
            "period": "1999-01",  # No transactions exist
            "confirmation_text": "ELIMINAR",
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 404
    assert "no hay transacciones" in response.json()["detail"].lower()


# ============================================================================
# AC#7: Audit Logging
# ============================================================================


@pytest.mark.asyncio
async def test_deletion_creates_audit_log(
    async_client: AsyncClient,
    async_db: AsyncSession,
    deletion_test_setup,
):
    """Test that deletion creates an audit log entry (AC#7)."""
    location = deletion_test_setup["location"]
    company = deletion_test_setup["company"]
    token = deletion_test_setup["token"]

    # Create transactions to delete
    test_date = datetime(2025, 8, 15, 10, 0, 0)
    for i in range(2):
        tx = Transaction(
            company_id=company.id,
            location_id=location.id,
            transaction_dt=test_date + timedelta(hours=i),
            transaction_id=f"TX-AUDIT-TEST-{i:03d}",
            product_id=f"PROD-AUDIT-{i:03d}",
            quantity=1.0,
            price_total=100.0,
        )
        async_db.add(tx)
    await async_db.commit()

    # Execute deletion
    response = await async_client.delete(
        f"{settings.API_V1_STR}/data/locations/{location.id}/transactions",
        json={
            "deletion_type": "month",
            "period": "2025-08",
            "confirmation_text": "ELIMINAR",
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    audit_log_id = response.json()["data"]["audit_log_id"]

    # Verify audit log was created
    result = await async_db.execute(select(AuditLog).where(AuditLog.id == audit_log_id))
    audit_log = result.scalar_one_or_none()

    assert audit_log is not None
    assert audit_log.action == AuditService.ACTION_DATA_DELETION
    assert audit_log.company_id == company.id
    assert audit_log.location_id == location.id
    assert audit_log.details["period"] == "2025-08"
    assert audit_log.details["deletion_type"] == "month"
    assert audit_log.details["rows_deleted"] == 2


@pytest.mark.asyncio
async def test_get_deletion_history(
    async_client: AsyncClient,
    async_db: AsyncSession,
    deletion_test_setup,
):
    """Test retrieving deletion history (AC#7)."""
    location = deletion_test_setup["location"]
    company = deletion_test_setup["company"]
    token = deletion_test_setup["token"]

    # Create a manual audit log entry
    audit_log = AuditLog(
        action=AuditService.ACTION_DATA_DELETION,
        user_id=deletion_test_setup["user"].id,
        company_id=company.id,
        location_id=location.id,
        details={
            "deletion_type": "month",
            "period": "2024-01",
            "rows_deleted": 50,
            "user_email": deletion_test_setup["email"],
            "location_name": location.name,
        },
    )
    async_db.add(audit_log)
    await async_db.commit()

    # Get deletion history
    response = await async_client.get(
        f"{settings.API_V1_STR}/data/locations/{location.id}/deletion-history",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    data = response.json()

    assert data["status"] == "success"
    history = data["data"]
    assert history["location_id"] == location.id
    assert len(history["entries"]) > 0

    # Verify entry format
    entry = history["entries"][0]
    assert "id" in entry
    assert "action" in entry
    assert "period" in entry
    assert "rows_deleted" in entry
    assert "created_at" in entry


# ============================================================================
# Edge Cases and Error Handling
# ============================================================================


@pytest.mark.asyncio
async def test_invalid_location_returns_404(
    async_client: AsyncClient,
    deletion_test_setup,
):
    """Test that invalid location ID returns 404."""
    token = deletion_test_setup["token"]

    response = await async_client.get(
        f"{settings.API_V1_STR}/data/locations/99999/available-periods",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_invalid_month_format_in_query_param(
    async_client: AsyncClient,
    deletion_test_setup,
):
    """Test that invalid month format in query param returns 400."""
    location = deletion_test_setup["location"]
    token = deletion_test_setup["token"]

    response = await async_client.get(
        f"{settings.API_V1_STR}/data/locations/{location.id}/available-periods",
        params={"month": "invalid-month"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 400


@pytest.mark.asyncio
async def test_delete_invalid_day_format(
    async_client: AsyncClient,
    deletion_test_setup,
):
    """Test deletion with invalid day format returns 400."""
    location = deletion_test_setup["location"]
    token = deletion_test_setup["token"]

    response = await async_client.delete(
        f"{settings.API_V1_STR}/data/locations/{location.id}/transactions",
        json={
            "deletion_type": "day",
            "period": "2024-01-32",  # Invalid day
            "confirmation_text": "ELIMINAR",
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 400


# ============================================================================
# AuditService Unit Tests
# ============================================================================


@pytest.mark.asyncio
async def test_audit_service_log_data_deletion(async_db: AsyncSession):
    """Test AuditService.log_data_deletion creates proper audit log."""
    # Create minimal setup
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.flush()

    company = Company(
        tenant_id=tenant.id,
        name="Audit Test Company",
        country="CL",
        identifier=f"77.{uuid.uuid4().hex[:3]}.{uuid.uuid4().hex[:3]}-K",
    )
    async_db.add(company)
    await async_db.flush()

    location = Location(
        company_id=company.id,
        name="Audit Test Location",
        is_primary=True,
    )
    async_db.add(location)
    await async_db.flush()

    # Create a real user for FK constraint
    from app.core.security import get_password_hash

    user = User(
        email=create_test_email("audit-unit-test"),
        hashed_password=get_password_hash("testpassword123"),
        tenant_id=tenant.id,
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
    )
    async_db.add(user)
    await async_db.flush()

    # Create audit log
    audit_log = await AuditService.log_data_deletion(
        session=async_db,
        user_id=user.id,
        company_id=company.id,
        location_id=location.id,
        deletion_type="month",
        period="2024-01",
        rows_deleted=100,
        user_email="test@example.com",
        location_name="Test Location",
    )

    await async_db.commit()

    # Verify
    assert audit_log.id is not None
    assert audit_log.action == "data_deletion"
    assert audit_log.user_id == user.id
    assert audit_log.company_id == company.id
    assert audit_log.location_id == location.id
    assert audit_log.details["deletion_type"] == "month"
    assert audit_log.details["period"] == "2024-01"
    assert audit_log.details["rows_deleted"] == 100
    assert audit_log.details["user_email"] == "test@example.com"


@pytest.mark.asyncio
async def test_audit_service_get_deletion_history(async_db: AsyncSession):
    """Test AuditService.get_deletion_history retrieves logs correctly."""
    # Create setup
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.flush()

    company = Company(
        tenant_id=tenant.id,
        name="History Test Company",
        country="CL",
        identifier=f"88.{uuid.uuid4().hex[:3]}.{uuid.uuid4().hex[:3]}-K",
    )
    async_db.add(company)
    await async_db.flush()

    location = Location(
        company_id=company.id,
        name="History Test Location",
        is_primary=True,
    )
    async_db.add(location)
    await async_db.flush()

    # Create a real user for FK constraint
    from app.core.security import get_password_hash

    user = User(
        email=create_test_email("history-unit-test"),
        hashed_password=get_password_hash("testpassword123"),
        tenant_id=tenant.id,
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
    )
    async_db.add(user)
    await async_db.flush()

    # Create multiple audit logs
    for i in range(3):
        await AuditService.log_data_deletion(
            session=async_db,
            user_id=user.id,
            company_id=company.id,
            location_id=location.id,
            deletion_type="month",
            period=f"2024-{i+1:02d}",
            rows_deleted=10 * (i + 1),
        )

    await async_db.commit()

    # Get history
    history = await AuditService.get_deletion_history(
        session=async_db,
        company_id=company.id,
        location_id=location.id,
        limit=10,
    )

    assert len(history) == 3
    # Should be ordered by created_at DESC
    assert history[0].details["period"] == "2024-03"


# ============================================================================
# Aggregation Cascade Tests - Story 4.5-6 Integration
# ============================================================================


def test_delete_transactions_triggers_aggregation_code():
    """
    Test that delete_transactions endpoint code calls trigger_aggregation.

    Story 4.5-6: Aggregation must be recalculated after data deletion
    to maintain dashboard data integrity.
    """
    import inspect

    from app.api.routes import data_deletion
    from app.api.routes.data_deletion import delete_transactions

    # Test 1: Verify trigger_aggregation is properly imported
    assert hasattr(
        data_deletion, "trigger_aggregation"
    ), "data_deletion module should import trigger_aggregation"

    # Test 2: Verify it's called in delete_transactions function
    source = inspect.getsource(delete_transactions)

    # Verify trigger_aggregation is called after deletion
    assert (
        "trigger_aggregation" in source
    ), "delete_transactions should call trigger_aggregation after deletion"
    assert (
        "company_id=company.id" in source
    ), "trigger_aggregation should receive company_id"
    assert (
        "location_id=location_id" in source
    ), "trigger_aggregation should receive location_id"
