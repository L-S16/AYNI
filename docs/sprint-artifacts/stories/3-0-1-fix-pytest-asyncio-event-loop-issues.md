# Story 3.0.1: Fix pytest-asyncio Event Loop Issues

Status: ready-for-dev

## Story

As a **developer**,
I want all async test fixtures to use correct event loop scoping,
so that tests run without "Future attached to a different loop" errors in CI.

## Context

**Blocking Issue from Story 3-0 CI Setup:**
During Story 3-0, we successfully configured CI/CD infrastructure and got 428 tests executing. However, approximately 100 tests fail with event loop errors:

```
RuntimeError: Task <Task pending...> got Future <Future pending...> attached to a different loop
```

**Root Cause:**
pytest-asyncio fixture scoping issues where fixtures are using different event loops than the tests that depend on them.

**Impact:**
- 100+ test failures in CI (primarily in tests/api/, tests/security/, tests/core/)
- Coverage stuck at 56% (below 70% target)
- Cannot reliably test Epic 3 features until resolved

**This is a BLOCKER for Story 3-1** - we need reliable test infrastructure before adding new features.

## Acceptance Criteria

### AC#1: Fix Session-Scoped Fixture Event Loop Issues

**Given** async fixtures have incorrect event loop scoping
**When** fixture scopes are corrected
**Then**:

1. All session-scoped async fixtures use `scope="session"` with proper event loop
2. All function-scoped async fixtures use `scope="function"` (default)
3. Database fixtures use transaction rollback pattern for isolation
4. No "Future attached to a different loop" errors in any test

**Affected Fixtures (from conftest.py):**
- `async_db_session_init` - Currently session-scoped, causes loop conflicts
- `db_session` - Function-scoped but depends on session fixture
- `test_user` - May have loop conflicts with database operations

### AC#2: Configure pytest-asyncio Correctly

**Given** pytest.ini has minimal asyncio configuration
**When** pytest-asyncio is properly configured
**Then**:

**pytest.ini Configuration:**
```ini
[pytest]
asyncio_mode = auto
asyncio_default_fixture_loop_scope = function
```

**conftest.py Patterns:**
```python
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

@pytest_asyncio.fixture(scope="function")
async def db_session() -> AsyncSession:
    """Function-scoped database session with transaction rollback"""
    async with async_session_maker() as session:
        async with session.begin():
            yield session
            await session.rollback()  # Rollback after each test
```

### AC#3: Fix All Failing Async Tests

**Given** tests are failing with event loop errors
**When** fixture scoping is corrected
**Then**:

**Previously Failing Test Files (must now pass):**
- `tests/api/test_auth.py` - 25 errors → 0 errors
- `tests/api/test_invitations.py` - 11 errors → 0 errors
- `tests/api/test_users.py` - 24 errors → 0 errors
- `tests/core/test_migrations.py` - 11 errors → 0 errors
- `tests/core/test_seeds.py` - 7 errors → 0 errors
- `tests/security/test_tenant_isolation.py` - 8 errors → 0 errors
- `tests/security/test_rls_policies.py` - 6 errors → 0 errors

**Success Criteria:**
- All tests in above files execute without event loop errors
- Tests may still fail due to logic issues (acceptable for this story)
- No `RuntimeError: Task got Future attached to a different loop`

### AC#4: Update Test Fixtures for Epic 3

**Given** Epic 3 will create new async tests
**When** fixture patterns are established
**Then**:

**Epic 3 Test Fixture Template:**
```python
@pytest_asyncio.fixture(scope="function")
async def test_company(test_user: User, db_session: AsyncSession):
    """Create test company with automatic cleanup"""
    company = Company(
        name="Test Company ABC",
        identifier="11.111.111-1",
        tenant_id=test_user.tenant_id,
    )
    db_session.add(company)
    await db_session.flush()
    await db_session.refresh(company)

    yield company
    # Cleanup via transaction rollback
```

**Documentation:**
- Update `docs/devops/testing/TESTING_STRATEGY.md` with async fixture patterns
- Add "Common Async Pitfalls" section
- Include event loop debugging guide

### AC#5: Verify CI Passes with Fixed Tests

**Given** tests are fixed locally
**When** changes are pushed to CI
**Then**:
- Backend CI workflow passes all async tests
- No event loop errors in CI logs
- Coverage increases (exact number TBD - coverage improvement is Story 3.0.2 scope)

## Tasks / Subtasks

### Task 1: Audit and Fix conftest.py Fixtures (AC: #1, #2)
- [ ] Review all async fixtures in `backend/tests/conftest.py`
- [ ] Identify fixtures with incorrect scoping
- [ ] Change `async_db_session_init` to function scope OR remove
- [ ] Ensure `db_session` fixture uses transaction rollback pattern
- [ ] Configure pytest.ini with `asyncio_default_fixture_loop_scope = function`
- [ ] Test fixture changes locally

### Task 2: Fix Auth Test Failures (AC: #3)
- [ ] Fix `tests/api/test_auth.py` (25 errors)
- [ ] Fix `tests/api/routes/test_login.py` (7 errors)
- [ ] Verify all auth tests pass locally
- [ ] Ensure no event loop errors

### Task 3: Fix Invitation & User Test Failures (AC: #3)
- [ ] Fix `tests/api/test_invitations.py` (11 errors)
- [ ] Fix `tests/api/routes/test_users.py` (24 errors)
- [ ] Fix `tests/api/test_users_rbac.py` (2 errors)
- [ ] Verify all user management tests pass locally

### Task 4: Fix Core & Security Test Failures (AC: #3)
- [ ] Fix `tests/core/test_migrations.py` (11 errors)
- [ ] Fix `tests/core/test_seeds.py` (7 errors)
- [ ] Fix `tests/security/test_tenant_isolation.py` (8 errors)
- [ ] Fix `tests/security/test_rls_policies.py` (6 errors)
- [ ] Fix `tests/security/test_jwt_tenant_enforcement.py` (3 errors)

### Task 5: Update Documentation (AC: #4)
- [ ] Update `docs/devops/testing/TESTING_STRATEGY.md`
- [ ] Add "Async Fixture Patterns" section
- [ ] Document event loop debugging steps
- [ ] Add Epic 3 fixture template examples

### Task 6: Verify CI Passes (AC: #5)
- [ ] Run full test suite locally
- [ ] Push changes and verify CI passes
- [ ] Check CI logs for any remaining event loop errors
- [ ] Verify coverage improvement (even if not to 70% yet)

## Dev Notes

### Event Loop Error Pattern

**Typical Error:**
```
RuntimeError: Task <Task pending name='Task-471' coro=<_wrap_asyncgen_fixture...> got Future <Future pending cb=[BaseProtocol._on_waiter_completed()]> attached to a different loop
```

**Cause:**
Fixture created with session-scoped event loop, but test uses function-scoped event loop.

**Solution:**
Use `scope="function"` for all async fixtures OR properly configure session-scoped event loops.

### Transaction Rollback Pattern (Recommended)

```python
@pytest_asyncio.fixture(scope="function")
async def db_session() -> AsyncSession:
    """Function-scoped DB session with automatic rollback"""
    async with async_session_maker() as session:
        async with session.begin():
            yield session
            await session.rollback()  # Each test gets clean slate
```

**Benefits:**
- Automatic cleanup
- Test isolation
- No need for manual cleanup scripts during tests
- Fast execution

### Files to Modify

**Primary:**
- `backend/tests/conftest.py` - Main fixture file
- `backend/pytest.ini` - pytest-asyncio configuration

**Test Files (fix imports and fixture usage):**
- `backend/tests/api/test_auth.py`
- `backend/tests/api/test_invitations.py`
- `backend/tests/api/routes/test_users.py`
- `backend/tests/api/routes/test_login.py`
- `backend/tests/core/test_migrations.py`
- `backend/tests/core/test_seeds.py`
- `backend/tests/security/test_tenant_isolation.py`
- `backend/tests/security/test_rls_policies.py`
- `backend/tests/security/test_jwt_tenant_enforcement.py`

### References

**pytest-asyncio Documentation:**
- https://pytest-asyncio.readthedocs.io/en/latest/reference/fixtures.html
- https://pytest-asyncio.readthedocs.io/en/latest/concepts.html#event-loop-scope

**Epic 2 Retrospective:**
- Action Item #7: Document async testing patterns
- Deliverable: `docs/devops/testing/TESTING_STRATEGY.md` (expand this)

**Story 3-0 CI Logs:**
- https://github.com/Brownbull/ayni/actions/runs/19487929262
- Shows exact event loop errors and affected tests

## Change Log

- **2025-11-19**: Story created to fix Epic 2 event loop issues discovered during Story 3-0 CI setup
- **Priority**: BLOCKER - Must complete before Story 3.1
- **Estimated Effort**: 4-6 hours (systematic fixture fixes)
