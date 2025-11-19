# Testing Guide for Epic 3 - Company & Location Management

**Document Version:** 1.0
**Date:** 2025-11-18
**Epic:** Epic 3 - Company & Multi-Location Management
**Story:** 3-0 - Test Infrastructure Setup

---

## Table of Contents

1. [Overview](#overview)
2. [Cleanup Scripts](#cleanup-scripts)
3. [Test Fixtures](#test-fixtures)
4. [RLS Test Utilities](#rls-test-utilities)
5. [Test Data Generators](#test-data-generators)
6. [Testing Patterns](#testing-patterns)
7. [Common Pitfalls](#common-pitfalls)
8. [CI/CD Integration](#cicd-integration)
9. [Troubleshooting](#troubleshooting)

---

## Overview

This guide provides comprehensive documentation for testing Epic 3 features (companies and locations) without database pollution. All infrastructure follows async/await patterns and includes proper cleanup mechanisms.

###Key Principles

- **Pattern-based test data**: Use Test, Demo, Example, Prueba in names
- **Test RUT identifiers**: 11.111.111-1, 99.999.999-9, 12.345.678-5
- **Test user emails**: *@example.com (excludes brownbullforest@gmail.com)
- **Transaction rollback**: Test fixtures clean up automatically
- **RLS context**: Always set tenant context for tenant-scoped operations

### Quick Reference

| Component | File Path | Purpose |
|-----------|-----------|---------|
| Cleanup (Pattern-based) | `backend/scripts/cleanup_epic3_test_data.py` | Manual cleanup with safety thresholds |
| Cleanup (Test Suite) | `backend/scripts/cleanup_epic3_test_suite.py` | Fast CI/CD cleanup |
| Company Fixtures | `backend/tests/fixtures/companies.py` | Test company creation |
| Location Fixtures | `backend/tests/fixtures/locations.py` | Test location creation |
| RLS Helpers | `backend/tests/utils/rls_helpers.py` | Tenant isolation testing |
| Company Factory | `backend/tests/factories/company_factory.py` | Chilean RUT generation |
| Location Factory | `backend/tests/factories/location_factory.py` | Chilean address generation |

---

## Cleanup Scripts

### Pattern-Based Cleanup Script

**File:** `backend/scripts/cleanup_epic3_test_data.py`

**Purpose:** Remove companies and locations matching test patterns with safety validations.

**Usage:**

```bash
# Preview what will be deleted (recommended first)
uv run python scripts/cleanup_epic3_test_data.py --dry-run

# Execute cleanup
uv run python scripts/cleanup_epic3_test_data.py
```

**Features:**

- ✅ Pattern matching: Test, Demo, Example, Prueba in company names
- ✅ Test RUT detection: 11.111.111-1, 99.999.999-9, 12.345.678-5
- ✅ Test user companies: @example.com owners (preserves brownbullforest@gmail.com)
- ✅ Cascade deletion: Locations deleted with companies
- ✅ Orphaned cleanup: Locations without companies
- ✅ Safety threshold: Aborts if >50% of companies match
- ✅ Transaction-wrapped: Rollback on error
- ✅ Timestamped reports: Saved to `scripts/cleanup_reports/`

**Example Output:**

```
🔍 Current database state:
  - Total companies: 10
  - Total locations: 25

🎯 Test data identified:
  - Companies matching patterns: 5
  - Locations (cascade deletion): 12
  - Orphaned locations: 2

📋 Companies to be deleted:
  - ID: 3, Name: Test Company ABC, Identifier: 11.111.111-1
  - ID: 7, Name: Demo Restaurante, Identifier: 99.999.999-9
  ...

🧹 Starting cleanup...
  ✅ Deleted 12 locations (cascade)
  ✅ Deleted 2 orphaned locations
  ✅ Deleted 5 test companies

✨ Cleanup complete!
  - Remaining companies: 5
  - Remaining locations: 11
  - Report saved: scripts/cleanup_reports/cleanup_epic3_20251118_143052.txt
```

### Test Suite Cleanup Script

**File:** `backend/scripts/cleanup_epic3_test_suite.py`

**Purpose:** Fast cleanup for CI/CD integration after pytest runs.

**Usage:**

```bash
# Normal mode (verbose output)
uv run python scripts/cleanup_epic3_test_suite.py

# Silent mode for CI/CD
uv run python scripts/cleanup_epic3_test_suite.py --silent
```

**Features:**

- ✅ Fast execution optimized for CI/CD
- ✅ Targets @example.com test users' companies only
- ✅ Silent mode for automated pipelines
- ✅ Transaction-wrapped with rollback
- ✅ Production data protection

**When to Use:**

- After running pytest test suite
- In CI/CD pipelines (automated)
- Before starting new test runs
- After manual testing in development

---

## Test Fixtures

### Company Fixtures

**File:** `backend/tests/fixtures/companies.py`

**Available Fixtures:**

#### `test_company`

Creates a single test company with test RUT.

```python
@pytest.mark.asyncio
async def test_something(test_company: Company):
    assert test_company.name == "Test Company ABC"
    assert test_company.identifier == "11.111.111-1"
    assert test_company.country == "Chile"
```

#### `test_company_with_user`

Creates a company with an associated test user.

```python
@pytest.mark.asyncio
async def test_with_user(test_company_with_user: tuple[Company, User]):
    company, user = test_company_with_user
    assert company.tenant_id == user.tenant_id
    assert user.email == "testcompanyowner@example.com"
```

#### `multi_company_tenant`

Creates a tenant with 3 companies for multi-company testing.

```python
@pytest.mark.asyncio
async def test_multi_company(multi_company_tenant: tuple[Tenant, list[Company]]):
    tenant, companies = multi_company_tenant
    assert len(companies) == 3
    assert all(c.tenant_id == tenant.id for c in companies)
```

#### `demo_company`

Creates a demo company for playground testing.

```python
@pytest.mark.asyncio
async def test_demo(demo_company: Company):
    assert demo_company.is_demo is True
    assert "Playground" in demo_company.name
```

### Location Fixtures

**File:** `backend/tests/fixtures/locations.py`

**Available Fixtures:**

#### `test_location`

Creates a primary location for a test company.

```python
@pytest.mark.asyncio
async def test_location_creation(test_location: Location):
    assert test_location.name == "Test Store #1"
    assert test_location.is_primary is True
    assert "Santiago" in test_location.address
```

#### `test_location_web_based`

Creates a web-based location (no physical address).

```python
@pytest.mark.asyncio
async def test_web_location(test_location_web_based: Location):
    assert test_location_web_based.address is None
    assert test_location_web_based.website is not None
    assert test_location_web_based.website.startswith("https://")
```

#### `multi_location_company`

Creates a company with 4 locations (1 primary, 3 secondary).

```python
@pytest.mark.asyncio
async def test_multi_location(multi_location_company: tuple[Company, list[Location]]):
    company, locations = multi_location_company
    assert len(locations) == 4
    primary = [loc for loc in locations if loc.is_primary]
    assert len(primary) == 1
```

#### `primary_and_secondary_locations`

Creates primary and secondary locations for hierarchy testing.

```python
@pytest.mark.asyncio
async def test_location_hierarchy(
    primary_and_secondary_locations: tuple[Location, Location]
):
    primary, secondary = primary_and_secondary_locations
    assert primary.is_primary is True
    assert secondary.is_primary is False
```

---

## RLS Test Utilities

**File:** `backend/tests/utils/rls_helpers.py`

### Core Functions

#### `set_rls_context(session, tenant_id)`

Set the RLS context for tenant isolation testing.

```python
from tests.utils.rls_helpers import set_rls_context

@pytest.mark.asyncio
async def test_tenant_isolation(async_db: AsyncSession):
    # Set context to tenant 123
    await set_rls_context(async_db, tenant_id=123)

    # All queries now filtered to tenant_id=123
    companies = await async_db.execute(select(Company))
    assert all(c.tenant_id == 123 for c in companies.scalars())
```

#### `verify_tenant_isolation(session, tenant_id, other_tenant_id)`

Verify that one tenant cannot see another tenant's data.

```python
from tests.utils.rls_helpers import verify_tenant_isolation

@pytest.mark.asyncio
async def test_cross_tenant_isolation(async_db: AsyncSession):
    results = await verify_tenant_isolation(async_db, tenant_id=1, other_tenant_id=2)

    assert results["can_see_own_data"] is True
    assert results["cannot_see_other_data"] is True
    assert results["isolation_working"] is True
```

#### `test_rls_policy_on_companies(session, tenant_id)`

Test that RLS policy is correctly applied to companies table.

```python
from tests.utils.rls_helpers import test_rls_policy_on_companies

@pytest.mark.asyncio
async def test_company_rls(async_db: AsyncSession, tenant: Tenant):
    policy_working = await test_rls_policy_on_companies(async_db, tenant.id)
    assert policy_working is True
```

### Advanced Functions

#### `test_cross_tenant_data_isolation(session, tenant1_id, tenant2_id)`

Comprehensive cross-tenant isolation test.

```python
from tests.utils.rls_helpers import test_cross_tenant_data_isolation

@pytest.mark.asyncio
async def test_complete_isolation(async_db: AsyncSession):
    results = await test_cross_tenant_data_isolation(async_db, 1, 2)

    assert results["tenant1_can_see_own"] is True
    assert results["tenant1_cannot_see_tenant2"] is True
    assert results["tenant2_can_see_own"] is True
    assert results["tenant2_cannot_see_tenant1"] is True
    assert results["isolation_complete"] is True
```

---

## Test Data Generators

### Company Factory

**File:** `backend/tests/factories/company_factory.py`

#### RUT Generation

```python
from tests.factories.company_factory import (
    generate_valid_rut,
    generate_test_rut,
    validate_rut,
    calculate_rut_dv,
)

# Generate a valid random RUT
rut = generate_valid_rut()
assert validate_rut(rut)  # "12.345.678-5"

# Generate a test RUT (from predefined patterns)
test_rut = generate_test_rut()  # "11.111.111-1" or "99.999.999-9" or "12.345.678-5"

# Calculate check digit for a RUT body
dv = calculate_rut_dv("12345678")  # Returns "5"

# Validate RUT
is_valid = validate_rut("12.345.678-5")  # True
is_valid = validate_rut("12.345.678-9")  # False
```

#### Company Name Generation

```python
from tests.factories.company_factory import generate_company_name

# Generic name
name = generate_company_name()  # "Test Company Alpha"

# Industry-specific name
name = generate_company_name("Retail")  # "Test Minimarket ABC"
name = generate_company_name("Restaurant")  # "Demo Café Gourmet"
```

#### Batch Generation

```python
from tests.factories.company_factory import generate_batch_companies

# Generate 5 test companies
companies = generate_batch_companies(count=5, industry="Retail", use_test_ruts=True)

for company_data in companies:
    company = Company(**company_data, tenant_id=tenant.id)
    async_db.add(company)
```

### Location Factory

**File:** `backend/tests/factories/location_factory.py`

#### Address Generation

```python
from tests.factories.location_factory import generate_chilean_address

# Random Chilean address
address = generate_chilean_address()
# "Avenida Providencia 1234, Providencia, Santiago, Chile"

# Specific city
address = generate_chilean_address(city="Valparaíso")
# "Calle Marina 567, Viña del Mar, Valparaíso, Chile"

# Specific city and commune
address = generate_chilean_address(city="Santiago", commune="Las Condes")
# "Avenida Apoquindo 890, Las Condes, Santiago, Chile"
```

#### Location Name Generation

```python
from tests.factories.location_factory import generate_store_name

# With specific number
name = generate_store_name(5)  # "Sucursal #5"

# Custom location type
name = generate_store_name(3, location_type="Tienda")  # "Tienda #3"
```

#### Batch Location Generation

```python
from tests.factories.location_factory import generate_batch_locations

# Generate 4 locations (1 primary, 2 secondary, 1 web)
locations = generate_batch_locations(count=4, include_primary=True, include_web=True)

for location_data in locations:
    location = Location(**location_data, company_id=company.id)
    async_db.add(location)
```

---

## Testing Patterns

### Pattern 1: Basic Company Creation Test

```python
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Company


@pytest.mark.asyncio
async def test_create_company(test_company: Company, async_db: AsyncSession):
    """Test company creation with test fixture."""
    # Fixture provides a test company
    assert test_company.id is not None
    assert test_company.name == "Test Company ABC"
    assert test_company.identifier == "11.111.111-1"

    # Cleanup handled automatically by transaction rollback
```

### Pattern 2: Multi-Location Testing

```python
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Company, Location


@pytest.mark.asyncio
async def test_multi_location_management(
    multi_location_company: tuple[Company, list[Location]], async_db: AsyncSession
):
    """Test multi-location company setup."""
    company, locations = multi_location_company

    # Verify primary location exists
    primary_locations = [loc for loc in locations if loc.is_primary]
    assert len(primary_locations) == 1

    # Verify all locations belong to company
    assert all(loc.company_id == company.id for loc in locations)

    # Test location count
    assert len(locations) == 4
```

### Pattern 3: RLS Isolation Testing

```python
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Company, Tenant
from tests.utils.rls_helpers import set_rls_context, verify_tenant_isolation


@pytest.mark.asyncio
async def test_tenant_data_isolation(async_db: AsyncSession):
    """Test RLS prevents cross-tenant data access."""
    # Create two tenants with companies
    tenant1 = Tenant()
    tenant2 = Tenant()
    async_db.add_all([tenant1, tenant2])
    await async_db.commit()
    await async_db.refresh(tenant1)
    await async_db.refresh(tenant2)

    company1 = Company(tenant_id=tenant1.id, name="Tenant 1 Company", country="Chile")
    company2 = Company(tenant_id=tenant2.id, name="Tenant 2 Company", country="Chile")
    async_db.add_all([company1, company2])
    await async_db.commit()

    # Verify isolation
    results = await verify_tenant_isolation(async_db, tenant1.id, tenant2.id)

    assert results["isolation_working"] is True
    assert results["can_see_own_data"] is True
    assert results["cannot_see_other_data"] is True
```

### Pattern 4: Using Factories for Realistic Data

```python
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Company, Location, Tenant
from tests.factories.company_factory import generate_batch_companies
from tests.factories.location_factory import generate_batch_locations


@pytest.mark.asyncio
async def test_realistic_multi_tenant_setup(async_db: AsyncSession):
    """Test realistic multi-tenant scenario with factories."""
    # Create tenant
    tenant = Tenant()
    async_db.add(tenant)
    await async_db.commit()
    await async_db.refresh(tenant)

    # Generate 3 companies with realistic data
    company_data_list = generate_batch_companies(count=3, industry="Retail")

    companies = []
    for company_data in company_data_list:
        company = Company(**company_data, tenant_id=tenant.id)
        async_db.add(company)
        companies.append(company)

    await async_db.commit()

    # Generate locations for each company
    for company in companies:
        await async_db.refresh(company)
        location_data_list = generate_batch_locations(count=3, include_primary=True)

        for location_data in location_data_list:
            location = Location(**location_data, company_id=company.id)
            async_db.add(location)

    await async_db.commit()

    # Verify setup
    assert len(companies) == 3
    from sqlalchemy import func, select

    result = await async_db.execute(
        select(func.count(Location.id)).where(
            Location.company_id.in_([c.id for c in companies])
        )
    )
    location_count = result.scalar()
    assert location_count == 9  # 3 companies × 3 locations
```

---

## Common Pitfalls

### Pitfall 1: Forgetting to Set RLS Context

**Problem:**

```python
# ❌ BAD: No RLS context set
async def test_company_query(async_db: AsyncSession):
    companies = await async_db.execute(select(Company))
    # Returns companies from ALL tenants!
```

**Solution:**

```python
# ✅ GOOD: Set RLS context first
from tests.utils.rls_helpers import set_rls_context

async def test_company_query(async_db: AsyncSession, tenant: Tenant):
    await set_rls_context(async_db, tenant.id)
    companies = await async_db.execute(select(Company))
    # Returns only companies for this tenant
```

### Pitfall 2: Using Synchronous Code in Async Tests

**Problem:**

```python
# ❌ BAD: Sync code in async test
@pytest.mark.asyncio
async def test_something(async_db: AsyncSession):
    company = Company(name="Test", country="Chile")
    async_db.add(company)
    async_db.commit()  # Missing await!
```

**Solution:**

```python
# ✅ GOOD: Proper async/await
@pytest.mark.asyncio
async def test_something(async_db: AsyncSession):
    company = Company(name="Test", country="Chile")
    async_db.add(company)
    await async_db.commit()  # Await the commit
    await async_db.refresh(company)  # Await the refresh
```

### Pitfall 3: Not Using Test RUT Patterns

**Problem:**

```python
# ❌ BAD: Real-looking RUT in tests
company = Company(
    name="Test Company",
    identifier="76.123.456-7",  # Looks like real RUT
    country="Chile"
)
```

**Solution:**

```python
# ✅ GOOD: Use test RUT patterns
from tests.factories.company_factory import generate_test_rut

company = Company(
    name="Test Company",
    identifier=generate_test_rut(),  # "11.111.111-1" or similar
    country="Chile"
)
```

### Pitfall 4: Database Pollution Between Tests

**Problem:**

```python
# ❌ BAD: Manual cleanup incomplete
@pytest.mark.asyncio
async def test_create_delete(async_db: AsyncSession):
    company = Company(name="Test", country="Chile")
    async_db.add(company)
    await async_db.commit()

    # Delete company but not locations
    await async_db.delete(company)
    await async_db.commit()
    # Orphaned locations remain!
```

**Solution:**

```python
# ✅ GOOD: Use fixtures with automatic cleanup
@pytest.mark.asyncio
async def test_create_delete(test_company: Company, async_db: AsyncSession):
    # Fixture handles cleanup automatically via transaction rollback
    assert test_company.id is not None
    # Test code here
    # No manual cleanup needed!
```

### Pitfall 5: Forgetting to Clear RLS Context

**Problem:**

```python
# ❌ BAD: Context persists across tests
@pytest.mark.asyncio
async def test_tenant1(async_db: AsyncSession):
    await set_rls_context(async_db, tenant_id=1)
    # Test code
    # Context still set to tenant 1!

@pytest.mark.asyncio
async def test_tenant2(async_db: AsyncSession):
    # Still using tenant 1 context from previous test!
```

**Solution:**

```python
# ✅ GOOD: Always clear context or use helper functions
from tests.utils.rls_helpers import clear_rls_context

@pytest.mark.asyncio
async def test_tenant1(async_db: AsyncSession):
    await set_rls_context(async_db, tenant_id=1)
    # Test code
    await clear_rls_context(async_db)  # Clear after test
```

---

## CI/CD Integration

### Automated Cleanup in GitHub Actions

The cleanup script is integrated into the backend CI workflow:

```yaml
# .github/workflows/backend-ci.yml

- name: Run tests with coverage
  env:
    DATABASE_URL: postgresql://test_user:test_pass@localhost:5432/test_db
    REDIS_URL: redis://localhost:6379/0
    JWT_SECRET: test_secret_key
    ENVIRONMENT: test
  run: |
    cd backend
    uv run pytest --cov=app --cov-report=xml --cov-report=term --cov-fail-under=70

- name: Cleanup test data after tests
  if: always()
  env:
    DATABASE_URL: postgresql://test_user:test_pass@localhost:5432/test_db
    REDIS_URL: redis://localhost:6379/0
    JWT_SECRET: test_secret_key
    ENVIRONMENT: test
  run: |
    cd backend
    uv run python scripts/cleanup_epic3_test_suite.py --silent

- name: Save cleanup reports
  if: always()
  uses: actions/upload-artifact@v4
  with:
    name: cleanup-reports
    path: backend/scripts/cleanup_reports/*.txt
    if-no-files-found: ignore
```

### Key Features:

- ✅ Runs after all tests complete (`if: always()`)
- ✅ Silent mode for clean CI logs
- ✅ Cleanup reports saved as artifacts
- ✅ No test data persists between runs
- ✅ Production data protection enforced

---

## Troubleshooting

### Issue 1: "Company not found" after creation

**Symptoms:** Company created but not visible in queries.

**Cause:** RLS context not set.

**Solution:**

```python
from tests.utils.rls_helpers import set_rls_context

# After creating company
company = Company(tenant_id=tenant.id, name="Test", country="Chile")
async_db.add(company)
await async_db.commit()
await async_db.refresh(company)

# Set RLS context to see the company
await set_rls_context(async_db, tenant.id)

# Now queries will return the company
result = await async_db.execute(select(Company))
companies = result.scalars().all()
assert company in companies
```

### Issue 2: Invalid RUT Check Digit

**Symptoms:** RUT validation fails.

**Cause:** Incorrect check digit calculation.

**Solution:**

```python
from tests.factories.company_factory import calculate_rut_dv, validate_rut

# Use factory to generate valid RUT
from tests.factories.company_factory import generate_valid_rut

rut = generate_valid_rut()
assert validate_rut(rut)  # Always True

# Or calculate DV manually
rut_body = "12345678"
dv = calculate_rut_dv(rut_body)  # Returns "5"
full_rut = f"{rut_body[:-6]}.{rut_body[-6:-3]}.{rut_body[-3:]}-{dv}"
```

### Issue 3: Test Data Not Cleaned Up

**Symptoms:** Test data accumulates over multiple test runs.

**Cause:** Not using fixtures or cleanup scripts.

**Solution:**

```bash
# Run cleanup script manually
uv run python scripts/cleanup_epic3_test_data.py --dry-run
uv run python scripts/cleanup_epic3_test_data.py

# Or use fixtures for automatic cleanup
@pytest.mark.asyncio
async def test_with_fixture(test_company: Company):
    # Fixture handles cleanup via transaction rollback
    pass
```

### Issue 4: Async Test Errors

**Symptoms:** "RuntimeError: Event loop is closed" or similar.

**Cause:** Incorrect async test setup.

**Solution:**

```python
# Ensure proper pytest-asyncio setup in conftest.py
import pytest

@pytest.fixture(scope="session")
def event_loop():
    policy = asyncio.get_event_loop_policy()
    loop = policy.new_event_loop()
    yield loop
    loop.close()

# Use @pytest.mark.asyncio on all async tests
@pytest.mark.asyncio
async def test_something(async_db: AsyncSession):
    # Async test code
    pass
```

### Issue 5: Safety Threshold Triggered

**Symptoms:** Cleanup script aborts with "SAFETY THRESHOLD EXCEEDED!"

**Cause:** More than 50% of companies match test patterns.

**Solution:**

```bash
# Review what would be deleted
uv run python scripts/cleanup_epic3_test_data.py --dry-run

# If safe, increase threshold in script or clean selectively
# Or verify test patterns are correct
```

---

## Summary

This testing infrastructure provides:

- ✅ **Pattern-based cleanup** for safe test data removal
- ✅ **Async test fixtures** with automatic cleanup
- ✅ **RLS test utilities** for tenant isolation verification
- ✅ **Data generators** for realistic Chilean data
- ✅ **CI/CD integration** with automated cleanup
- ✅ **Comprehensive documentation** with examples

For questions or issues, refer to:
- Story file: `docs/sprint-artifacts/stories/3-0-test-infrastructure-setup.md`
- Epic 2 Retrospective: `docs/sprint-artifacts/retrospectives/epic-2-retro-2025-11-18.md`
- Main testing docs: `docs/devops/testing/TESTING_STRATEGY.md`

**Date:** 2025-11-18
**Version:** 1.0
**Status:** Complete
