# Epic 3: Testing Gates & Acceptance Criteria

**Epic:** Company & Multi-Location Management
**Created:** 2025-11-19 (Correct-course workflow)
**Purpose:** Define clear testing expectations for Epic 3 story completion

---

## Testing Philosophy for Epic 3

**Strategy:** Minimal viable CI/CD (Option B)
- Fix blocking security issues before building features
- Expand test coverage as features are added
- Defer nice-to-have tests (e.g., informational headers) to post-MVP
- Maintain existing test pass rates while adding new feature tests

**Key Principle:** Security tests (RLS isolation) MUST pass before multi-tenant features are built

---

## Testing Gates

### Gate 1: Epic 3 Entry (Before Story 3.1)

**When:** Before starting Story 3.1 (Company creation flow)

**Required Tests:**
- ✅ Security Audit Tests: **100% pass rate (7/7 tests)**
  - `test_tenant_b_cannot_access_tenant_a_companies`
  - `test_direct_database_query_bypassing_application`
  - `test_rls_context_switching`
  - `test_helper_function_attempt_cross_tenant_query`
  - `test_no_bypass_rls_grants_exist`
  - `test_connection_pool_issue`
  - `test_jwt_with_invalid_signature_rejected`

**Rationale:** Multi-tenant isolation is THE core security requirement. Cannot build company/location features without verified tenant isolation.

**Blocking Story:** Story 3-0-5 (RLS Investigation SPIKE) must complete with GO decision and Story 3-0-6 (Fix RLS Tests) must pass all security tests.

**Current Status:** ❌ BLOCKED (0/7 tests passing as of 2025-11-19)

---

### Gate 2: Mid-Epic Check (After Story 3.3)

**When:** After completing Story 3.3 (Multi-location management)

**Required Tests:**
- ✅ Company CRUD Tests: **90% pass rate**
  - Company creation (with RUT validation for Chile)
  - Company retrieval (RLS-filtered)
  - Company updates
  - Company deletion (soft delete)

- ✅ Location CRUD Tests: **90% pass rate**
  - Location creation (linked to company)
  - Location retrieval (RLS-filtered)
  - Location updates
  - Location deletion
  - Primary location designation

- ✅ Existing Tests Maintained: **Current pass rates preserved**
  - User CRUD: 90.9% (10/11 tests)
  - OAuth: 37.5% (3/8 tests)
  - Rate Limiting: 27.0% (10/37 tests)

**Rationale:** Verify core company and location CRUD operations work correctly before proceeding to advanced features (company switcher, settings).

**Current Status:** N/A (Not yet started)

---

### Gate 3: Epic 3 Completion (After Story 3.7)

**When:** Before marking Epic 3 as "done"

**Required Tests:**
- ✅ All Epic 3 Feature Tests: **80% pass rate**
  - Company creation + first location
  - Playground demo company auto-creation
  - Multi-location management
  - Company switcher for multi-company users
  - Company settings management
  - Chilean RUT validation and display
  - Frontend company/location UI

- ✅ Security Audit Tests: **100% pass rate maintained**
  - All 7 RLS tests continue passing

- ✅ Overall Test Coverage: **≥70%**
  - Current: 67.7%
  - Gap: +2.3 percentage points expected from Epic 3 features

**Rationale:** Ensure all Epic 3 features are tested and security remains intact.

**Current Status:** N/A (Not yet started)

---

### Continuous: Every Commit

**Required:** Existing test pass rates maintained or improved

**Tests:**
- User CRUD: 90.9% (10/11 tests) - Current baseline
- OAuth: 37.5% (3/8 tests) - Current baseline
- Rate Limiting: 27.0% (10/37 tests) - Current baseline
- Security Audit: 100% (7/7 tests) - Target baseline after Gate 1

**Rationale:** No regressions allowed. Existing functionality must remain working while building new features.

---

## Deferred Tests (Post-MVP)

These tests are NOT required for Epic 3 completion:

### Story 3-0-4: SlowAPI Rate Limit Headers
- **Status:** Deferred to post-MVP
- **Reason:** Informational headers only, core rate limiting works
- **Failing Tests:** 14 header-related assertions
- **Priority:** LOW
- **Decision Source:** Correct-course workflow (2025-11-19)

### Email Verification Tests (AC#4 from Story 3-0-3)
- **Status:** Deferred to Epic 3 or when email features added
- **Reason:** Email verification may be implemented/modified during Epic 3
- **Failing Tests:** 8 email verification tests
- **Priority:** MEDIUM (defer until Epic 3 email features are designed)

### Event Loop Cleanup Errors
- **Status:** Accepted as known limitation
- **Reason:** Tests PASS functionally but error during teardown (infrastructure issue similar to Story 3-0-1 scope)
- **Affected Tests:** ~30 tests with RuntimeError in fixture setup/teardown
- **Priority:** LOW (fix if CI becomes unstable, otherwise defer)

---

## Test Execution Commands

**Run Security Audit Tests (Gate 1):**
```bash
pytest tests/security/test_tenant_isolation.py -v
```

**Run Company CRUD Tests (Gate 2):**
```bash
pytest tests/crud/test_company.py -v
pytest tests/api/test_companies.py -v
```

**Run Location CRUD Tests (Gate 2):**
```bash
pytest tests/crud/test_location.py -v
pytest tests/api/test_locations.py -v
```

**Run All Epic 3 Feature Tests (Gate 3):**
```bash
pytest tests/ -k "company or location" -v
```

**Check Test Coverage (Gate 3):**
```bash
pytest --cov=app --cov-report=term --cov-report=json
# Target: ≥70%
```

---

## Gate Enforcement

**Story Definition of Done:** Each Epic 3 story MUST include:
1. Feature implementation complete
2. Feature tests written and passing (≥90% for that feature)
3. No regressions in existing tests (continuous gate maintained)
4. Security tests continue passing (if applicable)

**Epic Definition of Done:** Epic 3 MUST meet:
1. All 7 stories (3.1-3.7) completed
2. Gate 1: ✅ PASSED (100% security tests)
3. Gate 2: ✅ PASSED (90% company/location CRUD tests)
4. Gate 3: ✅ PASSED (80% all Epic 3 tests, 70% coverage)

---

## Gate Status Tracker

**How to use:** Update this table after each story completion to track Epic 3 testing progress.

| Gate | Status | Last Verified | Pass Rate | Notes |
|------|--------|---------------|-----------|-------|
| **Gate 1: Epic Entry** | ❌ BLOCKED | 2025-11-19 | 0/7 (0%) | RLS security tests failing. Story 3-0-5 (SPIKE) in progress to investigate. BLOCKING Story 3.1 |
| **Gate 2: Mid-Epic** | 🔵 NOT STARTED | N/A | N/A | Pending Stories 3.1-3.3 completion |
| **Gate 3: Epic Complete** | 🔵 NOT STARTED | N/A | N/A | Pending Epic 3 completion (all 7 stories) |
| **Continuous: User CRUD** | ✅ PASSING | 2025-11-19 | 10/11 (90.9%) | Baseline maintained |
| **Continuous: OAuth** | ✅ PASSING | 2025-11-19 | 3/8 (37.5%) | Baseline maintained |
| **Continuous: Rate Limiting** | ✅ PASSING | 2025-11-19 | 10/37 (27.0%) | Baseline maintained |

**Status Legend:**
- ✅ PASSING - Gate requirements met
- ❌ BLOCKED - Gate requirements not met, blocking progress
- ⚠️ AT RISK - Pass rate dropping, action needed
- 🔵 NOT STARTED - Gate not yet applicable

**Update Instructions:**
1. After Story 3-0-5/3-0-6 completes → Update Gate 1 status (target: 7/7 tests = 100%)
2. After each Epic 3 story completes → Update Continuous gates (check for regressions)
3. After Story 3.3 → Verify and update Gate 2 (target: 90% company/location tests)
4. After Story 3.7 → Verify and update Gate 3 (target: 80% all tests + 70% coverage)

---

## Decision History

**2025-11-19:** Correct-course workflow established testing gates
- **Decision:** Option B (Minimal viable CI/CD, expand as epics add features)
- **Rationale:** Fix blocking security issues, defer nice-to-have tests
- **Approved by:** Gabe (Scrum Master)

---

**Last Updated:** 2025-11-19
