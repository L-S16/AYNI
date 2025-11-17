# Async Test Migration Guide

**Version**: 1.0
**Last Updated**: 2025-01-17
**Story Context**: Story 2-6-4 (Fix Remaining RBAC Test Failures)

## Overview

This guide documents the complete process for migrating FastAPI tests from synchronous `TestClient` to asynchronous `AsyncClient` pattern. This migration is necessary when your application uses async database operations (SQLAlchemy AsyncSession) and async CRUD functions.

## Why Migrate to Async Tests?

### The Problem

When your FastAPI application uses:
- SQLAlchemy `AsyncSession` instead of `Session`
- Async CRUD functions (`async def create_user(...)`)
- Async route handlers (`async def endpoint(...)`)

...but your tests use synchronous `TestClient`, you get errors like:
- `RuntimeError: coroutine 'create_user' was never awaited`
- `Task got Future attached to different loop`
- Event loop conflicts between sync and async code

### The Solution

Migrate to `httpx.AsyncClient` with `pytest-asyncio` to match your application's async architecture.

## Complete Migration Checklist

### Step 1: Update Imports

```python
# Before (sync):
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

# After (async):
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
import pytest
```

### Step 2: Update Test Function Signatures

```python
# Before (sync):
def test_example(self, client: TestClient, db: Session) -> None:
    """Test description"""
    # test code

# After (async):
@pytest.mark.asyncio
async def test_example(self, async_client: AsyncClient, async_db: AsyncSession) -> None:
    """Test description"""
    # test code
```

**Key Changes**:
1. Add `@pytest.mark.asyncio` decorator
2. Change `def test_` → `async def test_`
3. Change `client: TestClient` → `async_client: AsyncClient`
4. Change `db: Session` → `async_db: AsyncSession`

### Step 3: Add `await` to All Async Operations

```python
# Before (sync):
response = client.post("/api/v1/items/", json=data, headers=headers)
user = crud.create_user(session=db, user_create=user_in)
db.commit()
db.refresh(user)

# After (async):
response = await async_client.post("/api/v1/items/", json=data, headers=headers)
user = await crud.create_user(session=async_db, user_create=user_in)
await async_db.commit()
await async_db.refresh(user)
```

**All HTTP Methods Need `await`**:
- `await async_client.get(...)`
- `await async_client.post(...)`
- `await async_client.patch(...)`
- `await async_client.put(...)`
- `await async_client.delete(...)`

**All Database Operations Need `await`**:
- `await async_db.execute(...)`
- `await async_db.commit()`
- `await async_db.refresh(...)`
- `await async_db.rollback()`

**All CRUD Operations Need `await`**:
- `await crud.create_user(...)`
- `await crud.get_user_by_email(...)`
- `await crud.update_user(...)`
- `await crud.delete_user(...)`

### Step 4: Update Fixture References

Make sure your test fixtures are async-compatible:

```python
# Use async fixtures:
async_client: AsyncClient          # Instead of client: TestClient
async_db: AsyncSession              # Instead of db: Session
async_superuser_token_headers       # Instead of superuser_token_headers
owner_user_token_headers            # Role-based auth (already async)
manager_user_token_headers          # Role-based auth (already async)
```

## Real-World Migration Examples

### Example 1: Simple GET Test

```python
# Before (sync):
def test_read_item(
    self, client: TestClient, owner_user_token_headers: dict[str, str]
) -> None:
    """Test reading an item"""
    response = client.get(
        f"{settings.API_V1_STR}/items/123",
        headers=owner_user_token_headers,
    )
    assert response.status_code == 200

# After (async):
@pytest.mark.asyncio
async def test_read_item(
    self, async_client: AsyncClient, owner_user_token_headers: dict[str, str]
) -> None:
    """Test reading an item"""
    response = await async_client.get(
        f"{settings.API_V1_STR}/items/123",
        headers=owner_user_token_headers,
    )
    assert response.status_code == 200
```

### Example 2: POST Test with Database Interaction

```python
# Before (sync):
def test_create_user(self, client: TestClient, db: Session) -> None:
    """Test user creation"""
    user_data = {"email": "test@example.com", "password": "password123"}
    response = client.post(
        f"{settings.API_V1_STR}/users/",
        json=user_data,
    )
    assert response.status_code == 200

    # Verify in database
    user = crud.get_user_by_email(session=db, email=user_data["email"])
    assert user is not None

# After (async):
@pytest.mark.asyncio
async def test_create_user(self, async_client: AsyncClient, async_db: AsyncSession) -> None:
    """Test user creation"""
    user_data = {"email": "test@example.com", "password": "password123"}
    response = await async_client.post(
        f"{settings.API_V1_STR}/users/",
        json=user_data,
    )
    assert response.status_code == 200

    # Verify in database
    user = await crud.get_user_by_email(session=async_db, email=user_data["email"])
    assert user is not None
```

### Example 3: RBAC Test with Role-Based Authentication

```python
# Before (sync):
def test_owner_can_access_resource(
    self, client: TestClient, owner_user_token_headers: dict[str, str]
) -> None:
    """OWNER role should successfully access resource"""
    response = client.get(
        f"{settings.API_V1_STR}/admin/resource",
        headers=owner_user_token_headers,
    )
    assert response.status_code == 200

# After (async):
@pytest.mark.asyncio
async def test_owner_can_access_resource(
    self, async_client: AsyncClient, owner_user_token_headers: dict[str, str]
) -> None:
    """OWNER role should successfully access resource"""
    response = await async_client.get(
        f"{settings.API_V1_STR}/admin/resource",
        headers=owner_user_token_headers,
    )
    assert response.status_code == 200
```

### Example 4: Test with Test Data Setup

```python
# Before (sync):
def test_update_item(
    self, client: TestClient, db: Session, owner_user_token_headers: dict[str, str]
) -> None:
    """Test item update"""
    # Create test item
    item_in = ItemCreate(title="Original", description="Original description")
    item = crud.create_item(session=db, item_create=item_in, owner_id=1)
    db.commit()
    db.refresh(item)

    # Update item
    update_data = {"title": "Updated"}
    response = client.patch(
        f"{settings.API_V1_STR}/items/{item.id}",
        headers=owner_user_token_headers,
        json=update_data,
    )
    assert response.status_code == 200

# After (async):
@pytest.mark.asyncio
async def test_update_item(
    self, async_client: AsyncClient, async_db: AsyncSession, owner_user_token_headers: dict[str, str]
) -> None:
    """Test item update"""
    # Create test item
    item_in = ItemCreate(title="Original", description="Original description")
    item = await crud.create_item(session=async_db, item_create=item_in, owner_id=1)
    await async_db.commit()
    await async_db.refresh(item)

    # Update item
    update_data = {"title": "Updated"}
    response = await async_client.patch(
        f"{settings.API_V1_STR}/items/{item.id}",
        headers=owner_user_token_headers,
        json=update_data,
    )
    assert response.status_code == 200
```

## Fixture Handling (Special Cases)

### Converting Regular Fixtures

Fixtures need special handling - use `@pytest_asyncio.fixture`:

```python
# Before (sync):
@pytest.fixture
def sample_user(db: Session) -> User:
    """Create a sample user"""
    user_in = UserCreate(email="sample@example.com", password="password")
    user = crud.create_user(session=db, user_create=user_in)
    return user

# After (async):
@pytest_asyncio.fixture
async def sample_user(async_db: AsyncSession) -> User:
    """Create a sample user"""
    user_in = UserCreate(email="sample@example.com", password="password")
    user = await crud.create_user(session=async_db, user_create=user_in)
    return user
```

**Key Differences**:
- Use `@pytest_asyncio.fixture` instead of `@pytest.mark.asyncio`
- Still make function `async def`
- Still add `await` to async operations
- Change parameter types to async versions

## Test Utility Functions

If your tests use utility functions from `tests/utils/`, those need async conversion too:

```python
# tests/utils/user.py - Before (sync):
def create_random_user(db: Session) -> User:
    email = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=email, password=password)
    user = crud.create_user(session=db, user_create=user_in)
    return user

# tests/utils/user.py - After (async):
async def create_random_user(db: AsyncSession) -> User:
    email = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=email, password=password)
    user = await crud.create_user(session=db, user_create=user_in)
    return user
```

See [test-utility-functions.md](./test-utility-functions.md) for complete utility function documentation.

## Common Patterns and Best Practices

### 1. Authentication Headers

Always use the async authentication fixtures:

```python
@pytest.mark.asyncio
async def test_protected_endpoint(
    self, async_client: AsyncClient, owner_user_token_headers: dict[str, str]
) -> None:
    """Test with authenticated user"""
    response = await async_client.get(
        f"{settings.API_V1_STR}/protected",
        headers=owner_user_token_headers,
    )
    assert response.status_code == 200
```

### 2. Form Data Requests (Login)

Login endpoints use form data, not JSON. **Critical**: Must include Content-Type header:

```python
@pytest.mark.asyncio
async def test_login(self, async_client: AsyncClient) -> None:
    """Test user login"""
    login_data = {
        "username": "user@example.com",
        "password": "password123",
    }
    response = await async_client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data=login_data,  # Note: data, not json
        headers={"Content-Type": "application/x-www-form-urlencoded"},  # Critical!
    )
    assert response.status_code == 200
```

### 3. Test Data Cleanup

Use async database operations for cleanup:

```python
@pytest.mark.asyncio
async def test_with_cleanup(self, async_client: AsyncClient, async_db: AsyncSession) -> None:
    """Test with cleanup"""
    # Create test data
    user = await crud.create_user(session=async_db, user_create=user_in)
    await async_db.commit()

    # Run test
    response = await async_client.get(f"/users/{user.id}")

    # Cleanup
    await crud.delete_user(session=async_db, user_id=user.id)
    await async_db.commit()
```

### 4. SQLAlchemy Query Execution

When executing raw SQL queries:

```python
@pytest.mark.asyncio
async def test_with_query(self, async_db: AsyncSession) -> None:
    """Test with database query"""
    from sqlalchemy import select
    from app.models import User

    # Execute query
    result = await async_db.execute(select(User).where(User.email == "test@example.com"))
    user = result.scalar_one_or_none()
    assert user is not None
```

## Migration Workflow

### Step-by-Step Process

1. **Choose a test file** to migrate (start with simpler files first)

2. **Update imports** at the top of the file

3. **Convert test functions** one class at a time:
   - Add `@pytest.mark.asyncio`
   - Change to `async def`
   - Update parameter types
   - Add `await` to all async calls

4. **Run the tests** to verify:
   ```bash
   pytest tests/api/test_filename.py -v
   ```

5. **Fix any errors** (see [common-errors-and-fixes.md](./common-errors-and-fixes.md))

6. **Verify 100% pass rate** for the file

7. **Move to next file**

### Recommended Migration Order

Based on Story 2-6-4 experience:

1. **First**: Test utility functions (`tests/utils/user.py`, `tests/utils/utils.py`)
   - These are critical infrastructure used by all tests
   - Migrating these first prevents cascading errors

2. **Second**: Simple endpoint tests
   - `test_login.py` (7 tests)
   - `test_monitoring.py` (monitoring/health endpoints)

3. **Third**: Core feature tests
   - `test_users.py` (25 tests)
   - `test_items.py`

4. **Fourth**: Complex tests
   - `test_rbac.py` (11 tests)
   - `test_email_verification.py` (17 tests)
   - RBAC test files (`test_admin_rbac.py`, `test_items_rbac.py`, etc.)

5. **Last**: Edge cases and integration tests
   - `test_auth.py` (refresh token, password reset)
   - `test_private.py`

## Validation Checklist

After migration, verify:

- [ ] All tests have `@pytest.mark.asyncio` decorator
- [ ] All test functions are `async def`
- [ ] All HTTP client calls have `await`
- [ ] All database operations have `await`
- [ ] All CRUD operations have `await`
- [ ] All fixtures use async versions (`async_client`, `async_db`)
- [ ] Form data requests include Content-Type header
- [ ] Test file runs at 100% pass rate individually
- [ ] No "coroutine was never awaited" warnings

## Success Metrics (from Story 2-6-4)

**Files Successfully Migrated**:
- `test_email_verification.py`: 17 tests ✅
- `test_rbac.py`: 11 tests ✅
- `test_users.py`: 25 tests ✅
- `test_login.py`: 7 tests ✅
- `test_admin_rbac.py`: 13/15 tests ✅

**Total**: 60+ tests migrated and passing

## Troubleshooting

See [common-errors-and-fixes.md](./common-errors-and-fixes.md) for detailed error solutions.

**Quick Checklist** when tests fail:
1. Did you add `await` to all async operations?
2. Are you using async fixtures (`async_client`, `async_db`)?
3. Did you add Content-Type header to form data requests?
4. Are test utility functions also converted to async?
5. Did you add `@pytest.mark.asyncio` decorator?

## References

- **Story Documentation**: `.bmad-ephemeral/stories/2-6-4-fix-remaining-rbac-test-failures.md`
- **Fixture Configuration**: `backend/tests/conftest.py`
- **Example Async Tests**: `backend/tests/api/routes/test_users.py`
- **Test Utilities**: `backend/tests/utils/user.py`
- **pytest-asyncio docs**: https://pytest-asyncio.readthedocs.io/
- **FastAPI Async Testing**: https://fastapi.tiangolo.com/advanced/async-tests/
- **httpx AsyncClient**: https://www.python-httpx.org/async/

---

**Document History**:
- v1.0 (2025-01-17): Initial documentation from Story 2-6-4 learnings
