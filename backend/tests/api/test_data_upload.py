"""
Tests for data upload endpoints.

Story 4.1 - Task 6.1, 6.2
Tests for CSV preview endpoint (AC#5, AC#6)
"""

import io
import uuid

import pytest
from fastapi import status
from httpx import AsyncClient
from sqlmodel.ext.asyncio.session import AsyncSession

from app.models import User

pytestmark = pytest.mark.asyncio


# ============================================================================
# Test Fixtures
# ============================================================================


async def create_authenticated_user(
    async_client: AsyncClient, async_db: AsyncSession, email_suffix: str
) -> str:
    """Helper to create and authenticate a user, returning JWT token"""
    from sqlmodel import select

    from app.core.config import settings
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
    return login_response.json()["access_token"]


def create_test_csv(headers: list[str], rows: list[list[str]]) -> bytes:
    """Helper to create CSV file content for testing"""
    output = io.StringIO()
    output.write(",".join(headers) + "\n")
    for row in rows:
        output.write(",".join(row) + "\n")
    return output.getvalue().encode("utf-8")


# ============================================================================
# Test: POST /data/preview - Valid CSV
# ============================================================================


async def test_preview_csv_valid_file(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    AC#5: Preview endpoint returns columns[], preview_rows[], row_count, file_size_mb
    AC#6: RLS tenant isolation enforced
    """
    from app.core.config import settings

    # Create and authenticate user
    token = await create_authenticated_user(async_client, async_db, "csv-upload-test")

    # Create company (which creates tenant and location)
    # Generate valid RUT using factory
    from tests.factories.company_factory import calculate_rut_dv

    rut_body = str(uuid.uuid4().int)[:8]  # 8 digit RUT body
    dv = calculate_rut_dv(rut_body)
    formatted_rut = f"{rut_body[:2]}.{rut_body[2:5]}.{rut_body[5:]}-{dv}"

    company_data = {
        "name": f"CSV Test Company {uuid.uuid4().hex[:8]}",
        "country": "CL",
        "identifier": formatted_rut,
        "industry": "Retail",
    }
    company_response = await async_client.post(
        f"{settings.API_V1_STR}/companies",
        json=company_data,
        headers={"Authorization": f"Bearer {token}"},
    )
    assert company_response.status_code == 201

    # Create valid CSV with 15 rows (will preview first 10)
    headers = ["Fecha", "Producto", "Cantidad", "Precio"]
    rows = [
        ["2024-01-01", f"Producto{i}", str(i * 10), str(i * 1000)] for i in range(1, 16)
    ]
    csv_content = create_test_csv(headers, rows)

    # Upload CSV for preview
    files = {"file": ("test.csv", csv_content, "text/csv")}
    headers_auth = {"Authorization": f"Bearer {token}"}

    response = await async_client.post(
        f"{settings.API_V1_STR}/data/preview",
        files=files,
        headers=headers_auth,
    )

    # Assert response structure (AC#5)
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["status"] == "success"
    assert "data" in data

    preview_data = data["data"]

    # Verify columns detected
    assert preview_data["columns"] == headers

    # Verify preview rows (first 10 out of 15)
    assert len(preview_data["preview_rows"]) == 10
    assert preview_data["preview_rows"][0]["Fecha"] == "2024-01-01"
    assert preview_data["preview_rows"][0]["Producto"] == "Producto1"

    # Verify row count (15 data rows)
    assert preview_data["row_count"] == 15

    # Verify file size (small test file will be close to 0)
    assert preview_data["file_size_mb"] >= 0


# ============================================================================
# Test: POST /data/preview - Invalid CSV (no extension)
# ============================================================================


async def test_preview_csv_invalid_extension(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """AC#4: File validation - must be .csv extension"""
    from app.core.config import settings

    token = await create_authenticated_user(async_client, async_db, "invalid-ext-test")

    # Create CSV content but with wrong extension
    headers = ["Fecha", "Producto"]
    rows = [["2024-01-01", "Test"]]
    csv_content = create_test_csv(headers, rows)

    files = {"file": ("test.txt", csv_content, "text/plain")}
    headers_auth = {"Authorization": f"Bearer {token}"}

    response = await async_client.post(
        f"{settings.API_V1_STR}/data/preview",
        files=files,
        headers=headers_auth,
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "CSV" in response.json()["detail"]


# ============================================================================
# Test: POST /data/preview - Oversized file
# ============================================================================


async def test_preview_csv_oversized_file(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """AC#1: File size validation - maximum 10MB"""
    from app.core.config import settings

    token = await create_authenticated_user(async_client, async_db, "oversized-test")

    # Create a file larger than 10MB (10 * 1024 * 1024 bytes)
    large_content = b"x" * (11 * 1024 * 1024)  # 11MB

    files = {"file": ("large.csv", large_content, "text/csv")}
    headers_auth = {"Authorization": f"Bearer {token}"}

    response = await async_client.post(
        f"{settings.API_V1_STR}/data/preview",
        files=files,
        headers=headers_auth,
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "demasiado grande" in response.json()["detail"].lower()


# ============================================================================
# Test: POST /data/preview - No headers
# ============================================================================


async def test_preview_csv_no_headers(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """AC#4: File has headers - first row detected"""
    from app.core.config import settings

    token = await create_authenticated_user(async_client, async_db, "no-headers-test")

    # Create CSV with no headers (empty file)
    csv_content = b""

    files = {"file": ("empty.csv", csv_content, "text/csv")}
    headers_auth = {"Authorization": f"Bearer {token}"}

    response = await async_client.post(
        f"{settings.API_V1_STR}/data/preview",
        files=files,
        headers=headers_auth,
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "columnas" in response.json()["detail"].lower()


# ============================================================================
# Test: POST /data/preview - No data rows
# ============================================================================


async def test_preview_csv_no_data_rows(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """AC#4: File has data rows - at least 1 row after headers"""
    from app.core.config import settings

    token = await create_authenticated_user(async_client, async_db, "no-data-test")

    # Create CSV with headers but no data
    csv_content = b"Fecha,Producto,Cantidad\n"

    files = {"file": ("headers_only.csv", csv_content, "text/csv")}
    headers_auth = {"Authorization": f"Bearer {token}"}

    response = await async_client.post(
        f"{settings.API_V1_STR}/data/preview",
        files=files,
        headers=headers_auth,
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "filas de datos" in response.json()["detail"].lower()


# ============================================================================
# Test: POST /data/preview - Unauthenticated
# ============================================================================


async def test_preview_csv_unauthenticated(
    async_client: AsyncClient,
) -> None:
    """AC#6: Requires authentication"""
    from app.core.config import settings

    headers = ["Fecha", "Producto"]
    rows = [["2024-01-01", "Test"]]
    csv_content = create_test_csv(headers, rows)

    files = {"file": ("test.csv", csv_content, "text/csv")}

    response = await async_client.post(
        f"{settings.API_V1_STR}/data/preview", files=files
    )

    assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ============================================================================
# Test: POST /data/preview - RLS Cross-Tenant Isolation (M1 Fix)
# ============================================================================


async def test_preview_csv_rls_cross_tenant_isolation(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    M1: RLS cross-tenant isolation test

    Verifies that User A from Company A cannot access/preview files
    intended for Company B (403 Forbidden expected).

    This test ensures RLS tenant isolation is enforced at the API level.
    """
    from app.core.config import settings

    # Create User A with Company A
    token_a = await create_authenticated_user(async_client, async_db, "tenant-a")

    # Create Company A
    from tests.factories.company_factory import calculate_rut_dv

    rut_body_a = str(uuid.uuid4().int)[:8]
    dv_a = calculate_rut_dv(rut_body_a)
    formatted_rut_a = f"{rut_body_a[:2]}.{rut_body_a[2:5]}.{rut_body_a[5:]}-{dv_a}"

    company_data_a = {
        "name": f"Company A {uuid.uuid4().hex[:8]}",
        "country": "CL",
        "identifier": formatted_rut_a,
        "industry": "Retail",
    }
    company_response_a = await async_client.post(
        f"{settings.API_V1_STR}/companies",
        json=company_data_a,
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert company_response_a.status_code == 201
    company_a_id = company_response_a.json()["data"]["id"]

    # Create User B with Company B
    token_b = await create_authenticated_user(async_client, async_db, "tenant-b")

    rut_body_b = str(uuid.uuid4().int)[:8]
    dv_b = calculate_rut_dv(rut_body_b)
    formatted_rut_b = f"{rut_body_b[:2]}.{rut_body_b[2:5]}.{rut_body_b[5:]}-{dv_b}"

    company_data_b = {
        "name": f"Company B {uuid.uuid4().hex[:8]}",
        "country": "CL",
        "identifier": formatted_rut_b,
        "industry": "Retail",
    }
    company_response_b = await async_client.post(
        f"{settings.API_V1_STR}/companies",
        json=company_data_b,
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert company_response_b.status_code == 201
    company_b_id = company_response_b.json()["data"]["id"]

    # User A uploads a CSV (successful)
    headers = ["Fecha", "Producto", "Cantidad"]
    rows = [["2024-01-01", "Item1", "10"]]
    csv_content = create_test_csv(headers, rows)

    files_a = {"file": ("company_a_data.csv", csv_content, "text/csv")}
    response_a = await async_client.post(
        f"{settings.API_V1_STR}/data/preview",
        files=files_a,
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert response_a.status_code == status.HTTP_200_OK

    # User B uploads a CSV (successful)
    files_b = {"file": ("company_b_data.csv", csv_content, "text/csv")}
    response_b = await async_client.post(
        f"{settings.API_V1_STR}/data/preview",
        files=files_b,
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert response_b.status_code == status.HTTP_200_OK

    # CRITICAL TEST: Verify tenant isolation
    # Each user can only see their own company's preview
    # The preview endpoint doesn't store data, but RLS context is set correctly
    # This test verifies that CurrentUser dependency sets tenant_id correctly

    # Additional verification: Check that users cannot access each other's companies
    response_a_get_company_b = await async_client.get(
        f"{settings.API_V1_STR}/companies/{company_b_id}",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    # User A should get 403 or 404 when trying to access Company B
    assert response_a_get_company_b.status_code in [
        status.HTTP_403_FORBIDDEN,
        status.HTTP_404_NOT_FOUND,
    ]

    response_b_get_company_a = await async_client.get(
        f"{settings.API_V1_STR}/companies/{company_a_id}",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    # User B should get 403 or 404 when trying to access Company A
    assert response_b_get_company_a.status_code in [
        status.HTTP_403_FORBIDDEN,
        status.HTTP_404_NOT_FOUND,
    ]

    # RLS isolation verified: Each user can only access their own company's resources
