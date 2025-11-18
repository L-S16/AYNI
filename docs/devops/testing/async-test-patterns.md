# Async Test Patterns and Best Practices

**Version**: 1.0
**Last Updated**: 2025-01-17
**Story Context**: Story 2-6-4 (Fix Remaining RBAC Test Failures)

## Overview

This document provides proven patterns and best practices for writing async tests in FastAPI applications using pytest-asyncio and httpx.AsyncClient. All patterns are extracted from real-world test migrations in Story 2-6-4.

---

## Basic Test Structure

### Standard Async Test Pattern

```python
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings


class TestFeatureName:
    """Test suite for feature description"""

    @pytest.mark.asyncio
    async def test_specific_behavior(
        self, async_client: AsyncClient, owner_user_token_headers: dict[str, str]
    ) -> None:
        """Test should describe expected behavior"""
        # Arrange - prepare test data
        test_data = {"field": "value"}

        # Act - perform the action
        response = await async_client.post(
            f"{settings.API_V1_STR}/endpoint",
            headers=owner_user_token_headers,
            json=test_data,
        )

        # Assert - verify results
        assert response.status_code == 200
        data = response.json()
        assert data["field"] == "value"
```

**Key Components**:
1. `@pytest.mark.asyncio` - Marks test as async
2. `async def test_*` - Test function is async
3. `AsyncClient` - For HTTP requests
4. `await` - All async operations must be awaited
5. Arrange-Act-Assert pattern

---

## Authentication Patterns

### Pattern 1: Using Authentication Fixtures

**Recommended**: Use pre-configured auth fixtures from conftest.py

```python
@pytest.mark.asyncio
async def test_with_owner_auth(
    self, async_client: AsyncClient, owner_user_token_headers: dict[str, str]
) -> None:
    """Test with OWNER role authentication"""
    response = await async_client.get(
        f"{settings.API_V1_STR}/admin/resource",
        headers=owner_user_token_headers,
    )
    assert response.status_code == 200
```

**Available Auth Fixtures**:
- `owner_user_token_headers` - OWNER role (highest permissions)
- `manager_user_token_headers` - MANAGER role
- `analyst_user_token_headers` - ANALYST role
- `viewer_user_token_headers` - VIEWER role (read-only)
- `async_superuser_token_headers` - Superuser (bypasses RBAC)
- `async_normal_user_token_headers` - Regular user with tenant

### Pattern 2: Manual Login in Test

**Use when**: You need to test login flow itself or custom credentials

```python
@pytest.mark.asyncio
async def test_manual_login(self, async_client: AsyncClient) -> None:
    """Test manual authentication"""
    login_data = {
        "username": "user@example.com",
        "password": "password123",
    }
    response = await async_client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data=login_data,  # Note: data, not json
        headers={"Content-Type": "application/x-www-form-urlencoded"},  # Required!
    )
    assert response.status_code == 200

    tokens = response.json()
    access_token = tokens["access_token"]
    auth_headers = {"Authorization": f"Bearer {access_token}"}

    # Use token for subsequent requests
    response = await async_client.get(
        f"{settings.API_V1_STR}/users/me",
        headers=auth_headers,
    )
    assert response.status_code == 200
```

**Critical**: Form data login requires:
- `data=` parameter (not `json=`)
- `Content-Type: application/x-www-form-urlencoded` header

### Pattern 3: Creating Custom Test User

**Use when**: You need specific user attributes

```python
@pytest.mark.asyncio
async def test_with_custom_user(
    self, async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """Test with custom user attributes"""
    from sqlalchemy import select
    from app.models import Tenant, UserRole
    from app import crud
    from tests.utils.user import user_authentication_headers
    from tests.utils.utils import random_email, random_lower_string

    # 1. Get or create tenant
    result = await async_db.execute(select(Tenant).limit(1))
    tenant = result.scalar_one_or_none()
    if not tenant:
        tenant = Tenant()
        async_db.add(tenant)
        await async_db.commit()
        await async_db.refresh(tenant)

    # 2. Create custom user
    email = random_email()
    password = random_lower_string()
    user_in = UserCreate(
        email=email,
        password=password,
        full_name="Custom Test User",
        is_verified=True,  # Custom attribute
    )
    user = await crud.create_user(session=async_db, user_create=user_in)

    # 3. Assign tenant and role
    user.tenant_id = tenant.id
    user.role = UserRole.MANAGER
    async_db.add(user)
    await async_db.commit()
    await async_db.refresh(user)

    # 4. Get auth headers
    headers = await user_authentication_headers(
        client=async_client, email=email, password=password
    )

    # 5. Use in test
    response = await async_client.get(
        f"{settings.API_V1_STR}/users/me",
        headers=headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["full_name"] == "Custom Test User"
```

---

## HTTP Request Patterns

### Pattern 1: GET Request

```python
@pytest.mark.asyncio
async def test_get_resource(
    self, async_client: AsyncClient, owner_user_token_headers: dict[str, str]
) -> None:
    """Test GET request"""
    response = await async_client.get(
        f"{settings.API_V1_STR}/items/123",
        headers=owner_user_token_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == 123
```

### Pattern 2: POST Request (JSON)

```python
@pytest.mark.asyncio
async def test_create_resource(
    self, async_client: AsyncClient, owner_user_token_headers: dict[str, str]
) -> None:
    """Test POST request with JSON payload"""
    item_data = {
        "title": "New Item",
        "description": "Test description",
    }
    response = await async_client.post(
        f"{settings.API_V1_STR}/items/",
        headers=owner_user_token_headers,
        json=item_data,  # Use json parameter for JSON payloads
    )
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == item_data["title"]
```

### Pattern 3: POST Request (Form Data)

```python
@pytest.mark.asyncio
async def test_login_with_form_data(self, async_client: AsyncClient) -> None:
    """Test POST request with form data"""
    form_data = {
        "username": "user@example.com",
        "password": "password123",
    }
    response = await async_client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data=form_data,  # Use data parameter for form data
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert response.status_code == 200
```

### Pattern 4: PATCH Request

```python
@pytest.mark.asyncio
async def test_update_resource(
    self, async_client: AsyncClient, owner_user_token_headers: dict[str, str]
) -> None:
    """Test PATCH request for partial update"""
    update_data = {"title": "Updated Title"}
    response = await async_client.patch(
        f"{settings.API_V1_STR}/items/123",
        headers=owner_user_token_headers,
        json=update_data,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Updated Title"
```

### Pattern 5: DELETE Request

```python
@pytest.mark.asyncio
async def test_delete_resource(
    self, async_client: AsyncClient, owner_user_token_headers: dict[str, str]
) -> None:
    """Test DELETE request"""
    response = await async_client.delete(
        f"{settings.API_V1_STR}/items/123",
        headers=owner_user_token_headers,
    )
    assert response.status_code == 200

    # Verify deletion
    get_response = await async_client.get(
        f"{settings.API_V1_STR}/items/123",
        headers=owner_user_token_headers,
    )
    assert get_response.status_code == 404
```

---

## Database Interaction Patterns

### Pattern 1: Read from Database

```python
@pytest.mark.asyncio
async def test_verify_in_database(
    self, async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """Test with database verification"""
    from sqlalchemy import select
    from app.models import User

    # Perform action via API
    response = await async_client.post(...)

    # Verify in database
    email = response.json()["email"]
    result = await async_db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()

    assert user is not None
    assert user.email == email
```

### Pattern 2: Create Test Data in Database

```python
@pytest.mark.asyncio
async def test_with_existing_data(
    self, async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """Test with pre-created database data"""
    from app import crud

    # Create test data
    user_in = UserCreate(email="test@example.com", password="password123")
    user = await crud.create_user(session=async_db, user_create=user_in)
    await async_db.commit()
    await async_db.refresh(user)

    # Use in test
    response = await async_client.get(f"/users/{user.id}")
    assert response.status_code == 200
```

### Pattern 3: Update Existing Data

```python
@pytest.mark.asyncio
async def test_update_database_record(
    self, async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """Test updating existing database record"""
    from app import crud

    # Create initial data
    item_in = ItemCreate(title="Original")
    item = await crud.create_item(session=async_db, item_create=item_in, owner_id=1)
    await async_db.commit()
    await async_db.refresh(item)

    # Update via CRUD
    item_update = ItemUpdate(title="Updated")
    updated_item = await crud.update_item(
        session=async_db, db_item=item, item_in=item_update
    )
    await async_db.commit()
    await async_db.refresh(updated_item)

    assert updated_item.title == "Updated"
```

### Pattern 4: Delete from Database

```python
@pytest.mark.asyncio
async def test_cleanup_test_data(
    self, async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """Test with database cleanup"""
    from app import crud

    # Create test data
    user = await crud.create_user(...)
    await async_db.commit()

    # Perform test
    # ...

    # Cleanup
    await crud.delete_user(session=async_db, user_id=user.id)
    await async_db.commit()
```

### Pattern 5: Raw SQL Query

```python
@pytest.mark.asyncio
async def test_with_raw_sql(self, async_db: AsyncSession) -> None:
    """Test with raw SQL query"""
    from sqlalchemy import text

    # Execute raw SQL
    result = await async_db.execute(
        text("SELECT * FROM users WHERE email = :email"),
        {"email": "test@example.com"}
    )
    row = result.first()

    assert row is not None
    assert row.email == "test@example.com"
```

---

## RBAC Testing Patterns

### Pattern 1: Test All Roles for Endpoint

```python
class TestEndpointRBAC:
    """Test RBAC for /api/v1/admin/resource endpoint"""

    @pytest.mark.asyncio
    async def test_owner_can_access(
        self, async_client: AsyncClient, owner_user_token_headers: dict[str, str]
    ) -> None:
        """OWNER role should successfully access endpoint"""
        response = await async_client.post(
            f"{settings.API_V1_STR}/admin/resource",
            headers=owner_user_token_headers,
        )
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_manager_cannot_access(
        self, async_client: AsyncClient, manager_user_token_headers: dict[str, str]
    ) -> None:
        """MANAGER role should get 403 Forbidden"""
        response = await async_client.post(
            f"{settings.API_V1_STR}/admin/resource",
            headers=manager_user_token_headers,
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_analyst_cannot_access(
        self, async_client: AsyncClient, analyst_user_token_headers: dict[str, str]
    ) -> None:
        """ANALYST role should get 403 Forbidden"""
        response = await async_client.post(
            f"{settings.API_V1_STR}/admin/resource",
            headers=analyst_user_token_headers,
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_viewer_cannot_access(
        self, async_client: AsyncClient, viewer_user_token_headers: dict[str, str]
    ) -> None:
        """VIEWER role should get 403 Forbidden"""
        response = await async_client.post(
            f"{settings.API_V1_STR}/admin/resource",
            headers=viewer_user_token_headers,
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_unauthenticated_cannot_access(self, async_client: AsyncClient) -> None:
        """Unauthenticated request should get 401 Unauthorized"""
        response = await async_client.post(f"{settings.API_V1_STR}/admin/resource")
        assert response.status_code == 401
```

### Pattern 2: Test Multi-Role Endpoint

```python
@pytest.mark.asyncio
async def test_owner_and_manager_can_access(
    self, async_client: AsyncClient, owner_user_token_headers: dict[str, str]
) -> None:
    """OWNER role should access OWNER+MANAGER endpoint"""
    response = await async_client.post(
        f"{settings.API_V1_STR}/management/resource",
        headers=owner_user_token_headers,
    )
    # Should not get 401 or 403
    assert response.status_code not in [401, 403]

@pytest.mark.asyncio
async def test_manager_can_access(
    self, async_client: AsyncClient, manager_user_token_headers: dict[str, str]
) -> None:
    """MANAGER role should access OWNER+MANAGER endpoint"""
    response = await async_client.post(
        f"{settings.API_V1_STR}/management/resource",
        headers=manager_user_token_headers,
    )
    # Should not get 401 or 403
    assert response.status_code not in [401, 403]
```

### Pattern 3: Test Tenant Isolation

```python
@pytest.mark.asyncio
async def test_user_cannot_access_other_tenant_data(
    self, async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """Users should only access data from their own tenant"""
    from sqlalchemy import select
    from app.models import Tenant, UserRole

    # Create two tenants
    tenant1 = Tenant()
    tenant2 = Tenant()
    async_db.add_all([tenant1, tenant2])
    await async_db.commit()

    # Create user in tenant1
    user1_in = UserCreate(email="user1@example.com", password="pass")
    user1 = await crud.create_user(session=async_db, user_create=user1_in)
    user1.tenant_id = tenant1.id
    user1.role = UserRole.OWNER
    async_db.add(user1)
    await async_db.commit()

    # Create item in tenant2
    item_in = ItemCreate(title="Tenant2 Item")
    item = await crud.create_item(session=async_db, item_create=item_in, owner_id=999)
    item.tenant_id = tenant2.id
    async_db.add(item)
    await async_db.commit()

    # User1 tries to access tenant2's item
    headers = await user_authentication_headers(
        client=async_client, email="user1@example.com", password="pass"
    )
    response = await async_client.get(
        f"{settings.API_V1_STR}/items/{item.id}",
        headers=headers,
    )
    # Should be forbidden or not found
    assert response.status_code in [403, 404]
```

---

## Test Data Patterns

### Pattern 1: Random Test Data

```python
from tests.utils.utils import random_email, random_lower_string

@pytest.mark.asyncio
async def test_with_random_data(self, async_client: AsyncClient) -> None:
    """Test with randomly generated data to avoid collisions"""
    user_data = {
        "email": random_email(),  # Generates unique email
        "password": random_lower_string(),  # Generates random password
        "full_name": f"Test User {random_lower_string()[:8]}",
    }
    response = await async_client.post(
        f"{settings.API_V1_STR}/users/",
        json=user_data,
    )
    assert response.status_code == 200
```

### Pattern 2: Fixture-Based Test Data

```python
@pytest_asyncio.fixture
async def sample_item(async_db: AsyncSession) -> Item:
    """Create a sample item for tests"""
    from app import crud

    item_in = ItemCreate(
        title="Sample Item",
        description="For testing purposes",
    )
    item = await crud.create_item(session=async_db, item_create=item_in, owner_id=1)
    await async_db.commit()
    await async_db.refresh(item)
    return item

@pytest.mark.asyncio
async def test_with_fixture_data(
    self, async_client: AsyncClient, sample_item: Item
) -> None:
    """Test using fixture-provided data"""
    response = await async_client.get(f"{settings.API_V1_STR}/items/{sample_item.id}")
    assert response.status_code == 200
```

### Pattern 3: Parameterized Tests

```python
@pytest.mark.asyncio
@pytest.mark.parametrize(
    "email,password,expected_status",
    [
        ("valid@example.com", "goodpassword123", 200),
        ("invalid", "password", 422),  # Invalid email format
        ("user@example.com", "short", 422),  # Password too short
        ("", "password123", 422),  # Empty email
    ],
)
async def test_user_creation_validation(
    self,
    async_client: AsyncClient,
    email: str,
    password: str,
    expected_status: int,
) -> None:
    """Test user creation with various inputs"""
    user_data = {"email": email, "password": password}
    response = await async_client.post(
        f"{settings.API_V1_STR}/users/",
        json=user_data,
    )
    assert response.status_code == expected_status
```

---

## Error Testing Patterns

### Pattern 1: Test 404 Not Found

```python
@pytest.mark.asyncio
async def test_get_nonexistent_resource(
    self, async_client: AsyncClient, owner_user_token_headers: dict[str, str]
) -> None:
    """Test getting non-existent resource returns 404"""
    response = await async_client.get(
        f"{settings.API_V1_STR}/items/99999",  # Non-existent ID
        headers=owner_user_token_headers,
    )
    assert response.status_code == 404
    data = response.json()
    assert "detail" in data
```

### Pattern 2: Test 422 Validation Error

```python
@pytest.mark.asyncio
async def test_invalid_payload(
    self, async_client: AsyncClient, owner_user_token_headers: dict[str, str]
) -> None:
    """Test invalid payload returns 422"""
    invalid_data = {
        "title": "",  # Empty title (invalid)
        "description": "x" * 10000,  # Too long
    }
    response = await async_client.post(
        f"{settings.API_V1_STR}/items/",
        headers=owner_user_token_headers,
        json=invalid_data,
    )
    assert response.status_code == 422
    data = response.json()
    assert "detail" in data
```

### Pattern 3: Test 403 Forbidden

```python
@pytest.mark.asyncio
async def test_insufficient_permissions(
    self, async_client: AsyncClient, viewer_user_token_headers: dict[str, str]
) -> None:
    """Test insufficient permissions returns 403"""
    response = await async_client.delete(
        f"{settings.API_V1_STR}/items/123",
        headers=viewer_user_token_headers,  # VIEWER cannot delete
    )
    assert response.status_code == 403
```

### Pattern 4: Test 401 Unauthorized

```python
@pytest.mark.asyncio
async def test_no_authentication(self, async_client: AsyncClient) -> None:
    """Test missing authentication returns 401"""
    response = await async_client.get(f"{settings.API_V1_STR}/users/me")
    # No headers provided
    assert response.status_code == 401
```

---

## Mocking Patterns

### Pattern 1: Mock External Email Service

```python
from unittest.mock import AsyncMock, patch

@pytest.mark.asyncio
async def test_with_mocked_email(
    self, async_client: AsyncClient, owner_user_token_headers: dict[str, str]
) -> None:
    """Test with mocked email service"""
    with patch("app.api.routes.utils.send_email", new_callable=AsyncMock) as mock_send:
        mock_send.return_value = None

        email_data = {"email_to": "test@example.com"}
        response = await async_client.post(
            f"{settings.API_V1_STR}/utils/test-email/",
            headers=owner_user_token_headers,
            json=email_data,
        )

        assert response.status_code == 201
        mock_send.assert_called_once()
```

**Critical**: Patch at the route level, not at the utility level:
- ✅ `patch("app.api.routes.utils.send_email")`
- ❌ `patch("app.utils.send_email")`

### Pattern 2: Mock Background Task

```python
@pytest.mark.asyncio
async def test_with_mocked_task(
    self, async_client: AsyncClient, owner_user_token_headers: dict[str, str]
) -> None:
    """Test with mocked Celery task"""
    with patch("app.api.routes.tasks.celery_app.send_task") as mock_task:
        mock_task.return_value.id = "mock-task-id"

        response = await async_client.post(
            f"{settings.API_V1_STR}/tasks/sample",
            headers=owner_user_token_headers,
        )

        assert response.status_code == 200
        mock_task.assert_called_once()
```

---

## Cleanup Patterns

### Pattern 1: Automatic Cleanup (Recommended)

**NEW in Story 2-6-5**: The test suite now includes automatic cleanup for all test users!

```python
from tests.utils.utils import random_email

@pytest.mark.asyncio
async def test_with_automatic_cleanup(
    self, async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """Test with automatic cleanup - just use random_email()!"""
    from app import crud

    # Create test user with UUID-based email
    email = random_email()  # e.g., "test-a1b2c3d4e5f6@example.com"
    user_in = UserCreate(email=email, password="testpass123")
    user = await crud.create_user(session=async_db, user_create=user_in)
    await async_db.commit()

    # Perform test
    response = await async_client.get(f"/users/{user.id}")
    assert response.status_code == 200

    # No manual cleanup needed! The cleanup_test_data_after_test() autouse
    # fixture will automatically:
    # 1. Delete all refresh tokens for test-*@example.com users
    # 2. Delete all items owned by test users
    # 3. Delete all test users
    # 4. Delete orphaned tenants
```

**How it works**: The `cleanup_test_data_after_test()` autouse fixture in `tests/conftest.py` runs after EVERY test and removes all users with `test-*@example.com` email pattern.

**Benefits**:
- ✅ No manual cleanup code needed
- ✅ Works even if test fails or raises exception
- ✅ Prevents test data accumulation
- ✅ Safe for mixed production + test databases

### Pattern 2: Manual Cleanup (Legacy)

**Use when**: You need specific cleanup logic or non-test-email users

```python
@pytest.mark.asyncio
async def test_with_manual_cleanup(
    self, async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """Test with manual cleanup"""
    from app import crud

    # Create test data
    user = await crud.create_user(...)
    await async_db.commit()

    try:
        # Perform test
        response = await async_client.get(f"/users/{user.id}")
        assert response.status_code == 200
    finally:
        # Always cleanup, even if test fails
        await crud.delete_user(session=async_db, user_id=user.id)
        await async_db.commit()
```

### Pattern 3: Fixture Cleanup with Yield

**Use when**: You need reusable test data across multiple tests

```python
@pytest_asyncio.fixture
async def temp_user(async_db: AsyncSession) -> User:
    """Create temporary user that's automatically cleaned up"""
    from app import crud
    from tests.utils.utils import random_email

    # Setup - use random_email() for automatic cleanup
    email = random_email()
    user_in = UserCreate(email=email, password="testpass123")
    user = await crud.create_user(session=async_db, user_create=user_in)
    await async_db.commit()
    await async_db.refresh(user)

    yield user

    # Teardown is optional now since autouse fixture handles it
    # But you can add specific cleanup if needed
```

---

## Performance Testing Patterns

### Pattern 1: Test Response Time

```python
import time

@pytest.mark.asyncio
async def test_response_time(
    self, async_client: AsyncClient, owner_user_token_headers: dict[str, str]
) -> None:
    """Test endpoint response time"""
    start = time.time()

    response = await async_client.get(
        f"{settings.API_V1_STR}/items/",
        headers=owner_user_token_headers,
    )

    elapsed = time.time() - start

    assert response.status_code == 200
    assert elapsed < 1.0  # Should respond in less than 1 second
```

### Pattern 2: Test Bulk Operations

```python
@pytest.mark.asyncio
async def test_bulk_creation(
    self, async_client: AsyncClient, async_db: AsyncSession
) -> None:
    """Test creating multiple items efficiently"""
    from app import crud

    items = []
    for i in range(100):
        item_in = ItemCreate(title=f"Item {i}")
        item = await crud.create_item(session=async_db, item_create=item_in, owner_id=1)
        items.append(item)

    await async_db.commit()

    assert len(items) == 100
```

---

## Best Practices Summary

### ✅ Do:

1. **Always use `await`** for async operations
2. **Use fixture-based auth** (`owner_user_token_headers`, etc.)
3. **Add Content-Type header** for form data requests
4. **Assign tenant_id** to test users
5. **Use `random_email()` for all test users** - automatic cleanup enabled!
6. **Let autouse fixtures handle cleanup** - no manual cleanup needed
7. **Mock external services** (email, payments)
8. **Test all RBAC roles** for protected endpoints
9. **Use descriptive test names** that explain behavior
10. **Follow Arrange-Act-Assert** pattern

### ❌ Don't:

1. **Don't mix sync and async** tests in same suite
2. **Don't forget `@pytest.mark.asyncio`** decorator
3. **Don't use sync fixtures** (`client`, `db`) in async tests
4. **Don't hard-code test data** that might collide
5. **Don't skip tenant assignment** for RBAC tests
6. **Don't patch at wrong level** (patch route, not utility)
7. **Don't forget to commit** database changes
8. **Don't leave test data** in database
9. **Don't test implementation** details
10. **Don't ignore fixture dependencies** (async_db_session_init)

---

## References

- **Migration Guide**: [async-test-migration-guide.md](./async-test-migration-guide.md)
- **Common Errors**: [common-errors-and-fixes.md](./common-errors-and-fixes.md)
- **Test Utilities**: [test-utility-functions.md](./test-utility-functions.md)
- **Example Tests**: `backend/tests/api/routes/test_users.py`
- **Fixtures**: `backend/tests/conftest.py`

---

**Document History**:
- v1.0 (2025-01-17): Initial patterns from Story 2-6-4 successful migrations
