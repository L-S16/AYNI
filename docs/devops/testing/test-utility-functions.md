# Test Utility Functions Reference

**Version**: 1.0
**Last Updated**: 2025-01-17
**Story Context**: Story 2-6-4 (Fix Remaining RBAC Test Failures)

## Overview

This document provides comprehensive documentation for test utility functions in `tests/utils/`. These utilities are critical infrastructure used across all test files for user creation, authentication, and test data generation.

---

## Module: tests/utils/utils.py

### random_lower_string()

**Purpose**: Generate random lowercase string for test data

**Signature**:
```python
def random_lower_string() -> str
```

**Returns**: 32-character lowercase string

**Example**:
```python
from tests.utils.utils import random_lower_string

password = random_lower_string()
# Returns: "abcdefghijklmnopqrstuvwxyzabcdef"
```

**Usage**:
- Generate random passwords for test users
- Create unique identifiers
- Generate random text content

**Note**: This function is synchronous (no `await` needed)

---

### random_email()

**Purpose**: Generate unique email address for test users

**Signature**:
```python
def random_email() -> str
```

**Returns**: Randomly generated email in format: `{random}@{random}.com`

**Example**:
```python
from tests.utils.utils import random_email

email = random_email()
# Returns: "xkcdpqrs@mnopabcd.com"
```

**Usage**:
- Create unique test users without email collisions
- Test email validation
- Generate test data

**Why Important**: Using random emails prevents test failures due to duplicate email constraints

**Note**: This function is synchronous (no `await` needed)

---

### get_superuser_token_headers() [ASYNC]

**Purpose**: Get authentication headers for superuser account

**Signature**:
```python
async def get_superuser_token_headers(client: AsyncClient) -> dict[str, str]
```

**Parameters**:
- `client`: AsyncClient - The async HTTP client for making requests

**Returns**: Dictionary with Authorization header containing JWT token

**Example**:
```python
from tests.utils.utils import get_superuser_token_headers

@pytest.mark.asyncio
async def test_with_superuser(async_client: AsyncClient):
    headers = await get_superuser_token_headers(client=async_client)
    # Returns: {"Authorization": "Bearer eyJ0eXAiOiJKV1Q..."}

    response = await async_client.get(
        f"{settings.API_V1_STR}/users/",
        headers=headers,
    )
    assert response.status_code == 200
```

**Implementation Details**:
```python
async def get_superuser_token_headers(client: AsyncClient) -> dict[str, str]:
    """Get authentication headers for superuser (async)."""
    # Uses manually created test user (brownbullforest@gmail.com)
    # This bypasses async/sync fixture initialization issues
    login_data = {
        "username": "brownbullforest@gmail.com",
        "password": "password.123",
    }
    r = await client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data=login_data,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    tokens = r.json()
    a_token = tokens["access_token"]
    headers = {"Authorization": f"Bearer {a_token}"}
    return headers
```

**Critical Notes**:
- ✅ **Must use `await`** when calling this function
- ✅ **Content-Type header required** for form data login
- ✅ Uses hardcoded superuser credentials (not fixture-based)
- ✅ Superuser has ALL permissions (bypasses RBAC)

**When to Use**:
- Testing admin-only endpoints
- Testing system-level operations
- When you need maximum permissions
- Bypassing tenant isolation for system tests

**When NOT to Use**:
- Testing RBAC (use role-based fixtures instead)
- Testing tenant isolation (use regular user fixtures)
- Testing user-level permissions

---

## Module: tests/utils/user.py

### user_authentication_headers() [ASYNC]

**Purpose**: Authenticate a user and return JWT token headers

**Signature**:
```python
async def user_authentication_headers(
    *, client: AsyncClient, email: str, password: str
) -> dict[str, str]
```

**Parameters**:
- `client`: AsyncClient - The async HTTP client
- `email`: str - User's email address
- `password`: str - User's password

**Returns**: Dictionary with Authorization header

**Example**:
```python
from tests.utils.user import user_authentication_headers

@pytest.mark.asyncio
async def test_custom_user_auth(async_client: AsyncClient, async_db: AsyncSession):
    # Create user
    user_in = UserCreate(email="test@example.com", password="password123")
    user = await crud.create_user(session=async_db, user_create=user_in)
    await async_db.commit()

    # Get auth headers
    headers = await user_authentication_headers(
        client=async_client,
        email="test@example.com",
        password="password123",
    )

    # Use headers
    response = await async_client.get(
        f"{settings.API_V1_STR}/users/me",
        headers=headers,
    )
    assert response.status_code == 200
```

**Implementation Details**:
```python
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

**Critical Notes**:
- ✅ **Must use `await`** when calling
- ✅ **Content-Type header required**
- ✅ User must exist before calling
- ✅ Password must match the user's actual password

**Common Errors**:
- `KeyError: 'access_token'` - Wrong password or user doesn't exist
- `RuntimeError: coroutine was never awaited` - Forgot `await`

**When to Use**:
- Getting auth headers for custom test users
- Testing login flow with specific credentials
- Authenticating users created in test setup

---

### create_random_user() [ASYNC]

**Purpose**: Create a random test user in the database

**Signature**:
```python
async def create_random_user(db: AsyncSession) -> User
```

**Parameters**:
- `db`: AsyncSession - Async database session

**Returns**: User object (SQLAlchemy model)

**Example**:
```python
from tests.utils.user import create_random_user

@pytest.mark.asyncio
async def test_with_random_user(async_db: AsyncSession):
    user = await create_random_user(db=async_db)
    # User is created in database with random email/password

    assert user.id is not None
    assert user.email is not None
    assert "@" in user.email
```

**Implementation Details**:
```python
async def create_random_user(db: AsyncSession) -> User:
    """Create a random user for testing (async)."""
    email = random_email()
    password = random_lower_string()
    user_in = UserCreate(email=email, password=password)
    user = await crud.create_user(session=db, user_create=user_in)
    return user
```

**Critical Notes**:
- ✅ **Must use `await`** when calling
- ✅ User is created but **not committed** to database
- ⚠️ User has **no tenant_id** assigned
- ⚠️ User has **default VIEWER role**
- ⚠️ Password is random and unknown (cannot login without modification)

**Important**: For RBAC tests, you must:
1. Assign tenant_id
2. Assign appropriate role
3. Commit the changes
4. Remember the password if you need to login

**Complete RBAC Example**:
```python
from tests.utils.user import create_random_user
from app.models import UserRole, Tenant
from sqlalchemy import select

@pytest.mark.asyncio
async def test_with_rbac_user(async_db: AsyncSession):
    # Create user
    user = await create_random_user(db=async_db)

    # Get tenant
    result = await async_db.execute(select(Tenant).limit(1))
    tenant = result.scalar_one()

    # Assign tenant and role
    user.tenant_id = tenant.id
    user.role = UserRole.OWNER
    async_db.add(user)
    await async_db.commit()
    await async_db.refresh(user)

    # Now user can be used in RBAC tests
    assert user.tenant_id is not None
    assert user.role == UserRole.OWNER
```

**When to Use**:
- Quickly creating test users for database tests
- Populating test data
- Testing user relationships

**When NOT to Use**:
- RBAC tests (use role-based fixtures instead)
- Authentication tests (password is unknown)
- Tenant isolation tests (no tenant assigned)

---

### authentication_token_from_email() [ASYNC]

**Purpose**: Get or create user by email and return auth headers

**Signature**:
```python
async def authentication_token_from_email(
    *, client: AsyncClient, email: str, db: AsyncSession
) -> dict[str, str]
```

**Parameters**:
- `client`: AsyncClient - The async HTTP client
- `email`: str - User's email address
- `db`: AsyncSession - Async database session

**Returns**: Dictionary with Authorization header

**Behavior**:
- If user with email exists → Updates password and returns auth headers
- If user doesn't exist → Creates user and returns auth headers

**Example**:
```python
from tests.utils.user import authentication_token_from_email

@pytest.mark.asyncio
async def test_with_email_auth(async_client: AsyncClient, async_db: AsyncSession):
    # User may or may not exist - function handles both cases
    headers = await authentication_token_from_email(
        client=async_client,
        email="specific@example.com",
        db=async_db,
    )

    response = await async_client.get(
        f"{settings.API_V1_STR}/users/me",
        headers=headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "specific@example.com"
```

**Implementation Details**:
```python
async def authentication_token_from_email(
    *, client: AsyncClient, email: str, db: AsyncSession
) -> dict[str, str]:
    """
    Return a valid token for the user with given email (async).

    If the user doesn't exist it is created first.
    """
    password = random_lower_string()
    user = await crud.get_user_by_email(session=db, email=email)
    if not user:
        user_in_create = UserCreate(email=email, password=password)
        user = await crud.create_user(session=db, user_create=user_in_create)
    else:
        user_in_update = UserUpdate(password=password)
        if not user.id:
            raise Exception("User id not set")
        user = await crud.update_user(session=db, db_user=user, user_in=user_in_update)

    return await user_authentication_headers(client=client, email=email, password=password)
```

**Critical Notes**:
- ✅ **Must use `await`** when calling
- ✅ Creates user if doesn't exist
- ✅ **Updates password** if user exists
- ⚠️ Password is random and changes on each call
- ⚠️ User changes are **not committed** to database
- ⚠️ No tenant or role assignment

**Warning**: If user exists, this function **resets their password**. Use with caution.

**When to Use**:
- Tests that need a specific email but don't care about other user attributes
- Idempotent test setup (can run multiple times)
- Quick user creation without fixture complexity

**When NOT to Use**:
- When you need to know the password
- RBAC tests (no role assignment)
- When password persistence matters

---

## Usage Patterns

### Pattern 1: Quick Superuser Auth

```python
@pytest.mark.asyncio
async def test_admin_endpoint(async_client: AsyncClient):
    """Test using superuser authentication"""
    from tests.utils.utils import get_superuser_token_headers

    headers = await get_superuser_token_headers(client=async_client)

    response = await async_client.get(
        f"{settings.API_V1_STR}/admin/users",
        headers=headers,
    )
    assert response.status_code == 200
```

### Pattern 2: Custom User with Authentication

```python
@pytest.mark.asyncio
async def test_custom_user(async_client: AsyncClient, async_db: AsyncSession):
    """Test with custom user attributes"""
    from tests.utils.user import user_authentication_headers
    from tests.utils.utils import random_email, random_lower_string

    # Create custom user
    email = random_email()
    password = random_lower_string()
    user_in = UserCreate(
        email=email,
        password=password,
        full_name="Custom User",
        is_verified=True,
    )
    user = await crud.create_user(session=async_db, user_create=user_in)
    await async_db.commit()

    # Get auth headers
    headers = await user_authentication_headers(
        client=async_client,
        email=email,
        password=password,
    )

    # Use in test
    response = await async_client.get(
        f"{settings.API_V1_STR}/users/me",
        headers=headers,
    )
    assert response.status_code == 200
```

### Pattern 3: RBAC User Creation

```python
@pytest.mark.asyncio
async def test_owner_permissions(async_client: AsyncClient, async_db: AsyncSession):
    """Test with OWNER role user"""
    from tests.utils.user import create_random_user, user_authentication_headers
    from tests.utils.utils import random_lower_string
    from sqlalchemy import select
    from app.models import Tenant, UserRole

    # Get tenant
    result = await async_db.execute(select(Tenant).limit(1))
    tenant = result.scalar_one()

    # Create user
    user = await create_random_user(db=async_db)
    password = random_lower_string()

    # Configure for RBAC
    user.tenant_id = tenant.id
    user.role = UserRole.OWNER
    user.hashed_password = get_password_hash(password)  # Set known password
    async_db.add(user)
    await async_db.commit()
    await async_db.refresh(user)

    # Get auth headers
    headers = await user_authentication_headers(
        client=async_client,
        email=user.email,
        password=password,
    )

    # Test OWNER access
    response = await async_client.post(
        f"{settings.API_V1_STR}/admin/resource",
        headers=headers,
    )
    assert response.status_code == 200
```

### Pattern 4: Bulk User Creation

```python
@pytest.mark.asyncio
async def test_with_multiple_users(async_db: AsyncSession):
    """Test with multiple random users"""
    from tests.utils.user import create_random_user

    users = []
    for i in range(10):
        user = await create_random_user(db=async_db)
        users.append(user)

    await async_db.commit()

    assert len(users) == 10
    # All users have unique emails
    emails = [u.email for u in users]
    assert len(set(emails)) == 10
```

---

## Migration Notes

### Changes from Sync to Async

All utility functions were migrated from synchronous to asynchronous in Story 2-6-4:

**Before (Sync)**:
```python
def user_authentication_headers(
    *, client: TestClient, email: str, password: str
) -> dict[str, str]:
    r = client.post(...)  # No await
    return headers
```

**After (Async)**:
```python
async def user_authentication_headers(
    *, client: AsyncClient, email: str, password: str
) -> dict[str, str]:
    r = await client.post(...)  # Added await
    return headers
```

**Key Changes**:
1. ✅ All functions now `async def`
2. ✅ `TestClient` → `AsyncClient`
3. ✅ `Session` → `AsyncSession`
4. ✅ All CRUD calls now have `await`
5. ✅ All HTTP client calls now have `await`
6. ✅ Content-Type headers added to login requests

---

## Common Errors

### Error: KeyError: 'access_token'

**Cause**: Login request returned 400 instead of 200

**Solutions**:
1. Check Content-Type header is included
2. Verify user credentials are correct
3. Ensure database is initialized

**Example**:
```python
# Wrong:
r = await client.post(..., data=login_data)

# Right:
r = await client.post(
    ...,
    data=login_data,
    headers={"Content-Type": "application/x-www-form-urlencoded"},
)
```

### Error: RuntimeError: coroutine was never awaited

**Cause**: Forgot `await` when calling async utility function

**Solution**: Add `await`:
```python
# Wrong:
headers = user_authentication_headers(...)

# Right:
headers = await user_authentication_headers(...)
```

### Error: User has no tenant association

**Cause**: Using `create_random_user()` without assigning tenant_id

**Solution**: Assign tenant before using in RBAC tests:
```python
user = await create_random_user(db=async_db)
user.tenant_id = tenant.id
user.role = UserRole.OWNER
async_db.add(user)
await async_db.commit()
```

---

## Best Practices

### ✅ Do:

1. **Always use `await`** with async utility functions
2. **Use fixtures** for authentication in most tests
3. **Use `random_email()`** to avoid email collisions
4. **Assign tenant_id** when testing RBAC
5. **Commit database changes** after creating users
6. **Include Content-Type header** for login requests

### ❌ Don't:

1. **Don't forget `await`** on async functions
2. **Don't hardcode emails** (use `random_email()`)
3. **Don't skip tenant assignment** for RBAC tests
4. **Don't assume password** from `create_random_user()`
5. **Don't reuse utility functions** for production code
6. **Don't forget to cleanup** test users

---

## References

- **Source Files**:
  - `backend/tests/utils/utils.py`
  - `backend/tests/utils/user.py`

- **Related Documentation**:
  - [async-test-migration-guide.md](./async-test-migration-guide.md)
  - [common-errors-and-fixes.md](./common-errors-and-fixes.md)
  - [async-test-patterns.md](./async-test-patterns.md)

- **Example Usage**:
  - `backend/tests/api/routes/test_users.py`
  - `backend/tests/api/test_rbac.py`
  - `backend/tests/conftest.py`

---

**Document History**:
- v1.0 (2025-01-17): Initial documentation from Story 2-6-4 async migration
