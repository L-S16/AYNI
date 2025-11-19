# Story 3.8: Refactor RLS Tests to Use Application Layer

Status: backlog

## Story

As a **developer**,
I want to refactor RLS tenant isolation tests to use the application layer (API endpoints),
So that RLS enforcement can be verified in tests without BYPASSRLS privilege issues.

## Context

**Source:** Story 3-0-5 RLS Investigation SPIKE (2025-11-19)

**Current State:**
- RLS implementation is **production-ready** and correctly configured
- RLS tests fail in test environment because `test_user` has BYPASSRLS privilege (required for test infrastructure)
- Direct database queries bypass RLS policies when user has BYPASSRLS
- Application layer RLS enforcement works correctly (verified via dependency injection in [deps.py](../../backend/app/api/deps.py))

**Why Refactor:**
- Current tests use direct database queries → bypassed by BYPASSRLS
- Application layer tests would use API endpoints → RLS enforced via dependency injection
- More realistic testing (tests how production actually works)
- Simpler than dual-database-user approach (Option C from Story 3-0-5)

**Priority:** End of Epic 3 (after Stories 3.1-3.7 complete)

## Acceptance Criteria

### AC#1: API-Based Cross-Tenant Access Tests

**Given** I have refactored RLS tests to use API endpoints
**When** Tenant A attempts to access Tenant B's data via API
**Then** The API returns 404 (not found) or 403 (forbidden)
**And** RLS policies block the access at the database level
**And** No BYPASSRLS privilege issues occur

**Success Criteria:**
- At least 5 cross-tenant isolation tests using API endpoints
- Tests create users via `/api/v1/auth/register`
- Tests authenticate via `/api/v1/login/access-token` to get JWT tokens
- Tests attempt cross-tenant access via company/location endpoints
- All tests verify RLS enforcement (not just application-layer authorization)

### AC#2: Multi-Tenant Test Scenarios

**Given** I have comprehensive API-based RLS tests
**When** Tests cover multiple tenant isolation scenarios
**Then** All scenarios verify RLS enforcement
**And** Tests pass consistently in CI/CD

**Test Scenarios:**
1. **Company Access:** Tenant A cannot GET Tenant B's company via `/api/v1/companies/{id}`
2. **Location Access:** Tenant A cannot GET Tenant B's locations via `/api/v1/locations/{id}`
3. **Company List:** GET `/api/v1/companies/` only returns current tenant's companies
4. **Location List:** GET `/api/v1/locations/` only returns current tenant's locations
5. **Company Creation:** POST `/api/v1/companies/` creates company with correct tenant_id
6. **Tenant Switching:** User switches tenants, sees different data sets

**Success Criteria:**
- 6+ test scenarios covering cross-tenant isolation
- Tests use realistic API workflows (register → login → query → verify)
- Tests verify both positive cases (can access own data) and negative cases (cannot access other tenant's data)

### AC#3: Legacy Direct DB Tests Documented

**Given** Some direct database RLS tests may still be useful
**When** I review existing test_tenant_isolation.py tests
**Then** I document which tests should remain vs. be replaced
**And** I add clear comments explaining BYPASSRLS limitations

**Success Criteria:**
- Documentation added to `tests/security/test_tenant_isolation.py` explaining BYPASSRLS
- Tests marked with `@pytest.mark.skip(reason="BYPASSRLS - use API tests instead")` if replaced
- OR tests updated with clear comments: "Expected to fail in test env due to BYPASSRLS"
- README or test documentation references application layer tests as source of truth

## Tasks / Subtasks

### Task 1: Create API-Based Test Infrastructure
- [ ] Create `tests/security/test_rls_api_isolation.py` for new tests
- [ ] Add helper functions to create test tenants via API
- [ ] Add helper functions to authenticate users and get JWT tokens
- [ ] Add helper to attempt cross-tenant access and verify 404/403
- **Estimated:** 2 hours

### Task 2: Implement Company Isolation Tests
- [ ] Test: Tenant A cannot access Tenant B's company (GET by ID)
- [ ] Test: Tenant A's company list only shows their companies
- [ ] Test: Tenant A cannot create company with different tenant_id (if attempted)
- [ ] Test: Tenant switching shows correct company set
- **Estimated:** 2 hours

### Task 3: Implement Location Isolation Tests
- [ ] Test: Tenant A cannot access Tenant B's location (GET by ID)
- [ ] Test: Tenant A's location list only shows their locations
- [ ] Test: Locations filtered by tenant's companies only
- **Estimated:** 1.5 hours

### Task 4: Document Legacy Tests
- [ ] Review existing `test_tenant_isolation.py` direct DB tests
- [ ] Add BYPASSRLS documentation to test file header
- [ ] Mark replaced tests with `@pytest.mark.skip` or clear comments
- [ ] Update [RLS_TEST_STATUS.md](../../backend/docs/RLS_TEST_STATUS.md) to reference new API tests
- **Estimated:** 1 hour

### Task 5: Verify in CI/CD
- [ ] Run new API tests locally
- [ ] Run new API tests in CI/CD
- [ ] Confirm all tests pass (no BYPASSRLS issues)
- [ ] Update [epic-3-testing-gates.md](../epic-3-testing-gates.md) with new test status
- **Estimated:** 1.5 hours

## Dev Notes

### Test User Already Exists

The application already has a test user for RLS testing:
- **Email:** khujta@gmail.com
- **Password:** password.123
- **Role:** MANAGER
- **Created in:** [db.py:92-110](../../backend/app/core/db.py#L92-L110)

This user can be used for API-based testing.

### Example Test Structure

```python
import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_cross_tenant_company_access_blocked(async_client: AsyncClient):
    """Verify Tenant A cannot access Tenant B's company via API."""

    # Create Tenant A user and company
    response = await async_client.post("/api/v1/auth/register",
        json={"email": "tenant_a@example.com", "password": "password123"})
    assert response.status_code == 201

    # Login as Tenant A
    response = await async_client.post("/api/v1/login/access-token",
        data={"username": "tenant_a@example.com", "password": "password123"})
    token_a = response.json()["access_token"]

    # Create company as Tenant A
    response = await async_client.post("/api/v1/companies/",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"name": "Company A", "country": "CL"})
    company_a_id = response.json()["id"]

    # Create Tenant B user
    response = await async_client.post("/api/v1/auth/register",
        json={"email": "tenant_b@example.com", "password": "password123"})

    # Login as Tenant B
    response = await async_client.post("/api/v1/login/access-token",
        data={"username": "tenant_b@example.com", "password": "password123"})
    token_b = response.json()["access_token"]

    # Attempt to access Company A as Tenant B (should fail)
    response = await async_client.get(f"/api/v1/companies/{company_a_id}",
        headers={"Authorization": f"Bearer {token_b}"})

    # RLS blocks access - expect 404 (not found) or 403 (forbidden)
    assert response.status_code in [404, 403], (
        f"Tenant B accessed Tenant A's company! "
        f"Expected 404/403, got {response.status_code}"
    )
```

### Benefits Over Direct DB Tests

1. **No BYPASSRLS issues** - Application layer enforces RLS via dependency injection
2. **More realistic** - Tests how production actually works
3. **Simpler** - No dual-database-user infrastructure needed
4. **Better coverage** - Tests both RLS policies AND application authorization logic

## Definition of Done

- [ ] All 5 tasks complete (API infrastructure, company tests, location tests, documentation, CI verification)
- [ ] At least 6 API-based RLS isolation tests passing
- [ ] Tests run successfully in CI/CD
- [ ] Legacy direct DB tests documented or marked as skipped
- [ ] [RLS_TEST_STATUS.md](../../backend/docs/RLS_TEST_STATUS.md) updated to reference new tests
- [ ] Story marked as "done" in sprint-status.yaml

## Change Log

- **2025-11-19**: Story created as follow-up to Story 3-0-5 (RLS investigation SPIKE)
- **Priority:** End of Epic 3 (after Stories 3.1-3.7)
- **Type:** Test Refactoring (technical debt/quality improvement)
- **Estimated Effort:** 8-12 hours (based on Story 3-0-5 analysis)
- **Deferred from:** Immediate implementation (would block Epic 3 features)
- **Scheduled for:** End of Epic 3 (Story 3-8 or equivalent)
