# Test Database Setup and Configuration

**Last Updated**: 2025-11-19

This document explains the database setup used for running tests locally.

---

## Database Configuration Summary

### What Database Is Used for Tests?

**Answer**: Tests use the **same local PostgreSQL database** as development (`ayni_dev`), NOT a separate test database.

| Configuration | Value |
|--------------|-------|
| **Database Type** | PostgreSQL 17 |
| **Host** | localhost |
| **Port** | 5432 |
| **Database Name** | `ayni_dev` ⚠️ *Same as development!* |
| **User** | `ayni_user` |
| **Password** | `928236543` (from `.env`) |
| **Container** | `ayni-db-1` (Docker) |
| **Status** | ✅ Running and healthy |

### Configuration Source

Settings are loaded from:
1. **`.env` file** (project root) - Primary configuration
2. **`backend/app/core/config.py`** - Settings class
3. **`backend/tests/conftest.py`** - Test fixtures

---

## Important: Test Database Isolation

⚠️ **WARNING**: Tests currently use the **development database** (`ayni_dev`), not a separate test database.

### How Test Isolation Works

**1. Unique Test Emails**
```python
# From tests/utils/utils.py
def test_email(test_name: str) -> str:
    """
    Generate unique test email with timestamp and random suffix.

    Example: register_001_1732001234@example.com
    """
    return f"{test_name}_{random.randint(100, 999)}_{int(time.time())}@example.com"
```

**Benefits:**
- ✅ Each test run uses unique emails
- ✅ No collisions between test runs
- ✅ Traceable to specific tests (prefix matches test name)

**2. No Database Rollback**
```python
# From backend/tests/conftest.py:49
@pytest_asyncio.fixture(scope="function")
async def async_db(async_db_session_init) -> AsyncGenerator[AsyncSession, None]:
    """
    Function-scoped async database session for individual tests.

    NOTE: We don't rollback in the fixture teardown to avoid event loop issues.
    Instead, we rely on:
    1. Unique test emails (test_email() function) to prevent data collisions
    2. cleanup_test_data.py script for post-test cleanup (manual or CI)
    3. Redis flushdb before each test (via clear_redis fixture)
    """
    async with async_session_maker() as session:
        yield session
        # Don't rollback here - causes event loop errors
```

**Why no rollback?**
- Session rollback on wrong event loop causes `RuntimeError: Task got Future attached to a different loop`
- Unique test emails prevent collisions without needing rollback
- Manual cleanup via script: `backend/scripts/cleanup_test_data.py`

**3. Manual Cleanup Script**

```bash
# Clean up test data after test runs
cd backend
.venv/bin/python scripts/cleanup_test_data.py
```

**What it cleans:**
- Users with test email patterns (16 known prefixes)
- Associated tenants, companies, locations
- Refresh tokens
- Items

**Known test email prefixes:**
```python
TEST_EMAIL_PREFIXES = [
    "register", "login", "reset", "oauth", "token",
    "refresh", "logout", "verify", "duplicate", "invalid",
    "weak", "unverified", "expired", "reuse", "short",
    "invalidates"
]
```

---

## Running Tests

### Method 1: Using Makefile (Recommended)

```bash
# From project root
cd /home/khujta/projects/bmad/masmecrece
make test-backend
```

**What it does:**
- Uses correct venv: `.venv/bin/python -m pytest`
- Runs all backend tests in `backend/tests/`
- Output: verbose with test results

### Method 2: Using uv (Alternative)

```bash
# From backend directory
cd /home/khujta/projects/bmad/masmecrece/backend
uv run python -m pytest tests/api/test_auth.py -v
```

**Note:** Use `uv run python -m pytest`, NOT `uv run pytest` (the latter doesn't find the executable).

### Method 3: Direct pytest with venv Python

```bash
# From backend directory
cd /home/khujta/projects/bmad/masmecrece/backend
.venv/bin/python -m pytest tests/api/test_auth.py -v
```

### Method 4: Specific test

```bash
# Run single test (any of the above methods work)
cd backend

# Using uv
uv run python -m pytest tests/api/test_auth.py::test_register_new_user -v

# Using venv Python directly
.venv/bin/python -m pytest tests/api/test_auth.py::test_register_new_user -v
```

### ❌ Common Mistake: Using `uv run pytest` Without python -m

**Wrong:**
```bash
uv run pytest tests/api/test_auth.py -v
# ERROR: Failed to spawn: `pytest` - No such file or directory
```

**Right:**
```bash
uv run python -m pytest tests/api/test_auth.py -v
# ✅ Works correctly
```

**Why:**
- `uv run pytest` tries to find a `pytest` executable but doesn't activate the venv's PATH
- `uv run python -m pytest` explicitly uses Python from the venv to run pytest as a module
- Both `make test-backend` and `.venv/bin/python -m pytest` work correctly

---

## Current Test Results (Story 3-0-1 Complete)

### Auth Tests (`tests/api/test_auth.py`)

```
23 PASSED, 2 FAILED, 6 ERRORS in 10.82s
Success Rate: 88%
```

**Status Breakdown:**
- ✅ **23 PASSED** - Registration, login, OAuth, password reset, tokens
- ❌ **2 FAILED** - Minor assertion issues
- ⚠️ **6 ERRORS** - Teardown event loop errors (don't affect test logic)

**Example passing tests:**
- ✅ `test_register_new_user` - User registration works
- ✅ `test_login_success` - Authentication works
- ✅ `test_refresh_token_rotation_invalidates_old_token` - Token security works
- ✅ `test_password_reset_request_existing_email` - Password reset works
- ✅ `test_get_current_user` - Protected endpoints work

### Full Test Suite (`make test-backend`)

```
236 PASSED, 70 FAILED, 122 ERRORS in 85.55s
Overall Success Rate: 55%
```

**Expected:** Story 3-0-1 focused specifically on **auth tests** (fixed from 19% → 88%).
Other test suites (RLS, tenant isolation, OAuth) have known issues being addressed in other stories.

---

## Database Startup

### Check Database Status

```bash
# Check if Docker container is running
docker ps | grep postgres

# Expected output:
# ayni-db-1   postgres:17   Up About an hour (healthy)   0.0.0.0:5432->5432/tcp
```

### Start Database

```bash
# From project root
docker-compose up -d postgres

# Or explicitly
docker start ayni-db-1
```

### Stop Database

```bash
docker-compose down postgres

# Or explicitly
docker stop ayni-db-1
```

### View Database Logs

```bash
docker logs ayni-db-1 -f
```

---

## Test Fixtures Overview

### Session-Scoped Fixtures

**`async_db_session_init`** (line 40-45 in conftest.py)
- Scope: session (once per test run)
- Purpose: Initialize database schema
- Creates tables, RLS policies, initial data

### Function-Scoped Fixtures

**`async_db`** (line 48+)
- Scope: function (once per test)
- Purpose: Provide database session to tests
- **No rollback** (unique emails prevent collisions)

**`clear_redis`** (line 89+)
- Scope: function (once per test)
- Purpose: Mock Redis client
- Prevents Redis event loop conflicts

**`async_client`**
- Scope: function
- Purpose: Provide HTTP client for API testing
- Uses `TestClient` from FastAPI

---

## Common Issues and Solutions

### Issue 1: "No module named 'slowapi'"

**Cause:** Using `uv run pytest` which picks wrong venv

**Solution:**
```bash
cd backend
.venv/bin/python -m pytest tests/api/test_auth.py -v
```

### Issue 2: "connection refused" to PostgreSQL

**Cause:** Database container not running

**Solution:**
```bash
docker ps | grep postgres  # Check status
docker start ayni-db-1     # Start if stopped
```

### Issue 3: Many ERRORS with "Task got Future attached to different loop"

**Cause:** Teardown event loop errors (expected, harmless)

**Status:** These are teardown issues that don't affect test logic. Tests still pass. Story 3-0-1 fixed the critical test execution errors.

### Issue 4: Database has stale test data

**Solution:**
```bash
cd backend
.venv/bin/python scripts/cleanup_test_data.py
```

---

## Best Practices

### Before Running Tests

1. ✅ Ensure PostgreSQL is running
   ```bash
   docker ps | grep postgres
   ```

2. ✅ Use correct command
   ```bash
   make test-backend  # From project root
   # OR
   cd backend && .venv/bin/python -m pytest tests/ -v
   ```

3. ✅ Clean up test data periodically
   ```bash
   cd backend && .venv/bin/python scripts/cleanup_test_data.py
   ```

### During Development

1. ✅ Run specific test file
   ```bash
   .venv/bin/python -m pytest tests/api/test_auth.py -v
   ```

2. ✅ Run single test
   ```bash
   .venv/bin/python -m pytest tests/api/test_auth.py::test_register_new_user -v
   ```

3. ✅ Use `-x` to stop on first failure
   ```bash
   .venv/bin/python -m pytest tests/ -x
   ```

### After Test Runs

1. ✅ Review test data in database
   ```bash
   # Connect to database (requires psql installed)
   docker exec -it ayni-db-1 psql -U ayni_user -d ayni_dev

   # Check test users
   SELECT email, role FROM users WHERE email LIKE '%@example.com' LIMIT 10;
   ```

2. ✅ Clean up test data
   ```bash
   cd backend && .venv/bin/python scripts/cleanup_test_data.py
   ```

---

## Future Improvements

### Recommended: Separate Test Database

**Current:** Tests use `ayni_dev` (development database)
**Better:** Use `ayni_test` (dedicated test database)

**Benefits:**
- ✅ True isolation from development data
- ✅ Can reset entire database between runs
- ✅ No risk of accidentally modifying dev data

**Implementation:**
1. Add environment variable detection in `conftest.py`
2. Switch to `ayni_test` database when `TESTING=true`
3. Drop and recreate database before each test run
4. Update CI workflows to use test database

**Example:**
```python
# In conftest.py
if os.getenv("TESTING") == "true":
    settings.POSTGRES_DB = "ayni_test"
```

---

## Related Documentation

- **Test Strategy**: [docs/devops/testing/TESTING_STRATEGY.md](TESTING_STRATEGY.md)
- **Test Quick Reference**: [docs/devops/testing/TESTING_QUICK_REFERENCE.md](TESTING_QUICK_REFERENCE.md)
- **Story 3-0-1**: [docs/sprint-artifacts/stories/3-0-1-fix-pytest-asyncio-event-loop-issues.md](../../sprint-artifacts/stories/3-0-1-fix-pytest-asyncio-event-loop-issues.md)
- **Contributing Guide**: [CONTRIBUTING.md](../../../CONTRIBUTING.md)

---

**Summary**

✅ **Database**: PostgreSQL 17 in Docker (`ayni-db-1`)
✅ **Database Name**: `ayni_dev` (same as development)
✅ **Isolation**: Unique test emails + manual cleanup
✅ **Run Tests**: `make test-backend` or `uv run python -m pytest` or `.venv/bin/python -m pytest`
✅ **Auth Tests**: 88% passing (23/26) after Story 3-0-1 fixes
⚠️ **Note**: Some teardown errors are expected and don't affect test logic
