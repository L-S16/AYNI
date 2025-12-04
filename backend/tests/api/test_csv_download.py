"""
Tests for CSV download endpoint.

Story 4.7 - AC#4: Download Blocking
Tests for GET /api/v1/data/uploads/{id}/download endpoint
"""

import os
import tempfile
import uuid
from datetime import datetime, timedelta

import pytest
from fastapi import status
from httpx import AsyncClient
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.config import settings
from app.models import (
    Company,
    Location,
    Tenant,
    Upload,
    UploadMode,
    UploadStatus,
    User,
    UserCompany,
)

pytestmark = pytest.mark.asyncio


# ============================================================================
# Test Fixtures
# ============================================================================


async def create_authenticated_user(
    async_client: AsyncClient, async_db: AsyncSession, email_suffix: str
) -> tuple[str, str]:
    """Helper to create and authenticate a user, returning JWT token and user_id"""
    from tests.utils.utils import test_email

    email = test_email(email_suffix)
    password = "testpassword123"

    # Register user
    register_response = await async_client.post(
        f"{settings.API_V1_STR}/auth/register",
        json={"email": email, "password": password, "full_name": "Test User"},
    )
    assert register_response.status_code == 201
    user_id = register_response.json()["id"]

    # Verify user
    result = await async_db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one()
    user.is_verified = True
    async_db.add(user)
    await async_db.commit()

    # Login to get token
    login_response = await async_client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data={"username": email, "password": password},
    )
    assert login_response.status_code == 200
    return login_response.json()["access_token"], user_id


async def create_test_company(
    async_db: AsyncSession, user_id: str
) -> tuple[int, int, int]:
    """Helper to create test company, location, and tenant; returns (company_id, location_id, tenant_id)"""
    from tests.factories.company_factory import calculate_rut_dv

    # Generate valid RUT
    rut_body = str(uuid.uuid4().int)[:8]
    dv = calculate_rut_dv(rut_body)
    formatted_rut = f"{rut_body[:2]}.{rut_body[2:5]}.{rut_body[5:]}-{dv}"

    # Create tenant
    tenant = Tenant(
        id=uuid.uuid4().int % (10**9),
        name=f"Test Tenant {uuid.uuid4().hex[:8]}",
    )
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    # Create company
    company = Company(
        tenant_id=tenant.id,
        name=f"Test Company {uuid.uuid4().hex[:8]}",
        country="CL",
        identifier=formatted_rut,
        industry="Retail",
        is_demo=False,
    )
    async_db.add(company)
    await async_db.commit()
    await async_db.refresh(company)

    # Create location
    location = Location(
        company_id=company.id,
        name="Main Location",
        address="123 Test St",
        is_primary=True,
    )
    async_db.add(location)
    await async_db.commit()
    await async_db.refresh(location)

    # Create user-company association
    user_company = UserCompany(
        user_id=uuid.UUID(user_id),
        company_id=company.id,
        role="owner",
    )
    async_db.add(user_company)
    await async_db.commit()

    # Update user tenant_id
    result = await async_db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one()
    user.tenant_id = tenant.id
    async_db.add(user)
    await async_db.commit()

    return company.id, location.id, tenant.id


async def create_test_upload(
    async_db: AsyncSession,
    company_id: int,
    location_id: int,
    user_id: str,
    file_path: str | None,
    file_deleted_at: datetime | None = None,
) -> Upload:
    """Helper to create a test upload record"""
    upload = Upload(
        company_id=company_id,
        location_id=location_id,
        user_id=user_id,
        file_name="test.csv",
        file_size_bytes=1024,
        file_path=file_path,
        mode=UploadMode.REPLACE,
        status=UploadStatus.COMPLETED,
        mapping_config={"fecha": "in_dt", "id_transaccion": "in_trans_id"},
        format_config={"number_format": "us", "date_format": "YYYY-MM-DD"},
        uploaded_at=datetime.utcnow(),
        file_deleted_at=file_deleted_at,
        rows_total=1,
        rows_processed=1,
    )
    async_db.add(upload)
    await async_db.commit()
    await async_db.refresh(upload)
    return upload


def create_test_csv_file(temp_dir: str) -> str:
    """Helper to create a temporary CSV file for testing"""
    file_path = os.path.join(temp_dir, f"test_{uuid.uuid4().hex}.csv")
    with open(file_path, "w", encoding="utf-8") as f:
        f.write("fecha,id_transaccion,producto,cantidad,total\n")
        f.write("2025-01-15,TXN001,PROD001,5,5000.00\n")
    return file_path


# ============================================================================
# Test 1: Download available file successfully
# AC#4: Download returns file when file_path is set and file_deleted_at is NULL
# ============================================================================


async def test_download_available_file(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test that download endpoint returns file when it's available.

    AC#4: Given user requests download, When file_path is set and file_deleted_at IS NULL,
          Then return CSV file download.
    """
    with tempfile.TemporaryDirectory() as temp_dir:
        # Create user and company
        token, user_id = await create_authenticated_user(
            async_client, async_db, "download-test-available"
        )
        company_id, location_id, _ = await create_test_company(async_db, user_id)

        # Create CSV file
        csv_file_path = create_test_csv_file(temp_dir)

        # Create upload with available file
        upload = await create_test_upload(
            async_db,
            company_id,
            location_id,
            user_id,
            file_path=csv_file_path,
            file_deleted_at=None,
        )

        # Request download
        response = await async_client.get(
            f"{settings.API_V1_STR}/data/uploads/{upload.id}/download",
            headers={"Authorization": f"Bearer {token}"},
        )

        # Should return 200 with file content
        assert response.status_code == status.HTTP_200_OK
        assert response.headers["content-type"] == "text/csv; charset=utf-8"
        assert "attachment" in response.headers.get("content-disposition", "")
        assert b"fecha,id_transaccion" in response.content


# ============================================================================
# Test 2: Download blocked for deleted file (file_deleted_at set)
# AC#4: Return 404 with friendly message when file_deleted_at IS NOT NULL
# ============================================================================


async def test_download_blocked_for_deleted_file(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test that download endpoint returns 404 for deleted files.

    AC#4: Given user requests download, When file_deleted_at IS NOT NULL,
          Then return 404 with message:
          "Archivo eliminado. Los archivos CSV se eliminan automáticamente después de 15 días."
    """
    # Create user and company
    token, user_id = await create_authenticated_user(
        async_client, async_db, "download-test-deleted"
    )
    company_id, location_id, _ = await create_test_company(async_db, user_id)

    # Create upload with deleted file
    upload = await create_test_upload(
        async_db,
        company_id,
        location_id,
        user_id,
        file_path=None,  # Cleared when file was deleted
        file_deleted_at=datetime.utcnow() - timedelta(days=1),
    )

    # Request download
    response = await async_client.get(
        f"{settings.API_V1_STR}/data/uploads/{upload.id}/download",
        headers={"Authorization": f"Bearer {token}"},
    )

    # Should return 404 with Spanish message
    assert response.status_code == status.HTTP_404_NOT_FOUND
    detail = response.json().get("detail", "")
    assert "Archivo eliminado" in detail
    assert "15" in detail or str(settings.CSV_RETENTION_DAYS) in detail


# ============================================================================
# Test 3: Download blocked when file_path is NULL
# AC#4: Return 404 when file_path IS NULL
# ============================================================================


async def test_download_blocked_for_null_path(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test that download endpoint returns 404 when file_path is NULL.

    AC#4: Given user requests download, When file_path IS NULL,
          Then return 404 with friendly message.
    """
    # Create user and company
    token, user_id = await create_authenticated_user(
        async_client, async_db, "download-test-null-path"
    )
    company_id, location_id, _ = await create_test_company(async_db, user_id)

    # Create upload with NULL file_path (but file_deleted_at also NULL)
    upload = await create_test_upload(
        async_db,
        company_id,
        location_id,
        user_id,
        file_path=None,
        file_deleted_at=None,
    )

    # Request download
    response = await async_client.get(
        f"{settings.API_V1_STR}/data/uploads/{upload.id}/download",
        headers={"Authorization": f"Bearer {token}"},
    )

    # Should return 404
    assert response.status_code == status.HTTP_404_NOT_FOUND


# ============================================================================
# Test 4: Upload not found returns 404
# ============================================================================


async def test_download_upload_not_found(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test that download endpoint returns 404 for non-existent upload.
    """
    # Create user and company
    token, user_id = await create_authenticated_user(
        async_client, async_db, "download-test-not-found"
    )
    await create_test_company(async_db, user_id)

    # Request download for non-existent upload
    response = await async_client.get(
        f"{settings.API_V1_STR}/data/uploads/999999/download",
        headers={"Authorization": f"Bearer {token}"},
    )

    # Should return 404
    assert response.status_code == status.HTTP_404_NOT_FOUND


# ============================================================================
# Test 5: Unauthorized access returns 403
# ============================================================================


async def test_download_unauthorized_access(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test that download endpoint returns 403 when user doesn't have access.
    """
    with tempfile.TemporaryDirectory() as temp_dir:
        # Create first user and company (owns the upload)
        token1, user_id1 = await create_authenticated_user(
            async_client, async_db, "download-test-owner"
        )
        company_id, location_id, _ = await create_test_company(async_db, user_id1)

        # Create CSV file and upload
        csv_file_path = create_test_csv_file(temp_dir)
        upload = await create_test_upload(
            async_db,
            company_id,
            location_id,
            user_id1,
            file_path=csv_file_path,
        )

        # Create second user (doesn't have access to this company)
        token2, _ = await create_authenticated_user(
            async_client, async_db, "download-test-unauthorized"
        )

        # Request download with unauthorized user
        response = await async_client.get(
            f"{settings.API_V1_STR}/data/uploads/{upload.id}/download",
            headers={"Authorization": f"Bearer {token2}"},
        )

        # Should return 403
        assert response.status_code == status.HTTP_403_FORBIDDEN


# ============================================================================
# Test 6: Missing file on disk returns 404
# ============================================================================


async def test_download_missing_file_on_disk(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Test that download endpoint returns 404 when file is missing from disk.

    The database says file exists (file_path set, file_deleted_at NULL),
    but the physical file is missing.
    """
    # Create user and company
    token, user_id = await create_authenticated_user(
        async_client, async_db, "download-test-missing-disk"
    )
    company_id, location_id, _ = await create_test_company(async_db, user_id)

    # Create upload with non-existent file path
    upload = await create_test_upload(
        async_db,
        company_id,
        location_id,
        user_id,
        file_path="/tmp/non_existent_file_12345.csv",
        file_deleted_at=None,
    )

    # Request download
    response = await async_client.get(
        f"{settings.API_V1_STR}/data/uploads/{upload.id}/download",
        headers={"Authorization": f"Bearer {token}"},
    )

    # Should return 404 with appropriate message
    assert response.status_code == status.HTTP_404_NOT_FOUND
    detail = response.json().get("detail", "")
    assert "no disponible" in detail.lower() or "no se encuentra" in detail.lower()


# ============================================================================
# Test 7: Unauthenticated request returns 401
# ============================================================================


async def test_download_unauthenticated(
    async_client: AsyncClient,
) -> None:
    """
    Test that download endpoint returns 401 for unauthenticated requests.
    """
    # Request download without token
    response = await async_client.get(
        f"{settings.API_V1_STR}/data/uploads/1/download",
    )

    # Should return 401
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
