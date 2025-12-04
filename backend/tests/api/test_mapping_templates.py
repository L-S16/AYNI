"""
Tests for mapping templates CRUD endpoints.

Story 4.9 - Saved Mapping Templates
Tests for Create, Read, Update, Delete operations on mapping templates.
"""

import uuid

import pytest
from fastapi import status
from httpx import AsyncClient
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.config import settings
from app.models import User

pytestmark = pytest.mark.asyncio


# ============================================================================
# Test Fixtures and Helpers
# ============================================================================


async def create_authenticated_user_with_company(
    async_client: AsyncClient, async_db: AsyncSession, email_suffix: str
) -> tuple[str, int, int]:
    """
    Helper to create and authenticate a user with a company.

    Returns:
        Tuple of (jwt_token, company_id, location_id)
    """
    from sqlmodel import select

    from tests.factories.company_factory import calculate_rut_dv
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
    token = login_response.json()["access_token"]

    # Create company
    rut_body = str(uuid.uuid4().int)[:8]
    dv = calculate_rut_dv(rut_body)
    formatted_rut = f"{rut_body[:2]}.{rut_body[2:5]}.{rut_body[5:]}-{dv}"

    company_data = {
        "name": f"Template Test Company {uuid.uuid4().hex[:8]}",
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
    company_id = company_response.json()["data"]["id"]

    # Get location (auto-created with company)
    locations_response = await async_client.get(
        f"{settings.API_V1_STR}/companies/{company_id}/locations",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert locations_response.status_code == 200
    location_id = locations_response.json()["data"][0]["id"]

    return token, company_id, location_id


# ============================================================================
# Test: POST /data/mapping-templates - Create template
# ============================================================================


async def test_create_mapping_template(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    AC#1: User can save column mapping as template with custom name
    AC#3: Template stores mapping_config and format_config
    """
    token, company_id, location_id = await create_authenticated_user_with_company(
        async_client, async_db, "template-create-test"
    )

    template_data = {
        "name": "Defontana Export Template",
        "mapping_config": {
            "fecha": "in_dt",
            "producto": "in_product_id",
            "cantidad": "in_quantity",
            "total": "in_price_total",
            "boleta": "in_trans_id",
        },
        "format_config": {
            "number_format": "chilean",
            "date_format": "DD/MM/YYYY",
        },
        "detected_pos_system": "defontana",
        "location_id": location_id,
        "is_default": False,
    }

    response = await async_client.post(
        f"{settings.API_V1_STR}/data/mapping-templates",
        json=template_data,
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["status"] == "success"
    assert data["data"]["name"] == "Defontana Export Template"
    assert data["data"]["mapping_config"]["fecha"] == "in_dt"
    assert data["data"]["format_config"]["number_format"] == "chilean"
    assert data["data"]["detected_pos_system"] == "defontana"
    assert data["data"]["is_default"] is False


async def test_create_mapping_template_duplicate_name_fails(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    AC#1: Template names must be unique within company
    """
    token, company_id, location_id = await create_authenticated_user_with_company(
        async_client, async_db, "template-dup-test"
    )

    template_data = {
        "name": "Duplicate Template Name",
        "mapping_config": {"fecha": "in_dt"},
        "format_config": {"number_format": "chilean", "date_format": "DD/MM/YYYY"},
    }

    # Create first template
    response1 = await async_client.post(
        f"{settings.API_V1_STR}/data/mapping-templates",
        json=template_data,
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response1.status_code == status.HTTP_201_CREATED

    # Try to create second template with same name
    response2 = await async_client.post(
        f"{settings.API_V1_STR}/data/mapping-templates",
        json=template_data,
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response2.status_code == status.HTTP_400_BAD_REQUEST
    assert "Ya existe" in response2.json()["detail"]


async def test_create_template_as_default_clears_existing_default(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    AC#2: Setting is_default=True on new template clears previous default
    """
    token, company_id, location_id = await create_authenticated_user_with_company(
        async_client, async_db, "template-default-test"
    )

    base_config = {
        "mapping_config": {"fecha": "in_dt"},
        "format_config": {"number_format": "chilean", "date_format": "DD/MM/YYYY"},
        "location_id": location_id,
    }

    # Create first template as default
    response1 = await async_client.post(
        f"{settings.API_V1_STR}/data/mapping-templates",
        json={**base_config, "name": "First Default", "is_default": True},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response1.status_code == status.HTTP_201_CREATED
    first_id = response1.json()["data"]["id"]

    # Create second template as default (should clear first)
    response2 = await async_client.post(
        f"{settings.API_V1_STR}/data/mapping-templates",
        json={**base_config, "name": "Second Default", "is_default": True},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response2.status_code == status.HTTP_201_CREATED
    second_id = response2.json()["data"]["id"]

    # Verify first template is no longer default
    get_response = await async_client.get(
        f"{settings.API_V1_STR}/data/mapping-templates/{first_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert get_response.status_code == status.HTTP_200_OK
    assert get_response.json()["data"]["is_default"] is False


# ============================================================================
# Test: GET /data/mapping-templates - List templates
# ============================================================================


async def test_list_mapping_templates(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    AC#4: User can list saved templates for their company
    """
    token, company_id, location_id = await create_authenticated_user_with_company(
        async_client, async_db, "template-list-test"
    )

    # Create multiple templates
    for i in range(3):
        template_data = {
            "name": f"List Template {i}",
            "mapping_config": {"fecha": "in_dt"},
            "format_config": {"number_format": "chilean", "date_format": "DD/MM/YYYY"},
        }
        response = await async_client.post(
            f"{settings.API_V1_STR}/data/mapping-templates",
            json=template_data,
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == status.HTTP_201_CREATED

    # List templates
    response = await async_client.get(
        f"{settings.API_V1_STR}/data/mapping-templates",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["status"] == "success"
    assert len(data["data"]) >= 3


async def test_list_templates_with_location_filter(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    AC#4: Filter templates by location_id returns location-specific + global templates
    """
    token, company_id, location_id = await create_authenticated_user_with_company(
        async_client, async_db, "template-filter-test"
    )

    # Create location-specific template
    template_data = {
        "name": "Location Specific Template",
        "mapping_config": {"fecha": "in_dt"},
        "format_config": {"number_format": "chilean", "date_format": "DD/MM/YYYY"},
        "location_id": location_id,
    }
    response = await async_client.post(
        f"{settings.API_V1_STR}/data/mapping-templates",
        json=template_data,
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == status.HTTP_201_CREATED

    # Create company-wide template (no location_id)
    global_template = {
        "name": "Company Wide Template",
        "mapping_config": {"fecha": "in_dt"},
        "format_config": {"number_format": "us", "date_format": "MM/DD/YYYY"},
    }
    response = await async_client.post(
        f"{settings.API_V1_STR}/data/mapping-templates",
        json=global_template,
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == status.HTTP_201_CREATED

    # List with location filter - should get both location-specific AND global
    response = await async_client.get(
        f"{settings.API_V1_STR}/data/mapping-templates",
        params={"location_id": location_id},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    names = [t["name"] for t in data["data"]]
    assert "Location Specific Template" in names
    assert "Company Wide Template" in names


# ============================================================================
# Test: GET /data/mapping-templates/{template_id} - Get single template
# ============================================================================


async def test_get_mapping_template_by_id(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    AC#4: User can retrieve a specific template by ID
    """
    token, company_id, location_id = await create_authenticated_user_with_company(
        async_client, async_db, "template-get-test"
    )

    # Create template
    template_data = {
        "name": "Get By ID Template",
        "mapping_config": {"fecha": "in_dt", "cantidad": "in_quantity"},
        "format_config": {"number_format": "chilean", "date_format": "DD/MM/YYYY"},
        "detected_pos_system": "nubox",
    }
    create_response = await async_client.post(
        f"{settings.API_V1_STR}/data/mapping-templates",
        json=template_data,
        headers={"Authorization": f"Bearer {token}"},
    )
    template_id = create_response.json()["data"]["id"]

    # Get template by ID
    response = await async_client.get(
        f"{settings.API_V1_STR}/data/mapping-templates/{template_id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["status"] == "success"
    assert data["data"]["id"] == template_id
    assert data["data"]["name"] == "Get By ID Template"
    assert data["data"]["detected_pos_system"] == "nubox"


async def test_get_nonexistent_template_returns_404(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Trying to get a non-existent template returns 404
    """
    token, company_id, location_id = await create_authenticated_user_with_company(
        async_client, async_db, "template-404-test"
    )

    response = await async_client.get(
        f"{settings.API_V1_STR}/data/mapping-templates/999999",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert "no encontrada" in response.json()["detail"].lower()


# ============================================================================
# Test: PUT /data/mapping-templates/{template_id} - Update template
# ============================================================================


async def test_update_mapping_template(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    AC#5: User can edit template name and mappings
    """
    token, company_id, location_id = await create_authenticated_user_with_company(
        async_client, async_db, "template-update-test"
    )

    # Create template
    template_data = {
        "name": "Original Name",
        "mapping_config": {"fecha": "in_dt"},
        "format_config": {"number_format": "chilean", "date_format": "DD/MM/YYYY"},
    }
    create_response = await async_client.post(
        f"{settings.API_V1_STR}/data/mapping-templates",
        json=template_data,
        headers={"Authorization": f"Bearer {token}"},
    )
    template_id = create_response.json()["data"]["id"]

    # Update template
    update_data = {
        "name": "Updated Name",
        "mapping_config": {
            "fecha": "in_dt",
            "cantidad": "in_quantity",
            "precio": "in_price_total",
        },
    }
    response = await async_client.put(
        f"{settings.API_V1_STR}/data/mapping-templates/{template_id}",
        json=update_data,
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["data"]["name"] == "Updated Name"
    assert len(data["data"]["mapping_config"]) == 3


async def test_update_template_set_as_default(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    AC#5: Setting is_default=True during update clears other defaults
    """
    token, company_id, location_id = await create_authenticated_user_with_company(
        async_client, async_db, "template-setdefault-test"
    )

    base_config = {
        "mapping_config": {"fecha": "in_dt"},
        "format_config": {"number_format": "chilean", "date_format": "DD/MM/YYYY"},
        "location_id": location_id,
    }

    # Create first template as default
    response1 = await async_client.post(
        f"{settings.API_V1_STR}/data/mapping-templates",
        json={**base_config, "name": "First Template", "is_default": True},
        headers={"Authorization": f"Bearer {token}"},
    )
    first_id = response1.json()["data"]["id"]

    # Create second template (not default)
    response2 = await async_client.post(
        f"{settings.API_V1_STR}/data/mapping-templates",
        json={**base_config, "name": "Second Template", "is_default": False},
        headers={"Authorization": f"Bearer {token}"},
    )
    second_id = response2.json()["data"]["id"]

    # Update second template to be default
    update_response = await async_client.put(
        f"{settings.API_V1_STR}/data/mapping-templates/{second_id}",
        json={"is_default": True},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert update_response.status_code == status.HTTP_200_OK
    assert update_response.json()["data"]["is_default"] is True

    # Verify first template is no longer default
    get_response = await async_client.get(
        f"{settings.API_V1_STR}/data/mapping-templates/{first_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert get_response.json()["data"]["is_default"] is False


# ============================================================================
# Test: DELETE /data/mapping-templates/{template_id} - Delete template
# ============================================================================


async def test_delete_mapping_template(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    AC#6: User can delete templates
    """
    token, company_id, location_id = await create_authenticated_user_with_company(
        async_client, async_db, "template-delete-test"
    )

    # Create template
    template_data = {
        "name": "Template To Delete",
        "mapping_config": {"fecha": "in_dt"},
        "format_config": {"number_format": "chilean", "date_format": "DD/MM/YYYY"},
    }
    create_response = await async_client.post(
        f"{settings.API_V1_STR}/data/mapping-templates",
        json=template_data,
        headers={"Authorization": f"Bearer {token}"},
    )
    template_id = create_response.json()["data"]["id"]

    # Delete template
    response = await async_client.delete(
        f"{settings.API_V1_STR}/data/mapping-templates/{template_id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == status.HTTP_200_OK
    assert "eliminada" in response.json()["message"].lower()

    # Verify template no longer exists
    get_response = await async_client.get(
        f"{settings.API_V1_STR}/data/mapping-templates/{template_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert get_response.status_code == status.HTTP_404_NOT_FOUND


async def test_delete_nonexistent_template_returns_404(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Deleting a non-existent template returns 404
    """
    token, company_id, location_id = await create_authenticated_user_with_company(
        async_client, async_db, "template-delete404-test"
    )

    response = await async_client.delete(
        f"{settings.API_V1_STR}/data/mapping-templates/999999",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == status.HTTP_404_NOT_FOUND


# ============================================================================
# Test: RLS Isolation
# ============================================================================


async def test_template_rls_isolation(
    async_client: AsyncClient,
    async_db: AsyncSession,
) -> None:
    """
    Templates from one company should not be accessible by another company's user
    """
    # Create first user with company
    token1, company1_id, location1_id = await create_authenticated_user_with_company(
        async_client, async_db, "rls-test-user1"
    )

    # Create second user with different company
    token2, company2_id, location2_id = await create_authenticated_user_with_company(
        async_client, async_db, "rls-test-user2"
    )

    # User 1 creates a template
    template_data = {
        "name": "User 1 Secret Template",
        "mapping_config": {"fecha": "in_dt"},
        "format_config": {"number_format": "chilean", "date_format": "DD/MM/YYYY"},
    }
    create_response = await async_client.post(
        f"{settings.API_V1_STR}/data/mapping-templates",
        json=template_data,
        headers={"Authorization": f"Bearer {token1}"},
    )
    template_id = create_response.json()["data"]["id"]

    # User 2 tries to access User 1's template
    get_response = await async_client.get(
        f"{settings.API_V1_STR}/data/mapping-templates/{template_id}",
        headers={"Authorization": f"Bearer {token2}"},
    )
    assert get_response.status_code == status.HTTP_404_NOT_FOUND

    # User 2 lists templates - should not see User 1's template
    list_response = await async_client.get(
        f"{settings.API_V1_STR}/data/mapping-templates",
        headers={"Authorization": f"Bearer {token2}"},
    )
    template_names = [t["name"] for t in list_response.json()["data"]]
    assert "User 1 Secret Template" not in template_names
