# Story 3.0.2: Improve Test Coverage to 70%

Status: ready-for-dev

## Story

As a **developer**,
I want test coverage to reach 70% minimum,
so that we have confidence in code quality before Epic 3 feature development.

## Context

**Current Coverage:** 56% (from Story 3-0 CI runs)
**Target Coverage:** 70% (CI threshold)

**Coverage Gap:** 14% (approximately 60-80 additional tests needed)

**Note:** This story assumes Story 3.0.1 (Fix Event Loop Issues) is completed first, as many failing tests currently skew coverage numbers.

**Why 70%?**
- Industry standard for production applications
- Covers critical paths and business logic
- Allows some flexibility for UI/boilerplate code
- Balances test maintenance vs. code confidence

## Acceptance Criteria

### AC#1: Identify Coverage Gaps

**Given** current coverage is 56%
**When** coverage report is analyzed
**Then**:

**Coverage Analysis:**
- Generate detailed coverage report with line-by-line gaps
- Identify modules with <50% coverage (high priority)
- Identify critical business logic with <80% coverage
- Document uncovered code paths

**Deliverable:**
```
coverage-analysis-report.md with:
- Module breakdown (% coverage per file)
- Critical gaps (auth, RBAC, RLS, multi-tenant)
- Non-critical gaps (boilerplate, UI helpers)
- Recommended test priorities
```

### AC#2: Write Tests for Critical Business Logic

**Given** business logic has coverage gaps
**When** tests are written
**Then**:

**High Priority Modules (must reach 80%+ coverage):**
- `app/api/v1/endpoints/auth.py` - Authentication flows
- `app/core/security/rbac.py` - Role-based access control
- `app/core/db.py` - Database and RLS functions
- `app/crud/user.py` - User CRUD operations
- `app/models/user.py` - User model business logic

**Medium Priority Modules (must reach 70%+ coverage):**
- `app/api/v1/endpoints/users.py` - User management
- `app/api/v1/endpoints/items.py` - Item management
- `app/core/config.py` - Configuration validation
- `app/utils.py` - Utility functions

### AC#3: Write Tests for Edge Cases

**Given** critical code paths lack edge case testing
**When** edge case tests are added
**Then**:

**Authentication Edge Cases:**
- Expired tokens
- Invalid signatures
- Missing claims
- Tampered payloads
- Refresh token rotation edge cases

**RBAC Edge Cases:**
- User with no roles
- User with multiple conflicting roles
- Role inheritance edge cases
- Permission boundary tests

**Multi-Tenant Edge Cases:**
- Cross-tenant access attempts
- Missing tenant context
- Tenant switching edge cases
- Orphaned data scenarios

### AC#4: Fix Failing Tests That Affect Coverage

**Given** some tests fail and aren't counted in coverage
**When** tests are fixed
**Then**:

**Focus Areas (from Story 3-0 CI logs):**
- `tests/test_oauth.py` - 4 failures
- `tests/test_rls_tenant_isolation.py` - 7 failures
- `tests/api/test_email_verification.py` - 8 failures
- `tests/api/test_rate_limiting.py` - 13 failures
- `tests/crud/test_user.py` - 9 failures
- `tests/utils/test_email_providers.py` - 4 failures

**Success Criteria:**
- All tests pass or are properly skipped with reason
- No test failures that prevent coverage calculation
- Coverage includes all executed test code

### AC#5: Achieve 70% Overall Coverage in CI

**Given** tests are written and passing
**When** CI runs with coverage
**Then**:

**CI Coverage Requirements:**
- Overall coverage ≥ 70%
- No critical modules < 50% coverage
- Coverage report uploaded to Codecov
- Coverage trend shows improvement

**Backend CI Workflow:**
```yaml
- name: Run tests with coverage
  run: |
    cd backend
    uv run pytest --cov=app --cov-report=xml --cov-report=term --cov-fail-under=70
```

### AC#6: Document Coverage Strategy

**Given** developers need guidance on coverage
**When** coverage documentation is written
**Then**:

**Update `docs/devops/testing/TESTING_STRATEGY.md`:**
- Coverage targets by module type
- What to test vs. what to skip
- How to run coverage locally
- How to interpret coverage reports
- Coverage-driven development workflow

**Coverage Guidelines:**
- Business logic: 80%+ coverage
- API endpoints: 70%+ coverage
- Utility functions: 70%+ coverage
- Models: 60%+ coverage (focus on methods, not properties)
- Config/setup: 50%+ coverage

## Tasks / Subtasks

### Task 1: Generate Coverage Analysis (AC: #1)
- [ ] Run coverage locally with detailed report
- [ ] Identify modules below 50% coverage
- [ ] Identify critical business logic gaps
- [ ] Create `coverage-analysis-report.md`
- [ ] Prioritize test writing tasks

### Task 2: Write Tests for Auth & Security (AC: #2, #3)
- [ ] Write auth edge case tests (expired tokens, invalid signatures)
- [ ] Write RBAC edge case tests (no roles, multiple roles)
- [ ] Write RLS edge case tests (cross-tenant, missing context)
- [ ] Increase `app/core/security/rbac.py` to 80%+ coverage
- [ ] Increase `app/api/v1/endpoints/auth.py` to 80%+ coverage

### Task 3: Write Tests for CRUD Operations (AC: #2)
- [ ] Write user CRUD tests (create, read, update, delete)
- [ ] Write item CRUD tests
- [ ] Write tenant CRUD tests
- [ ] Increase `app/crud/user.py` to 80%+ coverage
- [ ] Test cascade deletions and constraints

### Task 4: Fix Failing Tests (AC: #4)
- [ ] Fix `tests/test_oauth.py` failures (4 tests)
- [ ] Fix `tests/test_rls_tenant_isolation.py` failures (7 tests)
- [ ] Fix `tests/api/test_email_verification.py` failures (8 tests)
- [ ] Fix `tests/api/test_rate_limiting.py` failures (13 tests)
- [ ] Fix `tests/crud/test_user.py` failures (9 tests)

### Task 5: Verify 70% Coverage in CI (AC: #5)
- [ ] Run full test suite locally with coverage
- [ ] Verify overall coverage ≥ 70%
- [ ] Push changes to CI
- [ ] Verify CI coverage check passes
- [ ] Check Codecov report

### Task 6: Document Coverage Strategy (AC: #6)
- [ ] Update `docs/devops/testing/TESTING_STRATEGY.md`
- [ ] Add coverage targets by module type
- [ ] Document local coverage workflow
- [ ] Add coverage interpretation guide

## Dev Notes

### Current Coverage Breakdown (from Story 3-0)

**Overall:** 56%

**Likely Coverage by Module (estimated from CI logs):**
- Auth/Security: ~60% (needs edge cases)
- CRUD operations: ~50% (needs basic tests)
- API endpoints: ~65% (needs error handling tests)
- Models: ~70% (mostly covered by integration tests)
- Utilities: ~40% (needs dedicated tests)

### Running Coverage Locally

```bash
# Full coverage report
cd backend
uv run pytest --cov=app --cov-report=html --cov-report=term

# Open HTML report
open htmlcov/index.html  # macOS
xdg-open htmlcov/index.html  # Linux

# Coverage for specific module
uv run pytest tests/api/ --cov=app/api --cov-report=term

# Show missing lines
uv run pytest --cov=app --cov-report=term-missing
```

### What to Test

**High Value Tests:**
- Authentication flows (login, register, OAuth)
- Authorization checks (RBAC, permissions)
- Multi-tenant isolation (RLS policies)
- Data validation (Pydantic models)
- Business logic (CRUD operations)
- Error handling (400, 401, 403, 404, 500)

**Low Value Tests (skip or deprioritize):**
- Boilerplate code (getters/setters)
- Third-party library wrappers (unless complex logic)
- Database model properties (auto-generated)
- Simple utility functions (one-liners)

### Coverage Calculation

**To reach 70% from 56% (14% gap):**

Assuming ~5000 lines of code in `app/`:
- Current: 2800 lines covered (56%)
- Target: 3500 lines covered (70%)
- **Need to cover: 700 additional lines**

**Estimated test count:** 60-80 new tests (averaging 10 lines of code covered per test)

### Dependencies

**Must complete first:**
- Story 3.0.1 (Fix Event Loop Issues) - Many failing tests skew coverage

**Can run in parallel with:**
- Story 3.0.3 (Fix Specific RLS/Rate Limiting Tests) - Different focus areas

### References

- **Story 3-0 CI Logs:** https://github.com/Brownbull/ayni/actions/runs/19487929262
- **pytest-cov Documentation:** https://pytest-cov.readthedocs.io/
- **Coverage.py Guide:** https://coverage.readthedocs.io/
- **Epic 2 Retrospective:** Testing lessons learned

## Dev Agent Record

### Context Reference
- Context file: `docs/sprint-artifacts/stories/3-0-2-improve-test-coverage-to-70-percent.context.xml`
- Generated: 2025-11-19
- Contains: Documentation artifacts, code references, dependencies, testing standards, and test ideas

## Change Log

- **2025-11-19**: Story created to improve coverage from 56% to 70% before Epic 3
- **2025-11-19**: Context file generated with comprehensive testing artifacts and guidance
- **Priority**: HIGH - Should complete before Story 3.1 for code confidence
- **Estimated Effort**: 8-12 hours (writing ~70 tests)
- **Dependency**: Story 3.0.1 must complete first (event loop fixes)
