import asyncio
from collections.abc import AsyncGenerator, Generator

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import Session, delete

from app.core.config import settings
from app.core.db import async_session_maker, engine, init_db, init_db_async
from app.core.redis import RedisClient
from app.main import app
from app.models import Item, Tenant, User, UserRole
from tests.utils.user import authentication_token_from_email
from tests.utils.utils import get_superuser_token_headers, random_email


@pytest.fixture(scope="session")
def db() -> Generator[Session, None, None]:
    """Sync database session for test setup and teardown."""
    with Session(engine) as session:
        # Use sync init_db which works with sync engine
        init_db(session)
        yield session
        statement = delete(Item)
        session.execute(statement)
        statement = delete(User)
        session.execute(statement)
        session.commit()


@pytest_asyncio.fixture(scope="session")
async def async_db_session_init() -> AsyncGenerator[None, None]:
    """Session-scoped fixture to initialize database for async tests."""
    async with async_session_maker() as session:
        await init_db_async(session)
    yield None


@pytest_asyncio.fixture(scope="function")
async def async_db(async_db_session_init) -> AsyncGenerator[AsyncSession, None]:
    """
    Function-scoped async database session for individual tests.

    Creates a fresh session for each test and ensures cleanup afterward.
    Combined with Redis cleanup and unique test data, this provides isolation.
    """
    async with async_session_maker() as session:
        yield session
        # Roll back any uncommitted changes
        await session.rollback()
        # Close the session explicitly to release database connections
        await session.close()


@pytest_asyncio.fixture(autouse=True)
async def clear_redis():
    """
    Clear Redis before each test to prevent data collisions.

    This fixture runs automatically before every test to ensure:
    - Rate limiting counters are reset
    - Cached metrics are cleared
    - No test data persists between tests

    Autouse=True means this runs for ALL tests without explicit dependency.
    """
    try:
        redis = await RedisClient.get_client()
        await redis.flushdb()  # Clear all keys in the current database
    except Exception:
        # If Redis is not available (e.g., in some test environments),
        # silently continue - tests will still work without Redis
        pass
    yield
    # Optional: Cleanup after test too (currently not needed)


@pytest_asyncio.fixture(autouse=False, scope="function")
async def cleanup_test_data_after_test(async_db_session_init):
    """
    Clean up test data after a test to prevent accumulation.

    **IMPORTANT**: This fixture is NOT auto-enabled (autouse=False) because it's
    incompatible with module-scoped fixtures (owner_user, manager_user, etc.).

    To use this cleanup in specific tests, explicitly request it:
    ```python
    async def test_something(async_client, cleanup_test_data_after_test):
        # Test code here
        pass
    ```

    This fixture cleans:
    - Test users (*@example.com, except superuser) and their data
    - Orphaned tenants
    - Prevents database accumulation over time

    Note: This runs AFTER the test completes, so test data is available
    during the test but removed afterward.

    WARNING: Do NOT use with module-scoped fixtures as it will delete their data!
    """
    yield  # Run test first

    # Cleanup after test completes
    async with async_session_maker() as session:
        try:
            from sqlalchemy import and_, select

            from app.models import RefreshToken

            # Define test user pattern: any @example.com email EXCEPT superuser
            # This matches: newuser@example.com, loginuser@example.com, test-xyz@example.com, etc.
            # But excludes: brownbullforest@gmail.com (superuser)
            test_user_condition = and_(
                User.email.like("%@example.com"),
                User.email != "brownbullforest@gmail.com",  # Preserve superuser
            )

            # Delete refresh tokens for test users
            await session.execute(
                delete(RefreshToken).where(
                    RefreshToken.user_id.in_(select(User.id).where(test_user_condition))
                )
            )

            # Delete items belonging to test users
            await session.execute(
                delete(Item).where(
                    Item.owner_id.in_(select(User.id).where(test_user_condition))
                )
            )

            # Get tenant IDs of test users before deleting them
            result = await session.execute(
                select(User.tenant_id).where(test_user_condition).distinct()
            )
            test_tenant_ids = [row[0] for row in result.all() if row[0] is not None]

            # Delete test users
            await session.execute(delete(User).where(test_user_condition))

            # Delete orphaned tenants (tenants with no users)
            from sqlalchemy import func

            for tenant_id in test_tenant_ids:
                result = await session.execute(
                    select(func.count(User.id)).where(User.tenant_id == tenant_id)
                )
                user_count = result.scalar()

                if user_count == 0:
                    await session.execute(delete(Tenant).where(Tenant.id == tenant_id))

            await session.commit()
        except Exception:
            # If cleanup fails, roll back and continue
            # This prevents test failures from affecting the test suite
            await session.rollback()


@pytest.fixture(scope="session")
def event_loop():
    """Create session-scoped event loop for async tests.

    This prevents "Task got Future attached to a different loop" errors
    by ensuring all async fixtures share the same event loop.
    """
    policy = asyncio.get_event_loop_policy()
    loop = policy.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="module")
def client() -> Generator[TestClient, None, None]:
    with TestClient(app) as c:
        yield c


@pytest_asyncio.fixture(scope="function")
async def async_client() -> AsyncGenerator[AsyncClient, None]:
    """Async HTTP client for testing FastAPI app.

    Use this instead of TestClient to support async database sessions.
    All test functions using this fixture must be async.

    Example:
        @pytest.mark.asyncio
        async def test_something(async_client: AsyncClient):
            response = await async_client.get("/api/v1/items/")
            assert response.status_code == 200
    """
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        yield client


@pytest.fixture(scope="module")
def superuser_token_headers(client: TestClient) -> dict[str, str]:
    return get_superuser_token_headers(client)


@pytest.fixture(scope="module")
def normal_user_token_headers(client: TestClient, db: Session) -> dict[str, str]:
    return authentication_token_from_email(
        client=client, email=settings.EMAIL_TEST_USER, db=db
    )


@pytest_asyncio.fixture(scope="function")
async def async_superuser_token_headers(
    async_client: AsyncClient, async_db_session_init
) -> dict[str, str]:
    """Async version of superuser token headers for async tests."""
    login_data = {
        "username": settings.FIRST_SUPERUSER,
        "password": settings.FIRST_SUPERUSER_PASSWORD,
    }
    r = await async_client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data=login_data,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    tokens = r.json()
    a_token = tokens["access_token"]
    headers = {"Authorization": f"Bearer {a_token}"}
    return headers


@pytest_asyncio.fixture(scope="function")
async def async_normal_user_token_headers(
    async_client: AsyncClient, async_db: AsyncSession
) -> dict[str, str]:
    """Async version of normal user token headers for async tests."""
    from sqlmodel import select

    from app import crud
    from app.models import UserCreate, UserUpdate
    from tests.utils.utils import random_lower_string

    # Ensure tenant exists
    result = await async_db.execute(select(Tenant).limit(1))
    tenant = result.scalar_one_or_none()
    if not tenant:
        tenant = Tenant()
        async_db.add(tenant)
        await async_db.commit()
        await async_db.refresh(tenant)

    password = random_lower_string()
    user = await crud.get_user_by_email(
        session=async_db, email=settings.EMAIL_TEST_USER
    )
    if not user:
        user_in_create = UserCreate(email=settings.EMAIL_TEST_USER, password=password)
        user = await crud.create_user(session=async_db, user_create=user_in_create)
        # Assign tenant if not set
        if not user.tenant_id:
            user.tenant_id = tenant.id
            async_db.add(user)
            await async_db.commit()
            await async_db.refresh(user)
    else:
        user_in_update = UserUpdate(password=password)
        if not user.id:
            raise Exception("User id not set")
        user = await crud.update_user(
            session=async_db, db_user=user, user_in=user_in_update
        )
        # Ensure tenant is set
        if not user.tenant_id:
            user.tenant_id = tenant.id
            async_db.add(user)
            await async_db.commit()
            await async_db.refresh(user)

    # Login with the user to get token
    login_data = {"username": settings.EMAIL_TEST_USER, "password": password}
    r = await async_client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data=login_data,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    response = r.json()
    auth_token = response["access_token"]
    headers = {"Authorization": f"Bearer {auth_token}"}
    return headers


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
def owner_user(client: TestClient, db: Session, tenant: Tenant) -> User:
    """OWNER role user for testing."""
    user, _ = _create_user_with_role(db, client, UserRole.OWNER, tenant.id)
    return user


@pytest.fixture(scope="module")
def owner_user_token_headers(owner_user: User) -> dict[str, str]:
    """Authentication headers for OWNER role user."""
    from datetime import timedelta

    from app.core.config import settings
    from app.core.security import create_access_token

    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        subject=str(owner_user.id),
        expires_delta=access_token_expires,
        tenant_id=owner_user.tenant_id,
        role=owner_user.role.value,
        email=owner_user.email,
    )
    return {"Authorization": f"Bearer {access_token}"}


@pytest.fixture(scope="module")
def manager_user(client: TestClient, db: Session, tenant: Tenant) -> User:
    """MANAGER role user for testing."""
    user, _ = _create_user_with_role(db, client, UserRole.MANAGER, tenant.id)
    return user


@pytest.fixture(scope="module")
def manager_user_token_headers(manager_user: User) -> dict[str, str]:
    """Authentication headers for MANAGER role user."""
    from datetime import timedelta

    from app.core.config import settings
    from app.core.security import create_access_token

    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        subject=str(manager_user.id),
        expires_delta=access_token_expires,
        tenant_id=manager_user.tenant_id,
        role=manager_user.role.value,
        email=manager_user.email,
    )
    return {"Authorization": f"Bearer {access_token}"}


@pytest.fixture(scope="module")
def analyst_user(client: TestClient, db: Session, tenant: Tenant) -> User:
    """ANALYST role user for testing."""
    user, _ = _create_user_with_role(db, client, UserRole.ANALYST, tenant.id)
    return user


@pytest.fixture(scope="module")
def analyst_user_token_headers(analyst_user: User) -> dict[str, str]:
    """Authentication headers for ANALYST role user."""
    from datetime import timedelta

    from app.core.config import settings
    from app.core.security import create_access_token

    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        subject=str(analyst_user.id),
        expires_delta=access_token_expires,
        tenant_id=analyst_user.tenant_id,
        role=analyst_user.role.value,
        email=analyst_user.email,
    )
    return {"Authorization": f"Bearer {access_token}"}


@pytest.fixture(scope="module")
def viewer_user(client: TestClient, db: Session, tenant: Tenant) -> User:
    """VIEWER role user for testing."""
    user, _ = _create_user_with_role(db, client, UserRole.VIEWER, tenant.id)
    return user


@pytest.fixture(scope="module")
def viewer_user_token_headers(viewer_user: User) -> dict[str, str]:
    """Authentication headers for VIEWER role user."""
    from datetime import timedelta

    from app.core.config import settings
    from app.core.security import create_access_token

    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        subject=str(viewer_user.id),
        expires_delta=access_token_expires,
        tenant_id=viewer_user.tenant_id,
        role=viewer_user.role.value,
        email=viewer_user.email,
    )
    return {"Authorization": f"Bearer {access_token}"}
