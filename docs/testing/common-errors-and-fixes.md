# Common Async Test Errors and Fixes

**Version**: 1.0
**Last Updated**: 2025-01-17
**Story Context**: Story 2-6-4 (Fix Remaining RBAC Test Failures)

## Overview

This document catalogs all common errors encountered during async test migration and their proven solutions. Each error includes the full error message, root cause analysis, and working fix with code examples.

---

## Error 1: KeyError: 'access_token'

### Error Message

```python
KeyError: 'access_token'
  File "tests/conftest.py", line 123, in async_superuser_token_headers
    a_token = tokens["access_token"]
```

### When It Occurs

When authentication fixtures try to login but get HTTP 400 response instead of 200.

### Root Cause

Missing `Content-Type` header on form data POST requests. FastAPI login endpoints expect `application/x-www-form-urlencoded` content type, but httpx.AsyncClient doesn't automatically set this when using the `data` parameter.

### How to Identify

Check the actual HTTP response:
```python
r = await async_client.post(
    f"{settings.API_V1_STR}/login/access-token",
    data=login_data,
)
print(f"Status: {r.status_code}")  # Will show 400
print(f"Body: {r.json()}")  # Will show "Incorrect email or password"
```

### The Fix

Always include `Content-Type` header for form data requests:

```python
# Before (broken):
login_data = {
    "username": "user@example.com",
    "password": "password123",
}
r = await async_client.post(
    f"{settings.API_V1_STR}/login/access-token",
    data=login_data,
)

# After (fixed):
login_data = {
    "username": "user@example.com",
    "password": "password123",
}
r = await async_client.post(
    f"{settings.API_V1_STR}/login/access-token",
    data=login_data,
    headers={"Content-Type": "application/x-www-form-urlencoded"},  # Add this!
)
```

### Where to Apply

Apply this fix in all files that authenticate users:

1. **tests/conftest.py**:
   - `async_superuser_token_headers` fixture
   - `async_normal_user_token_headers` fixture
   - All role-based token header fixtures

2. **tests/utils/utils.py**:
   - `get_superuser_token_headers()` function

3. **tests/utils/user.py**:
   - `user_authentication_headers()` function

4. **Any test file** that directly calls login endpoint

### Verification

```python
r = await async_client.post(
    f"{settings.API_V1_STR}/login/access-token",
    data=login_data,
    headers={"Content-Type": "application/x-www-form-urlencoded"},
)
assert r.status_code == 200  # Should pass now
tokens = r.json()
assert "access_token" in tokens  # Should pass now
```

---

## Error 2: RuntimeError: coroutine was never awaited

### Error Message

```python
RuntimeError: coroutine 'create_user' was never awaited
  File "tests/utils/user.py", line 32
    user = crud.create_user(session=db, user_create=user_in)
RuntimeWarning: Enable tracemalloc to get the object allocation traceback
```

### When It Occurs

When synchronous test utility functions call async CRUD operations without `await`.

### Root Cause

Test utility functions in `tests/utils/user.py` and `tests/utils/utils.py` were not converted to async, but they call async CRUD functions like `crud.create_user()`.

### How to Identify

Look for test utility functions that:
1. Are defined as `def function_name(...)` (not async)
2. Call async CRUD operations: `crud.create_*`, `crud.get_*`, `crud.update_*`
3. Use synchronous database sessions: `db: Session`

### The Fix

Convert the entire utility function to async:

```python
# Before (broken):
def create_random_user(db: Session) -> User:
    """Create a random user for testing."""
    email = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=email, password=password)
    user = crud.create_user(session=db, user_create=user_in)  # Missing await!
    return user

# After (fixed):
async def create_random_user(db: AsyncSession) -> User:
    """Create a random user for testing (async)."""
    email = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=email, password=password)
    user = await crud.create_user(session=db, user_create=user_in)  # Added await
    return user
```

### Complete Conversion Checklist

For each utility function:

1. ✅ Change `def` → `async def`
2. ✅ Change `Session` → `AsyncSession`
3. ✅ Change `TestClient` → `AsyncClient`
4. ✅ Add `await` to all CRUD operations
5. ✅ Add `await` to all HTTP client calls
6. ✅ Add docstring note: "(async)"

### Files to Convert

**Critical files** (must be converted first):

1. **tests/utils/user.py**:
   - `user_authentication_headers()` - Used by all auth tests
   - `create_random_user()` - Used for test data setup
   - `authentication_token_from_email()` - Used by auth fixtures

2. **tests/utils/utils.py**:
   - `get_superuser_token_headers()` - Used by admin tests

### Example: Complete File Conversion

**tests/utils/user.py** before and after:

```python
# Before (sync):
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

def user_authentication_headers(
    *, client: TestClient, email: str, password: str
) -> dict[str, str]:
    data = {"username": email, "password": password}
    r = client.post(f"{settings.API_V1_STR}/login/access-token", data=data)
    response = r.json()
    auth_token = response["access_token"]
    headers = {"Authorization": f"Bearer {auth_token}"}
    return headers

# After (async):
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

async def user_authentication_headers(
    *, client: AsyncClient, email: str, password: str
) -> dict[str, str]:
    """Get authentication headers for a user (async)."""
    data = {"username": email, "password": password}
    r = await client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data=data,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    response = r.json()
    auth_token = response["access_token"]
    headers = {"Authorization": f"Bearer {auth_token}"}
    return headers
```

### Verification

After conversion, verify no warnings appear:

```bash
pytest tests/api/test_users.py -v
# Should see no "RuntimeWarning: coroutine was never awaited"
```

---

## Error 3: Database Not Initialized

### Error Message

```python
# HTTP 400 response when trying to login
# OR
sqlalchemy.exc.OperationalError: no such table: user
```

### When It Occurs

When async authentication fixtures try to login before the database is initialized.

### Root Cause

Async fixtures have no explicit dependency on `async_db_session_init`, so pytest doesn't guarantee database initialization happens first.

### How to Identify

Test fails with 400 error on login, but the credentials are correct. Database initialization happens inconsistently (sometimes passes, sometimes fails).

### The Fix

Add `async_db_session_init` as an explicit fixture dependency:

```python
# Before (broken):
@pytest_asyncio.fixture(scope="function")
async def async_superuser_token_headers(async_client: AsyncClient) -> dict[str, str]:
    """Async version of superuser token headers."""
    login_data = {
        "username": settings.FIRST_SUPERUSER,
        "password": settings.FIRST_SUPERUSER_PASSWORD,
    }
    r = await async_client.post(...)
    # Database may not be initialized yet!

# After (fixed):
@pytest_asyncio.fixture(scope="function")
async def async_superuser_token_headers(
    async_client: AsyncClient,
    async_db_session_init  # Add this dependency!
) -> dict[str, str]:
    """Async version of superuser token headers."""
    login_data = {
        "username": settings.FIRST_SUPERUSER,
        "password": settings.FIRST_SUPERUSER_PASSWORD,
    }
    r = await async_client.post(...)
    # Database guaranteed to be initialized
```

### Where to Apply

In **tests/conftest.py**, add `async_db_session_init` dependency to:

1. `async_superuser_token_headers`
2. `async_normal_user_token_headers`
3. All role-based authentication fixtures:
   - `owner_user_token_headers`
   - `manager_user_token_headers`
   - `analyst_user_token_headers`
   - `viewer_user_token_headers`

### Complete Example

```python
@pytest_asyncio.fixture(scope="function")
async def owner_user_token_headers(
    async_client: AsyncClient,
    async_db: AsyncSession,
    async_db_session_init  # Ensures DB is initialized
) -> dict[str, str]:
    """Create OWNER role user and return auth headers."""
    from sqlalchemy import select
    from app.models import Tenant, UserRole

    # Create tenant
    result = await async_db.execute(select(Tenant).limit(1))
    tenant = result.scalar_one_or_none()
    if not tenant:
        tenant = Tenant()
        async_db.add(tenant)
        await async_db.commit()
        await async_db.refresh(tenant)

    # Create owner user
    email = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=email, password=password, full_name="Owner User")
    user = await crud.create_user(session=async_db, user_create=user_in)
    user.tenant_id = tenant.id
    user.role = UserRole.OWNER
    async_db.add(user)
    await async_db.commit()

    # Get auth headers
    return await user_authentication_headers(client=async_client, email=email, password=password)
```

### Verification

```python
# Database should be initialized before any authentication attempt
# Tests should pass consistently (not intermittently)
pytest tests/api/test_users.py -v --count=5  # Run 5 times, should always pass
```

---

## Error 4: SyntaxError: 'await' outside async function

### Error Message

```python
File "tests/api/test_items_rbac.py", line 163
    response = await async_client.post(
               ^^^^^
SyntaxError: 'await' outside async function
```

### When It Occurs

When converting `@pytest.fixture` functions to async incorrectly.

### Root Cause

Fixtures require special handling. You cannot just:
1. Add `@pytest.mark.asyncio` to a fixture
2. Change `def` to `async def`

Fixtures need `@pytest_asyncio.fixture` decorator instead.

### How to Identify

Look for functions with:
- `@pytest.fixture` decorator
- Changed to `async def`
- But still have `@pytest.fixture` (not `@pytest_asyncio.fixture`)

### The Fix

Use `@pytest_asyncio.fixture` for async fixtures:

```python
# Before (broken):
@pytest.fixture
def sample_item_id(
    self, client: TestClient, owner_user_token_headers: dict[str, str]
) -> str:
    """Create a sample item and return its ID"""
    item_data = {"title": "Test Item", "description": "For GET tests"}
    response = await async_client.post(  # ERROR: await outside async function
        f"{settings.API_V1_STR}/items/",
        headers=owner_user_token_headers,
        json=item_data,
    )
    return response.json()["id"]

# After (fixed):
import pytest_asyncio

@pytest_asyncio.fixture
async def sample_item_id(
    self, async_client: AsyncClient, owner_user_token_headers: dict[str, str]
) -> str:
    """Create a sample item and return its ID (async)"""
    item_data = {"title": "Test Item", "description": "For GET tests"}
    response = await async_client.post(
        f"{settings.API_V1_STR}/items/",
        headers=owner_user_token_headers,
        json=item_data,
    )
    return response.json()["id"]
```

### Fixture Conversion Checklist

1. ✅ Import: `import pytest_asyncio`
2. ✅ Change: `@pytest.fixture` → `@pytest_asyncio.fixture`
3. ✅ Change: `def fixture_name` → `async def fixture_name`
4. ✅ Update parameters: `TestClient` → `AsyncClient`, `Session` → `AsyncSession`
5. ✅ Add `await` to all async operations
6. ✅ Update docstring to note "(async)"

### Regular Test vs Fixture

**Regular test function**:
```python
@pytest.mark.asyncio  # Use this for tests
async def test_example(self, async_client: AsyncClient) -> None:
    response = await async_client.get("/endpoint")
    assert response.status_code == 200
```

**Fixture function**:
```python
@pytest_asyncio.fixture  # Use this for fixtures
async def example_fixture(async_client: AsyncClient) -> dict:
    response = await async_client.get("/endpoint")
    return response.json()
```

### Verification

```bash
python -m py_compile tests/api/test_items_rbac.py
# Should compile without SyntaxError
```

---

## Error 5: Task got Future attached to different loop

### Error Message

```python
RuntimeError: Task <Task pending ...> got Future attached to a different loop
```

### When It Occurs

When mixing sync (`TestClient`) and async (`AsyncClient`) tests in the same test run.

### Root Cause

Sync tests create their own event loop, conflicting with the session-scoped async event loop.

### How to Identify

- Individual test files pass when run alone
- Test suite fails when run together
- Error mentions "different loop"

### The Fix

**Complete migration**: Convert ALL test files to async. You cannot have both sync and async tests in the same suite.

### Interim Workaround

Run async and sync tests separately:

```bash
# Run only async tests
pytest tests/api/test_users.py tests/api/test_login.py -v

# Run only sync tests
pytest tests/api/test_items.py -v
```

### Long-term Solution

Follow Story 2-6-5 to complete migration of remaining test files:
- `test_items.py`
- `test_monitoring.py`
- `test_private.py`
- `test_tasks.py`

### Verification

After all files are migrated:

```bash
pytest tests/api/ -v
# Should run entire suite without loop errors
```

---

## Error 6: Event Loop Already Running

### Error Message

```python
RuntimeError: This event loop is already running
```

### When It Occurs

When trying to run async code in a context that already has a running event loop.

### Root Cause

pytest-asyncio needs a properly configured event loop scope.

### The Fix

Ensure `conftest.py` has session-scoped event loop:

```python
import asyncio
import pytest

@pytest.fixture(scope="session")
def event_loop():
    """Create session-scoped event loop for async tests."""
    policy = asyncio.get_event_loop_policy()
    loop = policy.new_event_loop()
    yield loop
    loop.close()
```

### Where to Apply

In **tests/conftest.py** at the module level.

### Verification

```bash
pytest tests/api/ -v
# Should not see "event loop already running" errors
```

---

## Error 7: User has no tenant association

### Error Message

```python
HTTPException: 403 Forbidden
Detail: "User has no tenant association"
```

### When It Occurs

When testing endpoints protected by RBAC decorators (e.g., `@require_role(UserRole.OWNER)`).

### Root Cause

Test users created without `tenant_id` assignment. RBAC system requires all users to belong to a tenant.

### How to Identify

Check if test user creation includes tenant assignment:

```python
# Missing tenant_id:
user = await crud.create_user(session=async_db, user_create=user_in)
# user.tenant_id is None!
```

### The Fix

Always assign tenant_id when creating test users:

```python
from sqlalchemy import select
from app.models import Tenant, UserRole

# Ensure tenant exists
result = await async_db.execute(select(Tenant).limit(1))
tenant = result.scalar_one_or_none()
if not tenant:
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

# Create user and assign tenant
user_in = UserCreate(email="test@example.com", password="password123")
user = await crud.create_user(session=async_db, user_create=user_in)
user.tenant_id = tenant.id  # Critical!
user.role = UserRole.OWNER  # Set appropriate role
async_db.add(user)
await async_db.commit()
await async_db.refresh(user)
```

### Where to Apply

In **tests/conftest.py**:
- All role-based authentication fixtures
- `async_normal_user_token_headers` fixture

In **test files**:
- Any test that creates users directly

### Complete Fixture Example

```python
@pytest_asyncio.fixture(scope="function")
async def owner_user_token_headers(
    async_client: AsyncClient, async_db: AsyncSession, async_db_session_init
) -> dict[str, str]:
    """Create OWNER role user with tenant and return auth headers."""
    from sqlalchemy import select
    from app.models import Tenant, UserRole

    # 1. Ensure tenant exists
    result = await async_db.execute(select(Tenant).limit(1))
    tenant = result.scalar_one_or_none()
    if not tenant:
        tenant = Tenant()
        async_db.add(tenant)
        await async_db.commit()
        await async_db.refresh(tenant)

    # 2. Create user
    email = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=email, password=password, full_name="Test Owner")
    user = await crud.create_user(session=async_db, user_create=user_in)

    # 3. Assign tenant and role (CRITICAL!)
    user.tenant_id = tenant.id
    user.role = UserRole.OWNER
    async_db.add(user)
    await async_db.commit()
    await async_db.refresh(user)

    # 4. Get auth headers
    return await user_authentication_headers(client=async_client, email=email, password=password)
```

### Verification

```bash
pytest tests/api/test_rbac.py -v
# Should pass without "no tenant association" errors
```

---

## Error 8: Default role is VIEWER, test expects higher permissions

### Error Message

```python
AssertionError: assert 403 == 200
# Test expects success but user only has VIEWER role
```

### When It Occurs

When testing endpoints that require OWNER or MANAGER role, but test user has default VIEWER role.

### Root Cause

When creating users without explicit role assignment, they default to `UserRole.VIEWER` (lowest permission level).

### How to Identify

Test fails with 403 Forbidden when it expects 200 OK. Check what role the endpoint requires:

```python
# Endpoint requires OWNER:
@router.post("/admin/resource")
@require_role(UserRole.OWNER)
async def admin_endpoint(...):
    ...

# But test user has VIEWER (default)
```

### The Fix

Assign appropriate role when creating test users:

```python
# For OWNER-only endpoints:
user.role = UserRole.OWNER
async_db.add(user)
await async_db.commit()

# For MANAGER+ endpoints:
user.role = UserRole.MANAGER
async_db.add(user)
await async_db.commit()
```

### Role Hierarchy

```python
from app.models import UserRole

UserRole.OWNER     # Highest - can access everything
UserRole.MANAGER   # Can manage resources
UserRole.ANALYST   # Can analyze data
UserRole.VIEWER    # Lowest - read-only (DEFAULT)
```

### Where to Apply

In **tests/conftest.py**, create separate fixtures for each role:

```python
@pytest_asyncio.fixture
async def owner_user_token_headers(...) -> dict[str, str]:
    user.role = UserRole.OWNER  # For admin endpoints

@pytest_asyncio.fixture
async def manager_user_token_headers(...) -> dict[str, str]:
    user.role = UserRole.MANAGER  # For management endpoints

@pytest_asyncio.fixture
async def analyst_user_token_headers(...) -> dict[str, str]:
    user.role = UserRole.ANALYST  # For analysis endpoints

@pytest_asyncio.fixture
async def viewer_user_token_headers(...) -> dict[str, str]:
    user.role = UserRole.VIEWER  # For read-only endpoints
```

### RBAC Test Pattern

```python
@pytest.mark.asyncio
async def test_owner_can_access(
    self, async_client: AsyncClient, owner_user_token_headers: dict[str, str]
) -> None:
    """OWNER role should successfully access admin endpoint"""
    response = await async_client.post(
        f"{settings.API_V1_STR}/admin/resource",
        headers=owner_user_token_headers,
    )
    assert response.status_code == 200  # Should pass

@pytest.mark.asyncio
async def test_manager_cannot_access(
    self, async_client: AsyncClient, manager_user_token_headers: dict[str, str]
) -> None:
    """MANAGER role should get 403 Forbidden"""
    response = await async_client.post(
        f"{settings.API_V1_STR}/admin/resource",
        headers=manager_user_token_headers,
    )
    assert response.status_code == 403  # Should pass
```

### Verification

```bash
pytest tests/api/test_admin_rbac.py -v
# All role-based tests should pass
```

---

## Quick Reference: Error → Fix Lookup

| Error | Quick Fix |
|-------|-----------|
| `KeyError: 'access_token'` | Add `Content-Type: application/x-www-form-urlencoded` header |
| `coroutine was never awaited` | Convert utility functions to async, add `await` |
| Database not initialized | Add `async_db_session_init` fixture dependency |
| `'await' outside async function` | Use `@pytest_asyncio.fixture` for fixtures |
| Task got Future different loop | Complete migration (no mixing sync/async tests) |
| Event loop already running | Add session-scoped event loop in conftest.py |
| User has no tenant association | Assign `tenant_id` to test users |
| 403 when expecting 200 | Assign appropriate `UserRole` to test user |

---

## References

- **Migration Guide**: [async-test-migration-guide.md](./async-test-migration-guide.md)
- **Test Patterns**: [async-test-patterns.md](./async-test-patterns.md)
- **Story Documentation**: `.bmad-ephemeral/stories/2-6-4-fix-remaining-rbac-test-failures.md`
- **Fixture Examples**: `backend/tests/conftest.py`
- **Utility Functions**: `backend/tests/utils/user.py`, `backend/tests/utils/utils.py`

---

**Document History**:
- v1.0 (2025-01-17): Initial documentation from Story 2-6-4 error resolutions
