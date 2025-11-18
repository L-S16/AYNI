# Testing Quick Reference - MasMeCrece

**One-page cheatsheet for developers**
**Full guide:** [TESTING_STRATEGY.md](TESTING_STRATEGY.md)

---

## Async Test Template

```python
import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

@pytest.mark.asyncio
async def test_example(async_client: AsyncClient, async_db: AsyncSession):
    """Test description following naming convention"""
    # Arrange - Create test data
    user = User(email=f"test_{uuid.uuid4()}@example.com")  # ✅ Unique email
    async_db.add(user)
    await async_db.commit()  # ✅ MUST await

    # Act - Perform action
    response = await async_client.get(f"/api/v1/users/{user.id}")

    # Assert - Verify results
    assert response.status_code == 200
    assert response.json()["email"] == user.email
```

---

## Common Fixtures

```python
# Database session (function-scoped)
async def test_database(async_db: AsyncSession):
    await async_db.commit()

# HTTP client (function-scoped)
async def test_api(async_client: AsyncClient):
    response = await async_client.get("/health")

# Authenticated user (factory pattern)
async def test_rbac(create_test_user_with_role):
    user, headers = await create_test_user_with_role(UserRole.OWNER)
    response = await async_client.get("/api/v1/users/me", headers=headers)
```

---

## Quick Fixes

| Problem | Solution |
|---------|----------|
| `coroutine was never awaited` | Add `await` before async operation |
| `Task got Future attached to different loop` | Session-scoped `event_loop` fixture exists in conftest.py |
| `duplicate key value` | Use `uuid.uuid4()` for unique emails |
| `async_generator can't be used in await` | Use `@pytest_asyncio.fixture` not `@pytest.fixture` |
| Individual tests pass, suite fails | Use unique test data, run full suite before review |

---

## Async vs Sync Tests

**Use ASYNC for:**

- ✅ Database operations (`AsyncSession`)
- ✅ API endpoints (`AsyncClient`)
- ✅ External API calls (OAuth, HTTP)

```python
@pytest.mark.asyncio
async def test_database(async_db: AsyncSession):
    await async_db.commit()
```

**Use SYNC for:**

- ✅ Pure functions (no I/O)
- ✅ Utility classes
- ✅ Enum validation

```python
def test_password_hash():
    hashed = get_password_hash("password123")
    assert verify_password("password123", hashed)
```

---

## Test Naming

```python
# ✅ GOOD
def test_create_user_with_valid_email()
def test_owner_can_delete_users()
def test_login_with_invalid_credentials_returns_401()

# ❌ BAD
def test_user()  # Too vague
def test_1()     # Meaningless
def create_user()  # Missing test_ prefix
```

---

## RBAC Test Pattern

```python
@pytest.mark.asyncio
async def test_owner_can_delete_user(async_client, create_test_user_with_role):
    """Test OWNER role has delete permission"""
    owner, owner_headers = await create_test_user_with_role(UserRole.OWNER)
    viewer, _ = await create_test_user_with_role(UserRole.VIEWER)

    response = await async_client.delete(
        f"/api/v1/users/{viewer.id}",
        headers=owner_headers
    )

    assert response.status_code == 200  # ✅ Allowed

@pytest.mark.asyncio
async def test_analyst_cannot_delete_user(async_client, create_test_user_with_role):
    """Test ANALYST role lacks delete permission"""
    analyst, analyst_headers = await create_test_user_with_role(UserRole.ANALYST)
    viewer, _ = await create_test_user_with_role(UserRole.VIEWER)

    response = await async_client.delete(
        f"/api/v1/users/{viewer.id}",
        headers=analyst_headers
    )

    assert response.status_code == 403  # ❌ Forbidden
    assert "permission" in response.json()["detail"].lower()
```

---

## Pre-Review Checklist

**Before submitting code for review:**

- [ ] Full test suite passes (`pytest backend/tests/`)
- [ ] CI pipeline passes (GitHub Actions green)
- [ ] Test coverage ≥70% (backend + frontend)
- [ ] No console errors/warnings
- [ ] Code formatted (Black for Python)
- [ ] No hardcoded secrets
- [ ] Async fixtures use `@pytest_asyncio.fixture`
- [ ] Test data uses unique identifiers (UUID)
- [ ] E2E tests pass (if applicable)

---

## Production Testing Rules

### ✅ ALLOWED in Production

- Health checks
- Login with `brownbullforest@gmail.com`
- Dashboard load
- Single CRUD operation

### ❌ FORBIDDEN in Production

- Email flows (consumes SendGrid quota)
- Load testing (exceeds Railway limits)
- RBAC comprehensive tests (too many operations)
- Database cleanup scripts (too risky)
- Mass data creation (storage costs)

**Rule:** Test EVERYTHING locally, validate CRITICAL PATHS in production.

---

## Cleanup Scripts (LOCAL ONLY)

```bash
# Dry run (shows what would be deleted)
python scripts/cleanup_all_test_data.py --dry-run

# Actual deletion (local environment only)
python scripts/cleanup_all_test_data.py

# ⚠️ NEVER run cleanup scripts in production
```

**Pattern-based deletion:**
- Deletes: `*@example.com`, `test*@*`, `demo*@*`
- Preserves: `brownbullforest@gmail.com` (production test user)

---

## Run Tests

```bash
# All tests
pytest backend/tests/

# Specific file
pytest backend/tests/api/test_auth.py

# Specific test
pytest backend/tests/api/test_auth.py::test_login_with_valid_credentials

# With coverage
pytest --cov=app --cov-report=term-missing backend/tests/

# Verbose output
pytest -v backend/tests/

# Stop on first failure
pytest -x backend/tests/
```

---

## Factory Fixture Pattern

```python
# Create fixture (conftest.py)
@pytest_asyncio.fixture
async def create_test_user_with_role(async_db: AsyncSession):
    """Factory to create users with specific roles"""
    async def _create_user(role: UserRole, email: str | None = None):
        tenant = Tenant()
        async_db.add(tenant)
        await async_db.flush()

        email = email or f"{role.value}_{uuid.uuid4()}@example.com"
        user = User(
            email=email,
            hashed_password="test_hash",
            tenant_id=tenant.id,
            role=role,
            is_verified=True,
            is_active=True,
        )
        async_db.add(user)
        await async_db.commit()
        await async_db.refresh(user)

        access_token = create_access_token(
            subject=str(user.id),
            tenant_id=user.tenant_id,
            role=user.role.value,
            email=user.email,
        )
        headers = {"Authorization": f"Bearer {access_token}"}

        return user, headers

    return _create_user

# Use fixture (test file)
async def test_example(create_test_user_with_role):
    owner, owner_headers = await create_test_user_with_role(UserRole.OWNER)
    manager, manager_headers = await create_test_user_with_role(UserRole.MANAGER)
```

---

## Test Organization

```
backend/tests/
├── conftest.py              # Global fixtures
├── api/
│   ├── test_auth.py        # Authentication
│   ├── test_rbac.py        # RBAC permissions
│   └── routes/
│       ├── test_users.py   # User endpoints
│       └── test_items.py   # Item endpoints
├── core/
│   ├── test_config.py      # Configuration
│   └── test_redis.py       # Redis
├── crud/
│   └── test_user.py        # Database operations
└── security/
    ├── test_rbac_audit.py  # RBAC audits
    └── test_tenant_isolation.py
```

---

## Parametrized Tests (Reduce Duplication)

```python
@pytest.mark.asyncio
@pytest.mark.parametrize("role,expected_status", [
    (UserRole.OWNER, 200),    # Can delete
    (UserRole.MANAGER, 200),  # Can delete
    (UserRole.ANALYST, 403),  # Cannot delete
    (UserRole.VIEWER, 403),   # Cannot delete
])
async def test_delete_user_by_role(
    async_client,
    create_test_user_with_role,
    role: UserRole,
    expected_status: int
):
    """Test user deletion permission by role"""
    actor, headers = await create_test_user_with_role(role)
    target, _ = await create_test_user_with_role(UserRole.VIEWER)

    response = await async_client.delete(
        f"/api/v1/users/{target.id}",
        headers=headers
    )

    assert response.status_code == expected_status
```

---

## Testing Error Responses

```python
@pytest.mark.asyncio
async def test_login_with_invalid_password(async_client):
    """Test login with wrong password returns 401"""
    response = await async_client.post(
        "/api/v1/login/access-token",
        data={"username": "user@example.com", "password": "wrongpassword"},
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )

    assert response.status_code == 401
    data = response.json()
    assert "detail" in data
    assert "incorrect" in data["detail"].lower()

@pytest.mark.asyncio
async def test_access_protected_without_token(async_client):
    """Test accessing protected endpoint without auth returns 401"""
    response = await async_client.get("/api/v1/users/me")
    assert response.status_code == 401
```

---

## Key Reminders

1. **ALWAYS await async operations** (`await async_db.commit()`)
2. **Use unique test data** (`uuid.uuid4()` for emails)
3. **Run full test suite before review** (not just individual tests)
4. **Test locally first** (production = smoke tests only)
5. **Use async fixtures** (`@pytest_asyncio.fixture`)
6. **Clean up test data** (use cleanup scripts locally)
7. **Check CI is green** (before requesting code review)
8. **E2E tests for critical workflows** (write alongside features)

---

**Full Documentation:** [TESTING_STRATEGY.md](TESTING_STRATEGY.md)
**RBAC Examples:** [backend/tests/api/test_rbac.py](backend/tests/api/test_rbac.py)
**Global Fixtures:** [backend/tests/conftest.py](backend/tests/conftest.py)
