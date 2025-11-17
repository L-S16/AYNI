from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.core.config import settings
from app.models import User


def test_create_user(
    client: TestClient, owner_user_token_headers: dict[str, str], db: Session
) -> None:
    """Test that OWNER can create users via private endpoint."""
    r = client.post(
        f"{settings.API_V1_STR}/private/users/",
        headers=owner_user_token_headers,
        json={
            "email": "pollo@listo.com",
            "password": "password123",
            "full_name": "Pollo Listo",
        },
    )

    assert r.status_code == 200

    data = r.json()

    user = db.exec(select(User).where(User.id == data["id"])).first()

    assert user
    assert user.email == "pollo@listo.com"
    assert user.full_name == "Pollo Listo"


def test_create_user_manager_forbidden(
    client: TestClient, manager_user_token_headers: dict[str, str]
) -> None:
    """Test that MANAGER gets 403 when trying to create users."""
    r = client.post(
        f"{settings.API_V1_STR}/private/users/",
        headers=manager_user_token_headers,
        json={
            "email": "test@example.com",
            "password": "password123",
            "full_name": "Test User",
        },
    )

    assert r.status_code == 403
    data = r.json()
    assert "Insufficient permissions" in data["detail"]
