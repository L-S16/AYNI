# Story 3-8: Test Data Cleanup Analysis

**Question:** Should `scripts/cleanup_all_test_data.py` preserve test users (khujta@gmail.com, brownbullforest@gmail.com) when they have RLS test companies?

**Answer:** ✅ **YES - They are ALREADY preserved!**

---

## Current Cleanup Behavior

### Pattern-Based Deletion
The script uses **email pattern matching** to find test users:

```python
# Default patterns (line 426-434)
patterns = [
    "test",
    "example.com",
    "demo",
    "localhost",
    "@test.",
    "staging",
    "tmp",
]
```

### Which Users Get Deleted?

**DELETED** (match patterns):
- ✗ `test@example.com` (matches "example.com")
- ✗ `demo@gmail.com` (matches "demo")
- ✗ `staging-user@company.com` (matches "staging")
- ✗ `user@test.local` (matches "@test.")

**PRESERVED** (don't match patterns):
- ✅ `khujta@gmail.com` (no match - gmail not in patterns)
- ✅ `brownbullforest@gmail.com` (no match - gmail not in patterns)
- ✅ Any production user with non-test email

---

## How RLS Test Companies Are Cleaned

### Current Flow:

1. **Find Test Users by Pattern:**
   ```python
   # Line 57-87: find_test_users()
   for pattern in patterns:
       # Find users matching: test, example.com, demo, etc.
       # khujta@gmail.com NOT matched (gmail not in patterns)
   ```

2. **Get Their Tenants:**
   ```python
   # Extract tenant_ids from matched users
   tenant_ids = [user.tenant_id for user in test_users]
   ```

3. **Delete ALL Companies for Those Tenants:**
   ```python
   # Line 124-130: cleanup_comprehensive()
   # Deletes ALL companies where tenant_id IN (test_tenant_ids)
   ```

### What Happens to RLS Test Companies?

Our RLS test companies are created with:
```python
Company(
    tenant_id=tenant_a.id,  # NEW tenant created by test fixture
    owner_id=user_a.id,     # khujta@gmail.com
    identifier=f"rls-test-a-{random_lower_string()}",
)
```

**Result:**
- ❌ RLS test companies **will NOT be auto-deleted**
- ❌ Their tenants **will NOT be auto-deleted**
- Reason: khujta@gmail.com doesn't match cleanup patterns
- The new tenants created by our fixtures don't belong to "test users"

---

## The Problem

**Test Data Accumulation:**
- Each test run creates 2 new tenants (tenant_a, tenant_b)
- Each tenant gets 1 company with unique identifier
- These accumulate over time because:
  - The tenants are NOT linked to pattern-matched test users
  - The companies are owned by preserved users (khujta@gmail.com)

**Example After 10 Test Runs:**
```
Tenants table:
  - 20 orphaned tenants (2 per test run)
  - 20 companies (rls-test-a-xyz, rls-test-b-abc, ...)
  - 40+ locations (2 per company)
```

---

## Solutions

### Option 1: Manual Cleanup (Current)
**Use existing orphan cleanup:**
```bash
cd backend
python scripts/cleanup_orphaned_tenants.py
```

This script deletes tenants with no users, which includes our RLS test tenants.

**Pros:**
- No code changes needed
- Separate cleanup step

**Cons:**
- Manual step required
- Tenants aren't really "orphaned" - they have companies

---

### Option 2: Pattern-Based Company Cleanup (Recommended)

Add RLS test company cleanup to `cleanup_all_test_data.py`:

```python
# In cleanup_comprehensive() function, after line 130:

# 2.5. Delete RLS test companies (by identifier pattern)
result = await session.execute(
    select(Company).where(
        Company.identifier.like("rls-test-%")
    )
)
rls_test_companies = result.scalars().all()
for company in rls_test_companies:
    await session.delete(company)
    counts["companies"] += 1

# Get their tenant_ids for orphan cleanup
rls_tenant_ids = [c.tenant_id for c in rls_test_companies if c.tenant_id]

# 2.6. Delete orphaned tenants from RLS tests
if rls_tenant_ids:
    result = await session.execute(
        select(Tenant).where(Tenant.id.in_(rls_tenant_ids))
    )
    for tenant in result.scalars().all():
        # Only delete if no other companies use this tenant
        company_count = await session.execute(
            select(func.count(Company.id)).where(Company.tenant_id == tenant.id)
        )
        if company_count.scalar_one() == 0:
            await session.delete(tenant)
            counts["tenants"] += 1
```

**Pros:**
- Automatic cleanup with main cleanup script
- Targets RLS test companies specifically
- Cleans up orphaned tenants

**Cons:**
- Requires code change
- Pattern-based (could match unintended companies if identifier pattern changes)

---

### Option 3: Use @example.com for Test Users (Not Recommended)

Change fixtures to create test users with @example.com:
```python
user_a = User(email="rls-test-a@example.com", ...)
user_b = User(email="rls-test-b@example.com", ...)
```

**Pros:**
- Automatic cleanup via existing patterns
- No script changes

**Cons:**
- ❌ Creates new users every test run (slower)
- ❌ Can hit unique constraint errors
- ❌ Loses benefit of using stable test users
- ❌ More complex fixtures

---

## Recommendation

**Use Option 2: Pattern-Based Company Cleanup**

**Why:**
1. ✅ Keeps using stable test users (khujta@gmail.com, brownbullforest@gmail.com)
2. ✅ Automatic cleanup with existing cleanup script
3. ✅ Targets RLS test data specifically via `rls-test-` prefix
4. ✅ Minimal code change (15-20 lines)

**Implementation:** Add to 3-8-REMAINING-WORK.md as Task 2 (update priority to MEDIUM)

---

## Current Test User Setup

The script already ensures khujta@gmail.com has a company:

```python
# Line 180-279: setup_e2e_user()
async def setup_e2e_user(session: AsyncSession):
    """Set up khujta@gmail.com with company for E2E testing"""
    # Creates or updates user
    # Ensures they have tenant + company + location
    # Assigns owner role via UserCompany
```

**Note:** brownbullforest@gmail.com is the superuser (created by init_db) and also needs similar setup for testing.

---

## Summary

| User | Email | Preserved? | Has Company? | RLS Test Companies Auto-Deleted? |
|------|-------|------------|--------------|----------------------------------|
| khujta | khujta@gmail.com | ✅ Yes | ✅ Yes (via setup_e2e_user) | ❌ No (need Option 2) |
| brownbullforest | brownbullforest@gmail.com | ✅ Yes | ❓ Maybe | ❌ No (need Option 2) |

**Action Required:** Implement Option 2 to prevent RLS test data accumulation.
