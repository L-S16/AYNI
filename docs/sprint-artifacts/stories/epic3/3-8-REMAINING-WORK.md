# Story 3-8: Remaining Work Checklist

**Story:** Refactor RLS Tests to Application Layer
**Status:** In Progress (1/6 tests passing)
**Last Updated:** 2025-11-23

---

## ✅ Completed

1. **API-Based Test Infrastructure Created**
   - File: `backend/tests/security/test_rls_api_isolation.py`
   - Fixtures: `create_test_users_with_companies`, `create_test_locations_for_tenants`
   - Uses existing test users: khujta@gmail.com, brownbullforest@gmail.com
   - Creates isolated tenant contexts with unique company identifiers

2. **First Test Passing**
   - `test_tenant_a_cannot_access_tenant_b_company_via_api` ✅ PASSING
   - Proves API-based RLS enforcement works correctly

3. **Sprint Status Updated**
   - Story marked as in-progress in sprint-status.yaml

---

## 🔧 Remaining Tasks

### Task 1: Fix API Response Parsing (Priority: HIGH)

**Problem:** Tests expect unwrapped arrays but API returns wrapped responses:
```python
# Current (failing):
companies = response.json()  # Expects: [{id: 1, name: "..."}]

# Actual API response format:
{
  "status": "success",
  "data": [{id: 1, name: "..."}]
}
```

**Files to Fix:**
- [x] `test_company_list_only_returns_own_companies` (line ~303) - **PARTIALLY FIXED**
- [ ] `test_tenant_b_cannot_access_tenant_a_company_via_api`
- [ ] `test_tenant_a_cannot_access_tenant_b_locations_via_api`
- [ ] `test_location_list_only_returns_own_locations`
- [ ] `test_tenant_can_access_own_company`

**Pattern to Apply:**
```python
response_data = response.json()
assert response_data["status"] == "success"
items = response_data["data"]  # Extract wrapped data
```

**Estimated Time:** 15-20 minutes

---


---

## 📋 UPDATED: Task 2 - Test Data Cleanup

**CORRECTION:** After analyzing `scripts/cleanup_all_test_data.py`, RLS test companies **WILL accumulate** and need cleanup!

### The Issue:
- Test users (khujta@gmail.com, brownbullforest@gmail.com) are **preserved** (not deleted)
- Their RLS test companies use **new tenants** created by test fixtures
- These tenants/companies don't match cleanup patterns → **accumulate over time**

### Impact:
- ✅ Test users preserved (good)
- ❌ RLS test tenants/companies accumulate (bad)
- After 10 test runs: 20 orphaned tenants, 20 test companies, 40+ locations

### Solution: Add Pattern-Based Cleanup

**File to Modify:** `scripts/cleanup_all_test_data.py`

**Location:** In `cleanup_comprehensive()` function, after line 130 (after companies deletion)

**Code to Add:**
```python
# 2.5. Delete RLS test companies (by identifier pattern)
result = await session.execute(
    select(Company).where(
        Company.identifier.like("rls-test-%")
    )
)
rls_test_companies = result.scalars().all()
rls_tenant_ids = [c.tenant_id for c in rls_test_companies if c.tenant_id]

for company in rls_test_companies:
    await session.delete(company)
    counts["companies"] += 1

# 2.6. Delete orphaned tenants from RLS tests
if rls_tenant_ids:
    for tenant_id in rls_tenant_ids:
        # Check if tenant has other companies
        company_count_result = await session.execute(
            select(func.count(Company.id)).where(Company.tenant_id == tenant_id)
        )
        if company_count_result.scalar_one() == 0:
            # No companies left, safe to delete tenant
            result = await session.execute(
                select(Tenant).where(Tenant.id == tenant_id)
            )
            tenant = result.scalar_one_or_none()
            if tenant:
                await session.delete(tenant)
                counts["tenants"] += 1
```

**Testing:**
```bash
# Run cleanup in dry-run mode
python scripts/cleanup_all_test_data.py --dry-run

# Check output for "RLS test companies"
# Should show: "Found X RLS test companies with identifier pattern 'rls-test-%'"

# Actually delete
python scripts/cleanup_all_test_data.py --confirm
```

**Priority:** MEDIUM (prevents accumulation but not blocking)
**Estimated Time:** 20-25 minutes

**Full Analysis:** See [3-8-CLEANUP-ANALYSIS.md](./3-8-CLEANUP-ANALYSIS.md)
