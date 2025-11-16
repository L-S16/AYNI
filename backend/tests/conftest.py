from collections.abc import AsyncGenerator, Generator

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import Session, delete

from app.core.config import settings
from app.core.db import async_session_maker, engine, init_db
from app.main import app
from app.models import Item, Tenant, User, UserRole
from tests.utils.user import authentication_token_from_email
from tests.utils.utils import get_superuser_token_headers, random_email


@pytest.fixture(scope="session")
def db() -> Generator[Session, None, None]:
    with Session(engine) as session:
        init_db(session)
        yield session
        statement = delete(Item)
        session.execute(statement)
        statement = delete(User)
        session.execute(statement)
        session.commit()


@pytest_asyncio.fixture(scope="function")
async def async_db() -> AsyncGenerator[AsyncSession, None]:
    """Async database session for testing seed scripts and async operations."""
    async with async_session_maker() as session:
        yield session
        await session.rollback()  # Rollback any uncommitted changes after test


@pytest.fixture(scope="module")
def client() -> Generator[TestClient, None, None]:
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def superuser_token_headers(client: TestClient) -> dict[str, str]:
    return get_superuser_token_headers(client)


@pytest.fixture(scope="module")
def normal_user_token_headers(client: TestClient, db: Session) -> dict[str, str]:
    return authentication_token_from_email(
        client=client, email=settings.EMAIL_TEST_USER, db=db
    )


# ============================================================================
# Role-Based Test Fixtures for RBAC Testing
# ============================================================================


def _create_user_with_role(
    db: Session, client: TestClient, role: UserRole, tenant_id: int | None = None
) -> tuple[User, dict[str, str]]:
    """Helper function to create a user with a specific role and return auth headers."""
    from datetime import timedelta

    from app.core.security import create_access_token, get_password_hash

    email = random_email()
    password = "testpassword123"

    # Create user with specific role
    user = User(
        email=email,
        hashed_password=get_password_hash(password),
        role=role,
        is_active=True,
        is_verified=True,
        tenant_id=tenant_id,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # Create JWT token with proper claims (tenant_id, role, email)
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        subject=str(user.id),
        expires_delta=access_token_expires,
        tenant_id=user.tenant_id,
        role=user.role.value,
        email=user.email,
    )
    headers = {"Authorization": f"Bearer {access_token}"}
    return user, headers


@pytest.fixture(scope="module")
def tenant(db: Session) -> Tenant:
    """Create a test tenant for multi-tenant testing."""
    from app.models import Tenant

    tenant = Tenant()
    db.add(tenant)
    db.commit()
    db.refresh(tenant)
    return tenant


@pytest.fixture(scope="module")
def owner_user_token_headers(
    client: TestClient, db: Session, tenant: Tenant
) -> dict[str, str]:
    """Authentication headers for OWNER role user."""
    _, headers = _create_user_with_role(db, client, UserRole.OWNER, tenant.id)
    return headers


@pytest.fixture(scope="module")
def manager_user_token_headers(
    client: TestClient, db: Session, tenant: Tenant
) -> dict[str, str]:
    """Authentication headers for MANAGER role user."""
    _, headers = _create_user_with_role(db, client, UserRole.MANAGER, tenant.id)
    return headers


@pytest.fixture(scope="module")
def analyst_user_token_headers(
    client: TestClient, db: Session, tenant: Tenant
) -> dict[str, str]:
    """Authentication headers for ANALYST role user."""
    _, headers = _create_user_with_role(db, client, UserRole.ANALYST, tenant.id)
    return headers


@pytest.fixture(scope="module")
def viewer_user_token_headers(
    client: TestClient, db: Session, tenant: Tenant
) -> dict[str, str]:
    """Authentication headers for VIEWER role user."""
    _, headers = _create_user_with_role(db, client, UserRole.VIEWER, tenant.id)
    return headers
