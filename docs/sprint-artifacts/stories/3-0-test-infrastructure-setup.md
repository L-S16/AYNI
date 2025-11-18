# Story 3.0: Test Infrastructure Setup for Company & Location Management

Status: ready-for-dev

## Story

As a **developer**,
I want cleanup scripts and test infrastructure ready before Epic 3 feature development,
so that we can test company and location management features without database pollution.

## Context

This story is a **BLOCKER for Epic 3** based on lessons learned from Epic 2:
- Epic 2 retrospective Action Item #3: Create cleanup scripts BEFORE feature development
- Lesson: Database pollution blocked effective testing until cleanup scripts existed
- Pattern established in Story 2.9: Pattern-based cleanup with safety validations

**Critical Learning from Epic 2:**
> "We had to conceive the cleanup process for the database. We didn't plan for that either so we should keep in mind that for any testing in the future we also need to have cleanup procedures in place so we don't clutter the database."
> - Gabe, Epic 2 Retrospective

This story MUST be completed before Story 3.1 (Company Creation) starts.

## Acceptance Criteria

### AC#1: Company & Location Cleanup Scripts

**Given** Epic 3 will create companies and locations during testing
**When** cleanup scripts are created
**Then** the following scripts exist and work:

**Pattern-Based Cleanup Script** (`scripts/cleanup_epic3_test_data.py`):
- Delete companies matching test patterns:
  - Names containing: "Test", "Demo", "Example", "Prueba"
  - Companies with identifiers: "11.111.111-1", "99.999.999-9" (test RUTs)
  - Companies created by test users (@example.com emails)
- Delete locations belonging to test companies (cascade)
- Delete orphaned locations without companies
- Preserve production test user's company (brownbullforest@gmail.com)
- Dry-run mode with detailed preview
- Transaction-wrapped with rollback on error
- Safety threshold: Abort if >50% of companies match patterns
- Generate timestamped report in `scripts/cleanup_reports/`

**Test Suite Cleanup** (`scripts/cleanup_epic3_test_suite.py`):
- Specifically for pytest test runs
- Delete companies created during test execution
- Pattern: Companies owned by @example.com users
- Fast execution for CI/CD integration
- Silent mode for automated runs

### AC#2: Test Fixtures for Company & Location Testing

**Given** developers need to test company/location features
**When** test fixtures are created
**Then** the following fixtures are available:

**Company Test Fixtures** (`backend/tests/fixtures/companies.py`):
```python
@pytest_asyncio.fixture
async def test_company(test_user, db_session):
    """Create a test company with cleanup"""
    company = await create_company(
        name="Test Company ABC",
        identifier="11.111.111-1",  # Test RUT
        owner_id=test_user.id,
        session=db_session
    )
    yield company
    # Cleanup handled by transaction rollback
```

**Location Test Fixtures** (`backend/tests/fixtures/locations.py`):
```python
@pytest_asyncio.fixture
async def test_location(test_company, db_session):
    """Create a test location with cleanup"""
    location = await create_location(
        company_id=test_company.id,
        name="Test Store #1",
        address="123 Test St",
        session=db_session
    )
    yield location
```

**Multi-Company Test Setup**:
- Fixture for user with multiple companies
- Fixture for company with multiple locations
- Fixture for company switcher testing

### AC#3: RLS (Row Level Security) Test Utilities

**Given** Epic 3 uses RLS for tenant isolation
**When** RLS test utilities are created
**Then** developers can:

**RLS Context Testing** (`backend/tests/utils/rls_helpers.py`):
```python
async def set_rls_context(session, tenant_id):
    """Set RLS context for testing tenant isolation"""
    await session.execute(
        text("SET app.current_tenant = :tenant_id"),
        {"tenant_id": str(tenant_id)}
    )

async def verify_tenant_isolation(session, tenant_id, other_tenant_id):
    """Verify data isolation between tenants"""
    # Test that tenant can't see other tenant's data
```

**RLS Test Patterns**:
- Test company creation sets correct tenant_id
- Test company switcher updates RLS context
- Test cross-tenant data isolation
- Test RLS policies on companies and locations tables

### AC#4: Test Data Generators

**Given** developers need realistic test data
**When** data generators are created
**Then** the following are available:

**Company Data Generator** (`backend/tests/factories/company_factory.py`):
- Generate valid Chilean RUTs with correct check digits
- Generate random company names (industries)
- Generate test vs production patterns
- Support for batch generation

**Location Data Generator** (`backend/tests/factories/location_factory.py`):
- Generate realistic Chilean addresses
- Generate store names with numbering
- Support primary/secondary locations
- Batch generation for multi-location testing

### AC#5: Integration with CI/CD

**Given** tests run in CI/CD pipeline
**When** cleanup is integrated
**Then**:
- GitHub Actions workflow includes cleanup step
- Tests run with clean database state
- Cleanup reports saved as artifacts
- No test data persists between runs
- Production data (if any) is protected

### AC#6: Documentation & Developer Guide

**Given** developers need to understand test infrastructure
**When** documentation is created
**Then** the following exists:

**Testing Guide** (`docs/TESTING_EPIC3.md`):
- How to use cleanup scripts
- When to run cleanup (before/after testing)
- Test fixture usage examples
- RLS testing patterns
- Common pitfalls and solutions
- Pattern examples for safe test data

## Tasks / Subtasks

### Task 1: Create Cleanup Scripts (AC: #1)
- [ ] Create `scripts/cleanup_epic3_test_data.py` with pattern-based deletion
- [ ] Create `scripts/cleanup_epic3_test_suite.py` for pytest runs
- [ ] Add company/location specific patterns
- [ ] Implement cascade deletion logic
- [ ] Add safety validations and thresholds
- [ ] Test scripts locally with sample data

### Task 2: Create Test Fixtures (AC: #2)
- [ ] Create `backend/tests/fixtures/companies.py`
- [ ] Create `backend/tests/fixtures/locations.py`
- [ ] Implement async fixtures with proper cleanup
- [ ] Add multi-company/location fixtures
- [ ] Test fixtures with sample tests

### Task 3: Create RLS Test Utilities (AC: #3)
- [ ] Create `backend/tests/utils/rls_helpers.py`
- [ ] Implement RLS context setter
- [ ] Implement tenant isolation verifier
- [ ] Create RLS test patterns
- [ ] Document RLS testing approach

### Task 4: Create Test Data Generators (AC: #4)
- [ ] Create `backend/tests/factories/company_factory.py`
- [ ] Create `backend/tests/factories/location_factory.py`
- [ ] Implement RUT generation algorithm
- [ ] Add realistic data patterns
- [ ] Test generators with sample data

### Task 5: Integrate with CI/CD (AC: #5)
- [ ] Update GitHub Actions workflow
- [ ] Add cleanup step to test job
- [ ] Configure artifact saving
- [ ] Test in CI environment
- [ ] Verify production data protection

### Task 6: Create Documentation (AC: #6)
- [ ] Write `docs/TESTING_EPIC3.md`
- [ ] Include code examples
- [ ] Document patterns and anti-patterns
- [ ] Add troubleshooting section
- [ ] Link from main testing docs

## Dev Notes

### Technical Implementation Details

**Chilean RUT Validation Algorithm:**
```python
def validate_rut(rut: str) -> bool:
    """Validate Chilean RUT with check digit"""
    # Remove dots and dash
    clean_rut = rut.replace(".", "").replace("-", "")
    if len(clean_rut) < 2:
        return False

    body = clean_rut[:-1]
    dv = clean_rut[-1].upper()

    # Calculate check digit
    suma = 0
    multiplo = 2

    for i in reversed(body):
        suma += int(i) * multiplo
        multiplo += 1
        if multiplo > 7:
            multiplo = 2

    expected_dv = 11 - (suma % 11)

    if expected_dv == 11:
        expected_dv = "0"
    elif expected_dv == 10:
        expected_dv = "K"
    else:
        expected_dv = str(expected_dv)

    return dv == expected_dv
```

**Test RUTs to Use:**
- `11.111.111-1` - Valid test RUT
- `99.999.999-9` - Valid test RUT
- `12.345.678-5` - Valid test RUT
- Production: Real RUTs only

### Learnings from Epic 2

**From Story 2.9 (Database Cleanup)**:
- Pattern-based deletion is safer than ID-based
- Always include dry-run mode
- Transaction wrapping prevents partial cleanup
- Safety thresholds prevent accidental mass deletion
- Timestamped reports provide audit trail
- Console output for local testing visibility

**From Epic 2 Retrospective:**
- Cleanup scripts MUST exist before feature development
- Test infrastructure is part of the feature, not optional
- Database pollution blocks effective testing
- Pattern-based approach scales better than hardcoded values

[Source: stories/2-9-database-cleanup-and-email-provider-consolidation.md#Completion-Notes]
[Source: docs/sprint-artifacts/retrospectives/epic-2-retro-2025-11-18.md#LESSON-2]

### Project Structure Notes

**New Directories to Create:**
- `backend/tests/fixtures/` - Shared test fixtures
- `backend/tests/factories/` - Data generators
- `backend/tests/utils/` - Test utilities (RLS helpers)
- `scripts/cleanup_reports/` - Cleanup execution reports

**Pattern Alignment:**
- Follow Story 2.9 cleanup script patterns
- Use async/await consistently (codebase standard)
- Transaction wrapping for all database operations
- Comprehensive logging and reporting

### References

- Epic 2 Retrospective Action Item #3: [Source: docs/sprint-artifacts/retrospectives/epic-2-retro-2025-11-18.md#ACTION-ITEM-3]
- Story 2.9 Cleanup Implementation: [Source: stories/2-9-database-cleanup-and-email-provider-consolidation.md]
- Epic 3 Requirements: [Source: docs/epics.md#Epic-3]
- RLS Architecture: [Source: docs/architecture/architecture-decision-records-adrs.md#ADR-002]

## Dev Agent Record

### Context Reference

- docs/sprint-artifacts/stories/3-0-test-infrastructure-setup.context.xml

### Agent Model Used

<!-- Will be filled by dev agent -->

### Debug Log References

<!-- Will be filled during implementation -->

### Completion Notes List

<!-- Will be filled during implementation -->

### File List

<!-- Will be filled during implementation -->

## Senior Developer Review (AI)

<!-- Review section will be added by code-review workflow -->

## Change Log

- **2025-11-18**: Story created as Epic 3 blocker from Epic 2 retrospective Action Item #3
- **Priority**: BLOCKER - Must complete before Story 3.1
- **Owner**: Charlie (from retrospective assignment)
