"""
Tests for the reparse-samples endpoint.
Story 4.3 - Dynamic format preview when user changes format selection.
"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_reparse_date_formats(
    async_client: AsyncClient,
    async_normal_user_token_headers: dict[str, str],
):
    """Test reparsing dates with different format settings."""
    # Sample date values in DD/MM/YYYY format
    sample_values = ["10/01/2025 01:02", "15/06/2024", "31/12/2023"]

    # Test with DD/MM/YYYY format - should succeed
    response = await async_client.post(
        "/api/v1/data/reparse-samples",
        json={
            "sample_values": sample_values,
            "number_format": "chilean",
            "date_format": "DD/MM/YYYY",
            "data_type": "date",
        },
        headers=async_normal_user_token_headers,
    )
    assert response.status_code == 200
    data = response.json()["data"]
    assert len(data["sample_parses"]) == 3
    # All should parse successfully with the correct format
    assert all(p["success"] for p in data["sample_parses"])

    # Test with MM/DD/YYYY format - should fail for 15/06 and 31/12
    response = await async_client.post(
        "/api/v1/data/reparse-samples",
        json={
            "sample_values": sample_values,
            "number_format": "chilean",
            "date_format": "MM/DD/YYYY",
            "data_type": "date",
        },
        headers=async_normal_user_token_headers,
    )
    assert response.status_code == 200
    data = response.json()["data"]
    # First might succeed (10/01 is valid as MM/DD), but 15/06 and 31/12 should fail
    # because there's no month 15 or 31
    failed_parses = [p for p in data["sample_parses"] if not p["success"]]
    assert len(failed_parses) >= 2  # At least 2 should fail


@pytest.mark.asyncio
async def test_reparse_number_formats(
    async_client: AsyncClient,
    async_normal_user_token_headers: dict[str, str],
):
    """Test reparsing numbers with different format settings."""
    # Sample Chilean format numbers
    sample_values = ["1.234,56", "2.345,67", "10.000,00"]

    # Test with Chilean format - should succeed
    response = await async_client.post(
        "/api/v1/data/reparse-samples",
        json={
            "sample_values": sample_values,
            "number_format": "chilean",
            "date_format": "DD/MM/YYYY",
            "data_type": "number",
        },
        headers=async_normal_user_token_headers,
    )
    assert response.status_code == 200
    data = response.json()["data"]
    assert all(p["success"] for p in data["sample_parses"])
    # Verify correct parsing
    assert data["sample_parses"][0]["parsed"] == 1234.56
    assert data["sample_parses"][2]["parsed"] == 10000.0

    # Test with US format - should fail for these Chilean numbers
    response = await async_client.post(
        "/api/v1/data/reparse-samples",
        json={
            "sample_values": sample_values,
            "number_format": "us",
            "date_format": "DD/MM/YYYY",
            "data_type": "number",
        },
        headers=async_normal_user_token_headers,
    )
    assert response.status_code == 200
    data = response.json()["data"]
    # US parser will try to parse but get wrong results or fail
    # "1.234,56" in US format would be parsed very differently
    # The key is that results differ from Chilean parsing
    for parse in data["sample_parses"]:
        if parse["success"]:
            # If it parsed, it should be different from Chilean result
            assert parse["parsed"] != 1234.56 or not parse["success"]


@pytest.mark.asyncio
async def test_reparse_empty_values(
    async_client: AsyncClient,
    async_normal_user_token_headers: dict[str, str],
):
    """Test reparsing handles empty values gracefully."""
    response = await async_client.post(
        "/api/v1/data/reparse-samples",
        json={
            "sample_values": ["", "  ", "valid_date"],
            "number_format": "chilean",
            "date_format": "DD/MM/YYYY",
            "data_type": "text",
        },
        headers=async_normal_user_token_headers,
    )
    assert response.status_code == 200
    data = response.json()["data"]
    assert len(data["sample_parses"]) == 3
    # Empty values should not succeed
    assert not data["sample_parses"][0]["success"]
    assert not data["sample_parses"][1]["success"]
