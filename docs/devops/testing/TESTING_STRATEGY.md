# Testing Strategy - MasMeCrece

**Author:** Dana (QA Engineer) + Charlie (Senior Dev)
**Date:** 2025-11-18
**Version:** 1.0
**Epic 2 Retrospective:** Action Items #2 and #7

---

## Executive Summary

This document defines the comprehensive testing strategy for MasMeCrece, covering production testing constraints, async testing patterns, and best practices for local and remote testing environments. It serves as the authoritative guide for developers and QA engineers when writing and executing tests.

**Key Principles:**

- **Two-environment strategy:** Local (comprehensive) vs Production (smoke tests only)
- **Production constraints:** Document limits before testing, not during
- **Async-first testing:** Use `pytest-asyncio` for all database and API operations
- **Test isolation:** Each test must be independent and reproducible
- **Cleanup scripts:** Pattern-based deletion for local testing, no cleanup in production
- **Priority-based testing:** Use the [Testing Priority Matrix](./TESTING_PRIORITY_MATRIX.md) to focus on what matters most

---

## Table of Contents

1. [Testing Environments](#testing-environments)
2. [Production Testing Constraints](#production-testing-constraints)
3. [Async Testing Patterns](#async-testing-patterns)
4. [Test Organization](#test-organization)
5. [Database Testing Strategy](#database-testing-strategy)
6. [API Testing Patterns](#api-testing-patterns)
7. [RBAC Testing Strategy](#rbac-testing-strategy)
8. [E2E Testing Guidelines](#e2e-testing-guidelines)
9. [Pre-Review Checklist](#pre-review-checklist)
10. [Common Pitfalls and Solutions](#common-pitfalls-and-solutions)

---

## Testing Environments

### LOCAL ENVIRONMENT

**Purpose:** Comprehensive testing with full control

**Capabilities:**

- Full database access (read/write/delete)
- Unlimited email sending (console provider, no API costs)
- Load testing and performance testing
- Database cleanup scripts (pattern-based deletion)
- Fast iteration cycles
- Redis flush before each test

**Test Types:**

- Unit tests (all backend functions, utilities, models)
- Integration tests (API endpoints, database operations)
- RBAC tests (role permission matrix, 15+ test cases)
- Email flow tests (verification, password reset)
- Load tests (concurrent users, rate limiting)
- Security tests (tenant isolation, JWT validation)

**Infrastructure:**

- PostgreSQL (Docker container)
- Redis (Docker container)
- FastAPI backend (uvicorn local server)
- React frontend (Vite dev server)

**Cleanup Scripts:**

- `scripts/cleanup_all_test_data.py` - Pattern-based deletion (includes Epic 4 tables: transactions, uploads, mapping_templates, aggregates)
- `scripts/cleanup_test_data.py` - Test suite cleanup
- `scripts/cleanup_keep_only_production.py` - Preserve production user only

**Best Practice:** Test EVERYTHING locally before pushing to production.

---

### PRODUCTION/REMOTE ENVIRONMENT

**Purpose:** Smoke tests to validate critical paths

**Infrastructure:**

- Backend: Railway (Pro plan)
- Frontend: Render
- PostgreSQL: Railway-managed
- Redis: Railway-managed
- Email: SendGrid (production quota limits)

**Capabilities (Limited):**

- Read operations (health checks, login validation)
- Single test user operations (brownbullforest@gmail.com)
- Critical path validation (registration, login, basic CRUD)
- Production smoke tests (7-8 key scenarios)

**Constraints (CRITICAL):**

- **NO cleanup scripts** (production safety - never delete data programmatically)
- **NO load testing** (Railway Pro limits - expensive operations)
- **NO mass email sending** (SendGrid quotas - costs money)
- **NO extensive CRUD** (database cost per operation)
- **Single test user ONLY** (brownbullforest@gmail.com)
- **NO database pollution** (manual cleanup required, not automated)

**Test Types (Smoke Tests ONLY):**

- ✅ Health check (backend + database connectivity)
- ✅ User login (authentication flow)
- ✅ Dashboard load (frontend rendering)
- ✅ Basic API response (single endpoint validation)
- ❌ Email verification flow (requires SendGrid quota)
- ❌ Password reset flow (requires email sending)
- ❌ RBAC comprehensive tests (too many database operations)
- ❌ Load tests (violates Railway limits)

**Best Practice:** Production is for validation, NOT comprehensive testing.

---

## Production Testing Constraints

### Railway Pro Plan Limits

**Database Operations:**

- Connection pool limit: 20 concurrent connections
- Query timeout: 30 seconds (long-running queries fail)
- Storage: Charged per GB (avoid creating excessive test data)
- CPU: Shared resources (intensive operations = higher costs)

**Impact on Testing:**

- ❌ Load tests with 100+ concurrent users (exceeds connection pool)
- ❌ Batch operations (creating 1000 test records)
- ❌ Complex join queries for testing (timeout risk)
- ✅ Single user workflows (login, dashboard, basic CRUD)
- ✅ Health checks and connectivity tests

---

### SendGrid Email Quotas

**Free/Starter Tier:**

- Daily send limit: 100 emails/day (exceeding = blocked account)
- API rate limit: 600 requests/minute
- Cost: $0.01 per email after quota

**Impact on Testing:**

- ❌ Email verification flow tests (consumes 1 email per test)
- ❌ Password reset flow tests (consumes 1 email per test)
- ❌ User invitation tests (consumes 1 email per invite)
- ❌ Bulk email testing (newsletters, notifications)
- ✅ Local email testing (console provider - no API calls)

**Workaround:**

```python
# Local environment (.env.local)
EMAIL_PROVIDER=console  # Prints emails to console, no API costs

# Production environment (.env.production)
EMAIL_PROVIDER=sendgrid  # Real email sending (limited quota)
```

**Best Practice:** ALWAYS test email flows locally before production deployment.

---

### Single Test User Constraint

**Production Test User:**

- Email: `brownbullforest@gmail.com`
- Role: OWNER (superuser)
- Purpose: Production smoke tests ONLY

**Why Only One Test User?**

1. Database cleanup in production is DANGEROUS (risk of deleting real users)
2. No automated cleanup scripts in production (safety first)
3. Manual cleanup is expensive and error-prone
4. Single user = predictable state for smoke tests

**Impact on Testing:**

- ❌ Multi-user workflows (collaboration, team features)
- ❌ RBAC role switching (OWNER → MANAGER → ANALYST → VIEWER)
- ❌ User invitation flows (requires creating new users)
- ✅ Single user workflows (login, dashboard, profile update)

**Best Practice:** Test multi-user scenarios locally with cleanup scripts.

---

### Cost Considerations

**Railway Pro Pricing:**

- Base: $20/month
- Database storage: $0.25/GB/month
- CPU usage: Charged per vCPU-hour
- Network egress: $0.10/GB

**Impact on Testing:**

- Heavy testing = higher costs (CPU, storage, network)
- Load tests can spike costs significantly
- Database pollution = increased storage costs over time

**Best Practice:** Run expensive operations locally, use production for validation ONLY.

---

### What CAN Be Tested in Production

✅ **Allowed Production Tests:**

1. **Health Checks**
   - Backend health endpoint (`/health`)
   - Database connectivity check
   - Redis connectivity check

2. **Authentication Flow**
   - Login with production test user
   - JWT token generation
   - Token refresh

3. **Dashboard Load**
   - Frontend rendering
   - API response times (single request)
   - Basic data fetching

4. **Single CRUD Operation**
   - Create one item (test data)
   - Read one item
   - Update one item
   - Delete one item (cleanup)

5. **Static Content**
   - Documentation pages
   - Public landing pages
   - Error pages (404, 500)

---

### What CANNOT Be Tested in Production

❌ **Forbidden Production Tests:**

1. **Email Flows**
   - Email verification (consumes SendGrid quota)
   - Password reset (requires email sending)
   - User invitations (creates users + sends emails)

2. **Load Testing**
   - Concurrent user simulation (exceeds connection pool)
   - Stress testing (violates Railway limits)
   - Performance benchmarks (spikes costs)

3. **RBAC Comprehensive Tests**
   - 15+ RBAC test cases (too many database operations)
   - Role permission matrix validation (requires multiple users)
   - Combinatorial testing (4 roles × 10 permissions)

4. **Data-Intensive Operations**
   - Bulk imports (database cost)
   - Mass data creation (storage costs)
   - Complex analytics queries (CPU cost + timeout risk)

5. **Database Cleanup**
   - Automated deletion scripts (too risky)
   - Pattern-based cleanup (could delete real data)
   - Tenant deletion (catastrophic if misconfigured)

---

## Async Testing Patterns

### Why Async Testing?

MasMeCrece uses an **async-first architecture:**

- FastAPI with async route handlers
- SQLAlchemy async sessions (`AsyncSession`)
- asyncpg database driver (non-blocking PostgreSQL)
- HTTPX async client (non-blocking HTTP requests)

**Testing Principle:** Tests must mirror production architecture.

If production code is async → test code MUST be async.

---

### Core Async Testing Tools

**pytest-asyncio** - Enables async test functions and fixtures

```python
import pytest
import pytest_asyncio

# Async test function
@pytest.mark.asyncio
async def test_create_user(async_db: AsyncSession):
    user = User(email="test@example.com", ...)
    async_db.add(user)
    await async_db.commit()  # MUST await
    assert user.id is not None

# Async fixture
@pytest_asyncio.fixture
async def test_user(async_db: AsyncSession):
    user = User(email="fixture@example.com", ...)
    async_db.add(user)
    await async_db.commit()
    yield user
    # Cleanup after test
    await async_db.delete(user)
    await async_db.commit()
```

---

### Async Fixture Patterns

#### Function-Scoped Async Fixture

**Use Case:** Create fresh test data for EACH test

```python
@pytest_asyncio.fixture(scope="function")
async def test_user(async_db: AsyncSession):
    """Create a fresh user for each test"""
    user = User(
        email=f"test_{uuid.uuid4()}@example.com",
        hashed_password="test_hash",
        tenant_id=1,
        role=UserRole.OWNER,
        is_active=True,
        is_verified=True,
    )
    async_db.add(user)
    await async_db.commit()
    await async_db.refresh(user)

    yield user  # Test runs here

    # Cleanup after test (optional, db rollback handles this)
    # await async_db.delete(user)
    # await async_db.commit()
```

**Best Practice:** Use `scope="function"` for database fixtures (ensures test isolation).

---

#### Session-Scoped Async Fixture

**Use Case:** Expensive setup that can be shared across ALL tests

```python
@pytest_asyncio.fixture(scope="session")
async def async_db_session_init():
    """Initialize database once for entire test session"""
    async with async_session_maker() as session:
        await init_db_async(session)  # Run migrations, seed data
    yield None
```

**Warning:** Session-scoped fixtures are NOT cleaned up between tests. Only use for read-only data or initialization.

---

#### Factory Fixture Pattern

**Use Case:** Create multiple test objects with different configurations

```python
@pytest_asyncio.fixture
async def create_test_user_with_role(async_db: AsyncSession):
    """Factory fixture to create users with specific roles"""

    async def _create_user(role: UserRole, email: str | None = None):
        """Create a user with specified role and return user + auth headers"""
        # Create tenant
        tenant = Tenant()
        async_db.add(tenant)
        await async_db.flush()

        # Create user
        if email is None:
            email = f"{role.value}_{uuid.uuid4()}@example.com"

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

        # Create JWT token with role
        access_token = create_access_token(
            subject=str(user.id),
            tenant_id=user.tenant_id,
            role=user.role.value,
            email=user.email,
        )

        headers = {"Authorization": f"Bearer {access_token}"}

        return user, headers

    return _create_user  # Return the factory function
```

**Usage:**

```python
@pytest.mark.asyncio
async def test_owner_can_delete_user(create_test_user_with_role, async_client):
    owner, owner_headers = await create_test_user_with_role(UserRole.OWNER)
    viewer, viewer_headers = await create_test_user_with_role(UserRole.VIEWER)

    # Owner deletes viewer
    response = await async_client.delete(
        f"/api/v1/users/{viewer.id}",
        headers=owner_headers
    )
    assert response.status_code == 200
```

**Best Practice:** Use factory fixtures for RBAC tests (need multiple users with different roles).

---

### Common Async Testing Pitfalls

#### Pitfall #1: Forgetting `await`

**WRONG:**

```python
@pytest.mark.asyncio
async def test_create_user(async_db: AsyncSession):
    user = User(email="test@example.com")
    async_db.add(user)
    async_db.commit()  # ❌ WRONG - Missing await
    assert user.id is not None  # ❌ FAILS - User not committed
```

**RIGHT:**

```python
@pytest.mark.asyncio
async def test_create_user(async_db: AsyncSession):
    user = User(email="test@example.com")
    async_db.add(user)
    await async_db.commit()  # ✅ CORRECT - Awaited
    assert user.id is not None  # ✅ PASSES
```

**Error Message:**

```
RuntimeWarning: coroutine 'AsyncSession.commit' was never awaited
```

**Fix:** Add `await` before ALL async database operations.

---

#### Pitfall #2: Event Loop Scope Mismatch

**WRONG:**

```python
# conftest.py - Missing event loop fixture
# Tests fail with: "Task got Future attached to a different loop"
```

**RIGHT:**

```python
# conftest.py
@pytest.fixture(scope="session")
def event_loop():
    """Create session-scoped event loop for async tests."""
    policy = asyncio.get_event_loop_policy()
    loop = policy.new_event_loop()
    yield loop
    loop.close()
```

**Error Message:**

```
RuntimeError: Task <Task pending...> got Future <Future pending> attached to a different loop
```

**Fix:** Add session-scoped `event_loop` fixture to `conftest.py`.

**Reference:** [backend/tests/conftest.py:166-176](backend/tests/conftest.py#L166-L176)

---

#### Pitfall #3: Database State Pollution

**WRONG:**

```python
# Test creates user but doesn't clean up
@pytest.mark.asyncio
async def test_create_user(async_db: AsyncSession):
    user = User(email="test@example.com")  # Same email every test
    async_db.add(user)
    await async_db.commit()
    # ❌ No cleanup - next test fails with duplicate email
```

**RIGHT (Option 1: Unique Emails):**

```python
import uuid

@pytest.mark.asyncio
async def test_create_user(async_db: AsyncSession):
    user = User(email=f"test_{uuid.uuid4()}@example.com")  # ✅ Unique
    async_db.add(user)
    await async_db.commit()
    # Cleanup handled by db rollback in conftest.py
```

**RIGHT (Option 2: Explicit Cleanup):**

```python
@pytest.mark.asyncio
async def test_create_user(async_db: AsyncSession):
    user = User(email="test@example.com")
    async_db.add(user)
    await async_db.commit()

    # Test logic here
    assert user.id is not None

    # Explicit cleanup
    await async_db.delete(user)
    await async_db.commit()
```

**Best Practice:** Use `uuid.uuid4()` for unique emails in tests.

**Reference:** [backend/tests/api/test_rbac.py:32-76](backend/tests/api/test_rbac.py#L32-L76)

---

#### Pitfall #4: Mixing Sync and Async Fixtures

**WRONG:**

```python
@pytest.fixture  # ❌ Sync fixture
async def test_user(async_db: AsyncSession):  # ❌ Async function
    user = User(email="test@example.com")
    async_db.add(user)
    await async_db.commit()  # ❌ Runtime error
    yield user
```

**RIGHT:**

```python
@pytest_asyncio.fixture  # ✅ Async fixture decorator
async def test_user(async_db: AsyncSession):  # ✅ Async function
    user = User(email="test@example.com")
    async_db.add(user)
    await async_db.commit()  # ✅ Works correctly
    yield user
```

**Error Message:**

```
TypeError: object async_generator can't be used in 'await' expression
```

**Fix:** Use `@pytest_asyncio.fixture` for async fixtures, `@pytest.fixture` for sync fixtures.

---

#### Pitfall #5: Test Isolation - Individual Tests Pass, Full Suite Fails

**Problem:**

```python
# Test 1 passes when run alone
@pytest.mark.asyncio
async def test_create_owner(async_db: AsyncSession):
    user = User(email="owner@example.com", role=UserRole.OWNER)
    async_db.add(user)
    await async_db.commit()
    assert user.role == UserRole.OWNER

# Test 2 fails when run after Test 1
@pytest.mark.asyncio
async def test_create_owner_again(async_db: AsyncSession):
    user = User(email="owner@example.com", role=UserRole.OWNER)
    async_db.add(user)
    await async_db.commit()  # ❌ Fails: email already exists
```

**Solution:**

```python
import uuid

# Test 1 with unique email
@pytest.mark.asyncio
async def test_create_owner(async_db: AsyncSession):
    user = User(
        email=f"owner_{uuid.uuid4()}@example.com",  # ✅ Unique
        role=UserRole.OWNER
    )
    async_db.add(user)
    await async_db.commit()
    assert user.role == UserRole.OWNER

# Test 2 with unique email
@pytest.mark.asyncio
async def test_create_owner_again(async_db: AsyncSession):
    user = User(
        email=f"owner_{uuid.uuid4()}@example.com",  # ✅ Unique
        role=UserRole.OWNER
    )
    async_db.add(user)
    await async_db.commit()
    assert user.role == UserRole.OWNER
```

**Best Practice:** ALWAYS run full test suite before submitting for review (see Pre-Review Checklist).

**Epic 2 Story 2.6 Discovery:** Individual tests passed (90%), full suite failed (60%). Code review caught this.

---

### When to Use Async vs Sync Tests

#### Use ASYNC Tests For:

✅ Database operations (`AsyncSession`)

```python
@pytest.mark.asyncio
async def test_create_user(async_db: AsyncSession):
    user = User(email="test@example.com")
    async_db.add(user)
    await async_db.commit()
```

✅ API endpoint tests (`AsyncClient`)

```python
@pytest.mark.asyncio
async def test_login_endpoint(async_client: AsyncClient):
    response = await async_client.post("/api/v1/login", data={...})
    assert response.status_code == 200
```

✅ External API calls (HTTPX, OAuth)

```python
@pytest.mark.asyncio
async def test_google_oauth(async_client: AsyncClient):
    response = await async_client.get("/api/v1/oauth/google")
    assert response.status_code == 302
```

✅ Background tasks (Celery, scheduled jobs)

```python
@pytest.mark.asyncio
async def test_send_verification_email_task(async_db: AsyncSession):
    user = await create_user(...)
    await send_verification_email.delay(user.id)
```

---

#### Use SYNC Tests For:

✅ Pure functions (no I/O)

```python
def test_password_hash():
    hashed = get_password_hash("password123")
    assert verify_password("password123", hashed)
```

✅ Utility classes (no async dependencies)

```python
def test_email_validator():
    assert is_valid_email("user@example.com") is True
    assert is_valid_email("invalid-email") is False
```

✅ Enum and model validation

```python
def test_user_role_enum():
    assert UserRole.OWNER.value == "owner"
    assert UserRole.MANAGER.value == "manager"
```

✅ Mocked external services (no real I/O)

```python
def test_sendgrid_send_email(mocker):
    mock_sendgrid = mocker.patch("app.utils.email.SendGridAPIClient")
    send_email("test@example.com", "Subject", "Body")
    mock_sendgrid.send.assert_called_once()
```

---

## Test Organization

### Directory Structure

```
backend/tests/
├── conftest.py                    # Global fixtures (async_db, async_client, event_loop)
├── api/
│   ├── test_auth.py              # Authentication tests (login, registration)
│   ├── test_rbac.py              # RBAC tests (role permissions)
│   ├── test_email_verification.py # Email flow tests
│   ├── test_invitations.py       # User invitation tests
│   ├── routes/
│   │   ├── test_users.py         # User CRUD endpoints
│   │   ├── test_items.py         # Item CRUD endpoints
│   │   └── test_health.py        # Health check endpoints
├── core/
│   ├── test_config.py            # Configuration tests
│   ├── test_redis.py             # Redis connection tests
│   └── test_cache.py             # Caching logic tests
├── crud/
│   └── test_user.py              # Database CRUD operations
├── security/
│   ├── test_jwt_tenant_enforcement.py  # JWT security tests
│   ├── test_rbac_audit.py        # RBAC audit tests
│   └── test_tenant_isolation.py  # Multi-tenant isolation tests
├── scripts/
│   └── test_cleanup_script.py    # Cleanup script validation
└── utils/
    ├── user.py                   # Test user utilities
    └── utils.py                  # Test helper functions
```

---

### Naming Conventions

**Test Files:** `test_<module_name>.py`

- `test_auth.py` - Authentication tests
- `test_rbac.py` - RBAC tests
- `test_users.py` - User CRUD tests

**Test Functions:** `test_<what_is_being_tested>`

```python
# Good
def test_create_user_with_valid_email()
def test_owner_can_delete_users()
def test_login_with_invalid_credentials_returns_401()

# Bad
def test_user()  # Too vague
def test_1()  # Meaningless
def create_user()  # Missing 'test_' prefix
```

**Fixtures:** `<resource_name>` or `<action>_<resource_name>`

```python
# Good
@pytest_asyncio.fixture
async def test_user():  # Creates a test user

@pytest_asyncio.fixture
async def create_test_user_with_role():  # Factory fixture

# Bad
@pytest_asyncio.fixture
async def fixture1():  # Meaningless name
```

---

## Database Testing Strategy

### Test Database Isolation

**Goal:** Each test runs in a clean database state.

**Approach:**

1. **Session-scoped initialization** - Run migrations once
2. **Function-scoped session** - Fresh session per test
3. **Unique test data** - UUID-based emails prevent collisions
4. **Redis flush** - Clear cache before each test

**Implementation:**

```python
# conftest.py
@pytest_asyncio.fixture(scope="session")
async def async_db_session_init():
    """Initialize database once for entire test session"""
    async with async_session_maker() as session:
        await init_db_async(session)
    yield None

@pytest_asyncio.fixture(scope="function")
async def async_db(async_db_session_init):
    """Function-scoped database session for each test"""
    async with async_session_maker() as session:
        yield session
        await session.rollback()  # Rollback uncommitted changes
        await session.close()     # Release connection

@pytest_asyncio.fixture(autouse=True)
async def clear_redis():
    """Clear Redis before each test"""
    redis = await RedisClient.get_client()
    await redis.flushdb()
    yield
```

**Reference:** [backend/tests/conftest.py:34-79](backend/tests/conftest.py#L34-L79)

---

### Cleanup Strategies

#### Local Testing Cleanup

**Pattern-Based Deletion:**

```python
# scripts/cleanup_all_test_data.py
async def cleanup_test_users(session: AsyncSession, dry_run: bool = True):
    """Delete test users matching email patterns"""
    patterns = [
        "%@example.com",       # Test users
        "test%@%",             # Test prefix
        "demo%@%",             # Demo prefix
    ]

    exclude_emails = [
        "brownbullforest@gmail.com",  # Production test user
    ]

    for pattern in patterns:
        result = await session.execute(
            select(User).where(
                and_(
                    User.email.like(pattern),
                    User.email.not_in(exclude_emails)
                )
            )
        )
        users = result.scalars().all()

        if dry_run:
            print(f"Would delete {len(users)} users matching '{pattern}'")
        else:
            for user in users:
                await session.delete(user)
            await session.commit()
            print(f"Deleted {len(users)} users matching '{pattern}'")
```

**Usage:**

```bash
# Dry run (safe - shows what would be deleted)
python scripts/cleanup_all_test_data.py --dry-run

# Actual deletion
python scripts/cleanup_all_test_data.py
```

**Best Practice:** ALWAYS run with `--dry-run` first.

---

#### Production Testing Cleanup

**NEVER use automated cleanup scripts in production.**

**Manual Cleanup Process:**

1. Log into Railway dashboard
2. Open PostgreSQL database console
3. Run manual query to verify test user:

```sql
-- Verify production test user exists
SELECT id, email, role FROM users
WHERE email = 'brownbullforest@gmail.com';
```

4. If test data created, manually delete SPECIFIC records:

```sql
-- Delete specific test item (NEVER use patterns)
DELETE FROM items WHERE id = '<specific-test-item-id>';

-- Verify deletion
SELECT COUNT(*) FROM items WHERE owner_id = '<test-user-id>';
```

5. Document manual cleanup in deployment notes

**Why Manual?**

- Automated scripts could delete real users (catastrophic)
- Pattern matching is too risky in production
- Better to have minimal test data than risk data loss

---

## API Testing Patterns

### Basic API Test Structure

```python
import pytest
from httpx import AsyncClient
from app.core.config import settings

@pytest.mark.asyncio
async def test_health_check(async_client: AsyncClient):
    """Test health check endpoint returns 200"""
    response = await async_client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}

@pytest.mark.asyncio
async def test_create_user_endpoint(
    async_client: AsyncClient,
    async_superuser_token_headers: dict[str, str]
):
    """Test user creation endpoint"""
    user_data = {
        "email": "newuser@example.com",
        "password": "securepassword123",
        "full_name": "Test User"
    }

    response = await async_client.post(
        f"{settings.API_V1_STR}/users/",
        json=user_data,
        headers=async_superuser_token_headers
    )

    assert response.status_code == 201
    data = response.json()
    assert data["email"] == user_data["email"]
    assert "id" in data
    assert "hashed_password" not in data  # Security check
```

---

### Testing Authenticated Endpoints

```python
@pytest.mark.asyncio
async def test_get_current_user(
    async_client: AsyncClient,
    create_test_user_with_role
):
    """Test authenticated user can get their own profile"""
    # Create test user with OWNER role
    user, headers = await create_test_user_with_role(UserRole.OWNER)

    # Get current user profile
    response = await async_client.get(
        f"{settings.API_V1_STR}/users/me",
        headers=headers
    )

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == str(user.id)
    assert data["email"] == user.email
    assert data["role"] == "owner"
```

---

### Testing Error Responses

```python
@pytest.mark.asyncio
async def test_login_with_invalid_credentials(async_client: AsyncClient):
    """Test login with wrong password returns 401"""
    login_data = {
        "username": "user@example.com",
        "password": "wrongpassword"
    }

    response = await async_client.post(
        f"{settings.API_V1_STR}/login/access-token",
        data=login_data,
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )

    assert response.status_code == 401
    data = response.json()
    assert "detail" in data
    assert "incorrect" in data["detail"].lower()

@pytest.mark.asyncio
async def test_access_protected_endpoint_without_token(async_client: AsyncClient):
    """Test accessing protected endpoint without auth returns 401"""
    response = await async_client.get(f"{settings.API_V1_STR}/users/me")

    assert response.status_code == 401
```

---

## RBAC Testing Strategy

### Role Permission Matrix

MasMeCrece has 4 roles with hierarchical permissions:

| Role    | Users (CRUD) | Items (CRUD) | Analytics (Read) | Settings (CRUD) |
|---------|--------------|--------------|------------------|-----------------|
| OWNER   | ✅ Full      | ✅ Full      | ✅ Yes           | ✅ Full         |
| MANAGER | ✅ Full      | ✅ Full      | ✅ Yes           | ❌ Read Only    |
| ANALYST | ❌ Read Only | ❌ Read Only | ✅ Yes           | ❌ No Access    |
| VIEWER  | ❌ Read Only | ❌ Read Only | ❌ Limited       | ❌ No Access    |

**Testing Principle:** Test combinatorial matrix (4 roles × N permissions = 4N test cases)

---

### RBAC Test Pattern

```python
import pytest
import pytest_asyncio
from app.models import UserRole

@pytest_asyncio.fixture
async def create_test_user_with_role(async_db: AsyncSession):
    """Factory fixture to create users with specific roles"""
    async def _create_user(role: UserRole, email: str | None = None):
        # Implementation from conftest.py
        ...
        return user, headers
    return _create_user

@pytest.mark.asyncio
async def test_owner_can_delete_user(
    async_client: AsyncClient,
    create_test_user_with_role
):
    """Test OWNER role can delete users (AC#2)"""
    owner, owner_headers = await create_test_user_with_role(UserRole.OWNER)
    viewer, _ = await create_test_user_with_role(UserRole.VIEWER)

    response = await async_client.delete(
        f"{settings.API_V1_STR}/users/{viewer.id}",
        headers=owner_headers
    )

    assert response.status_code == 200

@pytest.mark.asyncio
async def test_analyst_cannot_delete_user(
    async_client: AsyncClient,
    create_test_user_with_role
):
    """Test ANALYST role cannot delete users (AC#2)"""
    analyst, analyst_headers = await create_test_user_with_role(UserRole.ANALYST)
    viewer, _ = await create_test_user_with_role(UserRole.VIEWER)

    response = await async_client.delete(
        f"{settings.API_V1_STR}/users/{viewer.id}",
        headers=analyst_headers
    )

    assert response.status_code == 403
    data = response.json()
    assert "permission" in data["detail"].lower()
```

**Reference:** [backend/tests/api/test_rbac.py](backend/tests/api/test_rbac.py)

---

### Testing All Role Combinations

**Epic 2 Lesson:** 4 roles × 10 permissions = 40 test cases (Story 2.6 required 5 sub-stories)

**Approach:**

1. **Owner Tests** (Story 2.6.2) - Test all permissions for OWNER role
2. **Manager Tests** (Story 2.6.3) - Test Manager can do everything except settings
3. **Analyst Tests** (Story 2.6.4) - Test Analyst can only read
4. **Viewer Tests** (Story 2.6.5) - Test Viewer has most limited access

**Parameterized Test Example:**

```python
@pytest.mark.asyncio
@pytest.mark.parametrize("role,expected_status", [
    (UserRole.OWNER, 200),      # Owner can delete
    (UserRole.MANAGER, 200),    # Manager can delete
    (UserRole.ANALYST, 403),    # Analyst cannot delete
    (UserRole.VIEWER, 403),     # Viewer cannot delete
])
async def test_delete_user_by_role(
    async_client: AsyncClient,
    create_test_user_with_role,
    role: UserRole,
    expected_status: int
):
    """Test user deletion permission by role"""
    actor, actor_headers = await create_test_user_with_role(role)
    target, _ = await create_test_user_with_role(UserRole.VIEWER)

    response = await async_client.delete(
        f"{settings.API_V1_STR}/users/{target.id}",
        headers=actor_headers
    )

    assert response.status_code == expected_status
```

**Best Practice:** Use `@pytest.mark.parametrize` to reduce test duplication.

---

## E2E Testing Guidelines

### When to Write E2E Tests

**Write E2E tests for:**

✅ **Critical user workflows** (end-to-end paths)

- Registration → Email Verification → Login → Dashboard
- Create Company → Add Location → Assign Users
- Login → Create Item → Update Item → Delete Item

✅ **Frontend ↔ Backend integration**

- Form submission → API call → Database update → UI refresh
- OAuth flow (Google login → callback → token → redirect)

❌ **Don't write E2E tests for:**

- Infrastructure setup (database migrations, Redis config)
- Pure backend logic (CRUD operations already tested in API tests)
- Pure frontend components (unit test with React Testing Library)

**Epic 2 Lesson:** E2E tests should be written ALONGSIDE features, not after deployment.

---

### E2E Test Structure (Playwright)

```typescript
// frontend/e2e/auth-flow.spec.ts
import { test, expect } from '@playwright/test';

test.describe('User Registration and Login Flow', () => {
  test('complete registration flow', async ({ page }) => {
    // Navigate to registration page
    await page.goto('/register');

    // Fill registration form
    await page.fill('input[name="email"]', 'newuser@example.com');
    await page.fill('input[name="password"]', 'SecurePass123!');
    await page.fill('input[name="full_name"]', 'Test User');

    // Submit form
    await page.click('button[type="submit"]');

    // Wait for redirect to verification page
    await page.waitForURL('/verify-email');

    // Verify success message
    await expect(page.locator('text=Check your email')).toBeVisible();
  });

  test('login with valid credentials', async ({ page }) => {
    // Navigate to login page
    await page.goto('/login');

    // Fill login form
    await page.fill('input[name="email"]', 'brownbullforest@gmail.com');
    await page.fill('input[name="password"]', process.env.TEST_USER_PASSWORD!);

    // Submit form
    await page.click('button[type="submit"]');

    // Wait for redirect to dashboard
    await page.waitForURL('/dashboard');

    // Verify user is logged in
    await expect(page.locator('text=Welcome')).toBeVisible();
  });
});
```

---

### Production Smoke Tests (E2E)

**File:** `frontend/e2e/production-smoke.spec.ts`

**Purpose:** Validate critical paths in production (limited scope)

```typescript
import { test, expect } from '@playwright/test';

test.describe('Production Smoke Tests', () => {
  test('health check endpoint', async ({ request }) => {
    const response = await request.get('/health');
    expect(response.status()).toBe(200);
  });

  test('login with production test user', async ({ page }) => {
    await page.goto(`${process.env.PRODUCTION_URL}/login`);

    await page.fill('input[name="email"]', 'brownbullforest@gmail.com');
    await page.fill('input[name="password"]', process.env.PROD_TEST_PASSWORD!);
    await page.click('button[type="submit"]');

    await page.waitForURL('**/dashboard');
    await expect(page.locator('text=Welcome')).toBeVisible();
  });

  // ❌ NO EMAIL VERIFICATION TESTS (consumes SendGrid quota)
  // ❌ NO BULK DATA CREATION (violates Railway limits)
  // ❌ NO RBAC COMPREHENSIVE TESTS (too many operations)
});
```

**Best Practice:** Production smoke tests = 7-8 critical scenarios ONLY.

**Reference:** Epic 2 Story 2.9.1 - Production smoke tests (7/8 passing)

---

## Pre-Review Checklist

**Before Submitting Code for Review:**

Developer MUST verify ALL items below:

### Code Quality

- [ ] Full test suite passes locally (`pytest backend/tests/`)
- [ ] CI pipeline passes (all checks green on GitHub Actions)
- [ ] Test coverage meets threshold (70%+ backend, 70%+ frontend)
- [ ] No console errors or warnings in browser/terminal
- [ ] Code is formatted (Black for Python, Prettier for TypeScript)
- [ ] No hardcoded secrets or sensitive data

### Testing

- [ ] Individual tests pass (`pytest backend/tests/api/test_auth.py`)
- [ ] Full test suite passes (run ALL tests together, not individually)
- [ ] Async fixtures use `@pytest_asyncio.fixture` decorator
- [ ] Test data uses unique identifiers (UUID-based emails)
- [ ] Cleanup scripts run successfully (if test data created)
- [ ] E2E tests pass (if applicable)

### Database

- [ ] No database state pollution (tests isolated)
- [ ] Event loop fixture configured correctly (session-scoped)
- [ ] All async operations use `await` keyword
- [ ] Database transactions committed properly

### Documentation

- [ ] Story file updated with implementation notes
- [ ] API endpoints documented (if new endpoints added)
- [ ] Test coverage documented in story file
- [ ] Known limitations documented (if any)

### Deployment (If Applicable)

- [ ] Environment variables updated in `.env.example`
- [ ] Migrations run successfully (local + CI)
- [ ] Production smoke tests pass (if deployment story)
- [ ] Rollback procedure documented (if deployment story)

**Epic 2 Lesson:** Developer reported 90% passing, reviewer found 60% actual. Full suite MUST pass before review.

**Reference:** Epic 2 Retrospective - Code review saved test quality (Story 2.6)

---

## Common Pitfalls and Solutions

### Summary Table

| Pitfall | Error Message | Solution |
|---------|---------------|----------|
| Forgetting `await` | `RuntimeWarning: coroutine 'AsyncSession.commit' was never awaited` | Add `await` before async operations |
| Event loop mismatch | `RuntimeError: Task got Future attached to a different loop` | Add session-scoped `event_loop` fixture |
| Database pollution | `IntegrityError: duplicate key value violates unique constraint` | Use `uuid.uuid4()` for unique emails |
| Sync/Async mismatch | `TypeError: object async_generator can't be used in 'await'` | Use `@pytest_asyncio.fixture` for async fixtures |
| Test isolation | Individual tests pass, full suite fails | Run full suite before review, ensure unique test data |
| Missing test marker | `PytestUnraisableExceptionWarning` | Add `@pytest.mark.asyncio` to async tests |

---

### Quick Reference: Common Fixes

**Problem:** Test fails with "coroutine was never awaited"

```python
# WRONG
async_db.commit()

# RIGHT
await async_db.commit()
```

---

**Problem:** "Task got Future attached to a different loop"

```python
# Add to conftest.py
@pytest.fixture(scope="session")
def event_loop():
    policy = asyncio.get_event_loop_policy()
    loop = policy.new_event_loop()
    yield loop
    loop.close()
```

---

**Problem:** Duplicate email errors between tests

```python
# WRONG
email = "test@example.com"

# RIGHT
import uuid
email = f"test_{uuid.uuid4()}@example.com"
```

---

**Problem:** Async fixture not working

```python
# WRONG
@pytest.fixture
async def test_user():

# RIGHT
@pytest_asyncio.fixture
async def test_user():
```

---

## Appendix: Testing Tools Reference

### pytest-asyncio

**Version:** Latest compatible with Python 3.10+

**Purpose:** Enable async test functions and fixtures

**Key Decorators:**

- `@pytest.mark.asyncio` - Mark test as async
- `@pytest_asyncio.fixture` - Create async fixture

**Configuration:**

```ini
# pyproject.toml
[tool.pytest.ini_options]
asyncio_mode = "auto"  # Automatically detect async tests
```

---

### HTTPX AsyncClient

**Purpose:** Async HTTP client for testing FastAPI endpoints

**Usage:**

```python
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_endpoint(async_client: AsyncClient):
    response = await async_client.get("/api/v1/users/")
    assert response.status_code == 200
```

**Fixture:** `async_client` (function-scoped, defined in conftest.py)

**Reference:** [backend/tests/conftest.py:184-201](backend/tests/conftest.py#L184-L201)

---

### SQLAlchemy AsyncSession

**Purpose:** Async database session for non-blocking PostgreSQL operations

**Usage:**

```python
from sqlalchemy.ext.asyncio import AsyncSession

@pytest.mark.asyncio
async def test_database(async_db: AsyncSession):
    user = User(email="test@example.com")
    async_db.add(user)
    await async_db.commit()
```

**Fixture:** `async_db` (function-scoped, defined in conftest.py)

**Reference:** [backend/tests/conftest.py:42-56](backend/tests/conftest.py#L42-L56)

---

### Playwright (E2E Testing)

**Purpose:** End-to-end testing for frontend ↔ backend integration

**Installation:**

```bash
cd frontend
npm install -D @playwright/test
npx playwright install
```

**Run E2E Tests:**

```bash
# Local E2E tests
npx playwright test

# Production smoke tests
npx playwright test e2e/production-smoke.spec.ts --project=chromium
```

**Best Practice:** Write E2E tests alongside features, not after deployment.

---

## Test Coverage Strategy

**Last Updated:** 2025-11-25 (Story 4-0-1)
**Current Coverage:** 68%
**Target Coverage:** 70% overall

> **Important:** Coverage targets should guide, not block. Use the [Testing Priority Matrix](./TESTING_PRIORITY_MATRIX.md) to determine which tests are CRITICAL (100%), HIGH (80%), MEDIUM (60%), or LOW (manual/skip). Don't let coverage targets block feature delivery for low-priority test gaps.

### Coverage Targets by Module Type

Coverage targets ensure code quality without over-testing. Different module types require different coverage levels.

| Module Type | Target Coverage | Rationale |
|------------|-----------------|-----------|
| **Business Logic** | 80%+ | Core functionality (auth, CRUD, permissions) must be well-tested |
| **API Endpoints** | 70%+ | Critical user-facing code, but edge cases may be complex |
| **Utils & Helpers** | 70%+ | Reusable code should be reliable |
| **Database/ORM** | 60%+ | Complex patterns, some auto-generated code |
| **Config & Setup** | 50%+ | Initialization code, less critical for logic |
| **Migrations** | SKIP | One-time schema changes, tested in CI |
| **Scripts** | 40%+ | Operational scripts, manual testing acceptable |

### Examples by Module

**Business Logic (80%+ target):**
- `app/core/security.py` - Authentication, password hashing, JWT
- `app/core/auth.py` - User authentication utilities
- `app/crud.py` - Database CRUD operations
- `app/core/permissions.py` - RBAC logic

**API Endpoints (70%+ target):**
- `app/api/routes/auth.py` - Authentication endpoints
- `app/api/routes/users.py` - User management endpoints
- `app/api/routes/items.py` - Item CRUD endpoints

**Utils & Helpers (70%+ target):**
- `app/utils.py` - Email providers, helpers
- `app/api/routes/utils.py` - Route utilities

**Database/ORM (60%+ target):**
- `app/core/db.py` - Database session management
- `app/models.py` - SQLModel models

**Config & Setup (50%+ target):**
- `app/core/config.py` - Environment configuration
- `app/main.py` - FastAPI app initialization

---

### What NOT to Test

**Skip testing these to avoid wasted effort:**

❌ **Auto-generated Code**
- SQLModel model properties (auto-generated by SQLModel)
- Alembic migration files (tested by running migrations in CI)
- Pydantic model validators (Pydantic handles this)

❌ **Third-Party Library Wrappers**
- Simple pass-through functions to libraries
- Thin wrappers around FastAPI/SQLAlchemy
- **Exception:** Test if wrapper adds business logic

❌ **Boilerplate**
- `__init__.py` files with only imports
- Simple getters/setters
- Trivial helper functions

❌ **Infrastructure Code**
- Docker configurations
- CI/CD pipeline definitions
- Deployment scripts (test manually)

---

### Local Coverage Workflow

**Step 1: Run Full Test Suite with Coverage**

```bash
cd backend

# Run all tests with coverage report
uv run python -m pytest --cov=app --cov-report=html --cov-report=term-missing

# Output shows:
# - Overall coverage percentage
# - Coverage by module
# - Missing lines highlighted
```

**Step 2: View HTML Coverage Report**

```bash
# Open in browser
open htmlcov/index.html  # macOS
xdg-open htmlcov/index.html  # Linux
start htmlcov/index.html  # Windows

# Navigate to specific modules to see:
# - Which lines are covered (green)
# - Which lines are missing (red)
# - Which lines are excluded (gray)
```

**Step 3: Identify Coverage Gaps**

```bash
# Check specific module coverage
uv run python -m pytest --cov=app/core/auth --cov-report=term-missing tests/core/test_auth.py

# Expected output:
# app/core/auth.py    37      3    92%   100-105
#                   (37 total, 3 missing = 92% coverage)
```

**Step 4: Write Tests for Gaps**

Focus on **highest-value gaps**:
1. **Critical business logic** (<80% coverage)
2. **API endpoints** (<70% coverage)
3. **Security-related code** (auth, permissions)

**Step 5: Verify Coverage Improvement**

```bash
# Run coverage again after writing tests
uv run python -m pytest --cov=app --cov-report=term-missing

# Check overall percentage increased
# Verify specific modules improved
```

---

### Coverage Analysis Best Practices

**1. Prioritize by Impact**

Focus test-writing efforts on:
- ✅ Code with most users/traffic (auth, core CRUD)
- ✅ Code with highest risk (payments, permissions, security)
- ✅ Code that's hardest to manually test (edge cases, async)
- ❌ NOT code that's trivial or auto-generated

**2. Use Coverage to Find Gaps, Not Drive Design**

```python
# BAD: Writing tests just for coverage number
def test_unused_helper_function():
    assert add(1, 2) == 3  # Unused function, no value

# GOOD: Writing tests for actual use cases
def test_user_registration_validates_email():
    # Tests real functionality users depend on
```

**3. Coverage Metrics Guide Testing, Don't Replace Thinking**

- **68% coverage ≠ 68% bug-free**
- Coverage shows **what is tested**, not **how well it's tested**
- A poorly-written test that doesn't assert anything still counts as coverage
- Focus on **meaningful assertions** and **edge cases**

---

### CI/CD Coverage Enforcement

**GitHub Actions Integration:**

```yaml
# .github/workflows/backend-ci.yml
- name: Run tests with coverage
  run: |
    cd backend
    uv run python -m pytest --cov=app --cov-report=xml --cov-fail-under=70

# Fails CI if coverage drops below 70%
```

**Coverage Reports:**
- Coverage badge displayed in README.md
- PR comments show coverage changes (+/-%)
- Codecov integration for visual diff

**Best Practice:** Don't merge PRs that decrease coverage below threshold.

---

### Coverage Interpretation Guide

**Overall Coverage Levels:**

| Coverage | Status | Action |
|----------|--------|--------|
| **70%+** | ✅ Good | Maintain, focus on critical gaps |
| **60-69%** | ⚠️ Acceptable | Improve high-value modules first |
| **50-59%** | ❌ Needs Work | Write tests for business logic |
| **<50%** | 🚨 Critical | Major testing effort required |

**Module-Specific Coverage:**

```
✅ app/crud.py: 98% - Excellent!
✅ app/core/security.py: 96% - Excellent!
⚠️ app/api/routes/auth.py: 40% - Needs improvement (many edge cases untested)
❌ app/core/rate_limit.py: 39% - Low coverage for critical feature
```

---

### Coverage Analysis Workflow

**When starting a new story:**

1. Run baseline coverage: `pytest --cov=app`
2. Note current coverage: e.g., "65%"
3. Identify modules you'll modify
4. Check those modules' current coverage

**After implementing features:**

1. Run coverage again
2. Target: Overall ≥70%, modified modules ≥80%
3. Write tests for uncovered critical paths
4. Don't obsess over 100% - focus on value

**Before submitting PR:**

1. Verify overall coverage ≥70%
2. Check no critical modules <50%
3. Review coverage report HTML for red lines
4. Write tests for any critical red paths
5. Document coverage in PR description

---

### Coverage Tools Reference

**pytest-cov** (Primary Tool)

```bash
# Basic usage
pytest --cov=app

# HTML report (visual)
pytest --cov=app --cov-report=html

# Terminal report with missing lines
pytest --cov=app --cov-report=term-missing

# Fail if below threshold
pytest --cov=app --cov-fail-under=70

# Multiple reports at once
pytest --cov=app --cov-report=html --cov-report=term-missing --cov-report=json
```

**Coverage Files Generated:**
- `htmlcov/index.html` - Interactive HTML report
- `coverage.json` - Machine-readable JSON
- `.coverage` - Coverage database (binary)

**Coverage Badges:**

Add to README.md:
```markdown
[![Coverage](https://img.shields.io/badge/coverage-68%25-yellow)](backend/htmlcov/index.html)
```

---

## Version History

| Version | Date       | Author       | Changes |
|---------|------------|--------------|---------|
| 1.2     | 2025-11-25 | Dev Team | Added reference to Testing Priority Matrix (Story 4-0-1) - Prioritize testing efforts |
| 1.1     | 2025-11-19 | Dev Team | Added Test Coverage Strategy section (Story 3-0-2) - Coverage targets, workflow, best practices |
| 1.0     | 2025-11-18 | Dana + Charlie | Initial version - Production constraints + Async patterns (Epic 2 Action Items #2 and #7) |

---

## References

- Epic 2 Retrospective: [docs/sprint-artifacts/retrospectives/epic-2-retro-2025-11-18.md](docs/sprint-artifacts/retrospectives/epic-2-retro-2025-11-18.md)
- Backend Test Fixtures: [backend/tests/conftest.py](backend/tests/conftest.py)
- RBAC Test Examples: [backend/tests/api/test_rbac.py](backend/tests/api/test_rbac.py)
- Architecture Document: [docs/architecture.md](docs/architecture.md)
- Production Smoke Tests: Story 2.9.1
- Database Cleanup Scripts: [scripts/cleanup_all_test_data.py](scripts/cleanup_all_test_data.py)

---

**End of Testing Strategy Document**
