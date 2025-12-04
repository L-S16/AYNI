# Testing Priority Matrix - MasMeCrece

**Author:** Dev Team
**Date:** 2025-11-25
**Version:** 1.0
**Source:** Epic 3 Retrospective Action Item #1

---

## Executive Summary

This document defines the Testing Priority Matrix for MasMeCrece. It categorizes tests by criticality (CRITICAL, HIGH, MEDIUM, LOW) to help developers prioritize testing efforts on what matters most and avoid blocking feature delivery with low-priority test failures.

**Key Principle:** Testing is essential, but feature delivery must remain the priority. Use this matrix to make informed decisions about what to test thoroughly versus what can be deferred.

**User Feedback (Epic 3 Retrospective):**
> "We spent too much time trying to fix our testing base. Something that may have helped was some kind of document that tells us 'this testing is critical', 'this is high', 'this is medium', 'this is low' so we can prioritize and proceed with feature creation."

---

## Table of Contents

1. [Priority Level Definitions](#priority-level-definitions)
2. [Coverage Targets by Priority](#coverage-targets-by-priority)
3. [MasMeCrece-Specific Examples](#masmecrece-specific-examples)
4. [Epic 4 Testing Priorities](#epic-4-testing-priorities)
5. [Test Deferral Guidance](#test-deferral-guidance)
6. [Decision Flowchart](#decision-flowchart)
7. [Quick Reference](#quick-reference)

---

## Priority Level Definitions

| Priority | Definition | Risk Level | Coverage Target |
|----------|------------|------------|-----------------|
| **CRITICAL** | Security, data integrity, financial accuracy | Catastrophic if fails | 100% |
| **HIGH** | Core user workflows, business logic | Major functionality broken | 80% |
| **MEDIUM** | Edge cases, error handling, validation | Degraded UX but workarounds exist | 60% |
| **LOW** | Polish, UI details, animations | Cosmetic issues only | Manual or skip |

---

### CRITICAL Priority

**Definition:** Tests that verify security, data integrity, or financial accuracy. Failure could result in data loss, security breaches, or incorrect financial calculations.

**Characteristics:**
- Security vulnerabilities if untested
- Data corruption or loss risk
- Financial calculation errors
- Multi-tenant isolation breaches
- Authentication/authorization bypasses

**Coverage Target:** 100%

**Action if Failing:** STOP immediately. Do not merge. Do not deploy. Fix before any other work.

**Examples:**
- RLS (Row-Level Security) tenant isolation
- JWT token validation and expiration
- Password hashing and verification
- Aggregation calculations (sum, average, growth rates)
- Financial data accuracy
- RBAC permission enforcement

---

### HIGH Priority

**Definition:** Tests that verify core user workflows and primary business logic. Failure breaks main functionality that users depend on daily.

**Characteristics:**
- Primary user workflows
- Core CRUD operations
- Authentication flows
- Data import/export pipelines
- Critical API endpoints

**Coverage Target:** 80%

**Action if Failing:** Fix before merge. May proceed with deployment if isolated to non-blocking feature.

**Examples:**
- User registration and login flow
- Company creation with RUT validation
- CSV upload and parsing
- Column mapping validation
- Dashboard data loading
- Location management (CRUD)

---

### MEDIUM Priority

**Definition:** Tests that verify edge cases, error handling, and validation logic. Failure causes degraded user experience but workarounds exist.

**Characteristics:**
- Error message display
- Input validation edge cases
- Network error handling
- Format detection edge cases
- Non-critical validation

**Coverage Target:** 60%

**Action if Failing:** Document in story file. Fix if time permits. May defer to follow-up story.

**Examples:**
- Invalid file format handling
- Network timeout error messages
- Validation message display
- Auto-detection edge cases
- Pagination edge cases
- Empty state handling

---

### LOW Priority

**Definition:** Tests that verify polish, UI details, and cosmetic elements. Failure is purely cosmetic with no functional impact.

**Characteristics:**
- Visual styling
- Animations and transitions
- Loading spinner appearance
- Button hover states
- Badge styling
- Tooltip positioning

**Coverage Target:** Manual testing or skip

**Action if Failing:** Note in story file. Do not block feature delivery. Address in future polish pass.

**Examples:**
- Loading spinner animation speed
- Button hover state colors
- Drag-drop visual feedback
- Badge animation timing
- Tooltip arrow positioning
- Skeleton loader appearance

---

## Coverage Targets by Priority

| Priority | Target | Minimum Acceptable | Blocking? |
|----------|--------|-------------------|-----------|
| **CRITICAL** | 100% | 95% | Yes - Always blocking |
| **HIGH** | 80% | 70% | Yes - Usually blocking |
| **MEDIUM** | 60% | 40% | No - Document gaps |
| **LOW** | Manual | 0% | No - Never blocking |

### Coverage Interpretation

**Above Target:** Excellent! Maintain this level.

**At Target:** Good. Continue with current testing approach.

**Below Target (by <10%):** Acceptable if documented. Add tests in next iteration.

**Below Target (by >10%):** Add tests before merge for CRITICAL/HIGH. Document for MEDIUM/LOW.

---

## MasMeCrece-Specific Examples

### CRITICAL Examples (100% coverage required)

| Category | Example | Why Critical |
|----------|---------|--------------|
| **RLS Tenant Isolation** | User A cannot see User B's data | Multi-tenant security breach |
| **Aggregation Math** | Daily/Weekly/Monthly/Quarterly/Yearly sums | Financial accuracy for business decisions |
| **JWT Authentication** | Token generation, validation, expiration | Account security, session hijacking |
| **Password Security** | Hashing, verification, reset flow | Account compromise risk |
| **RBAC Permissions** | OWNER vs MANAGER vs ANALYST vs VIEWER | Unauthorized data access |
| **Data Integrity** | Foreign key constraints, cascades | Data corruption, orphan records |

#### Test Examples - CRITICAL

```python
# RLS Tenant Isolation - CRITICAL
@pytest.mark.asyncio
async def test_user_cannot_access_other_tenant_data(async_client, create_user_in_tenant):
    """User from Tenant A cannot see Tenant B data - CRITICAL security test"""
    user_a, headers_a = await create_user_in_tenant(tenant_id=1)
    user_b, headers_b = await create_user_in_tenant(tenant_id=2)

    # User A tries to access User B's company
    response = await async_client.get(
        f"/api/v1/companies/{user_b.company_id}",
        headers=headers_a
    )
    assert response.status_code == 404  # Should not find it

# Aggregation Math - CRITICAL
def test_monthly_aggregation_sum_accuracy():
    """Monthly aggregation sums must be mathematically accurate - CRITICAL"""
    daily_totals = [100.50, 200.75, 150.25, 300.00]
    expected_monthly = 751.50
    actual_monthly = aggregate_monthly(daily_totals)
    assert actual_monthly == expected_monthly  # Exact match required
```

---

### HIGH Examples (80% coverage target)

| Category | Example | Why High |
|----------|---------|----------|
| **User Registration** | Email/password signup flow | Core onboarding path |
| **Login Flow** | Email + Google OAuth | Primary access method |
| **Company Creation** | RUT validation, first location | User's first real interaction |
| **CSV Upload** | File selection, parsing, preview | Core data entry feature |
| **Column Mapping** | Field assignment, validation | Data import accuracy |
| **Dashboard Loading** | Initial data fetch, display | Primary user destination |

#### Test Examples - HIGH

```python
# Company Creation - HIGH
@pytest.mark.asyncio
async def test_create_company_with_valid_rut(async_client, auth_headers):
    """Company creation with valid RUT succeeds - HIGH priority workflow"""
    response = await async_client.post(
        "/api/v1/companies/",
        json={"name": "Test Company", "rut": "76.XXX.XXX-X", ...},
        headers=auth_headers
    )
    assert response.status_code == 201
    assert response.json()["rut"] == "76.XXX.XXX-X"

# CSV Upload - HIGH
@pytest.mark.asyncio
async def test_csv_upload_parses_valid_file(async_client, auth_headers):
    """CSV upload with valid file returns preview data - HIGH priority"""
    # Upload valid CSV
    response = await async_client.post(
        "/api/v1/csv/upload",
        files={"file": ("sales.csv", csv_content, "text/csv")},
        headers=auth_headers
    )
    assert response.status_code == 200
    assert "columns" in response.json()
    assert "preview_rows" in response.json()
```

---

### MEDIUM Examples (60% coverage target)

| Category | Example | Why Medium |
|----------|---------|------------|
| **Invalid Format Handling** | Upload .xlsx instead of .csv | User can retry with correct format |
| **Network Error Messages** | API timeout display | User can refresh and retry |
| **Validation Messages** | "RUT inválido" display | User sees feedback, can fix |
| **Format Auto-Detection** | Chilean POS format detection | Falls back to manual mapping |
| **Pagination Edge Cases** | Page 0, negative page | Unlikely user scenario |

#### Test Examples - MEDIUM

```python
# Invalid Format Handling - MEDIUM
@pytest.mark.asyncio
async def test_upload_invalid_file_format(async_client, auth_headers):
    """Uploading non-CSV file returns helpful error - MEDIUM priority"""
    response = await async_client.post(
        "/api/v1/csv/upload",
        files={"file": ("data.xlsx", xlsx_content, "application/vnd.ms-excel")},
        headers=auth_headers
    )
    assert response.status_code == 400
    assert "csv" in response.json()["detail"].lower()

# Error Message Display - MEDIUM
def test_network_error_shows_retry_message():
    """Network errors display user-friendly retry message - MEDIUM"""
    error_message = get_error_message(NetworkError("timeout"))
    assert "intente de nuevo" in error_message.lower()  # Spanish
```

---

### LOW Examples (Manual or skip)

| Category | Example | Why Low |
|----------|---------|---------|
| **Loading Spinners** | Animation smoothness | Pure cosmetic |
| **Button Hover States** | Color transition | Visual polish |
| **Drag-Drop Feedback** | Drop zone highlight | Nice-to-have UX |
| **Badge Animations** | "Chilean POS" badge pulse | Visual flair |
| **Tooltip Positioning** | Arrow alignment | Minor visual |

#### Test Examples - LOW

```typescript
// These are typically tested manually or via visual regression tools

// Loading Spinner - LOW (manual test)
// Verify: Spinner appears within 100ms of action
// Verify: Spinner animates smoothly (no jank)
// Verify: Spinner disappears when data loads

// Button Hover - LOW (manual test)
// Verify: Background color changes on hover
// Verify: Transition is smooth (0.2s ease)
// Verify: Cursor changes to pointer
```

---

## Epic 4 Testing Priorities

Epic 4 (Data Upload & Processing Pipeline) testing priorities based on risk and impact:

### CRITICAL Tests - Epic 4

| Story | Test Area | Why Critical |
|-------|-----------|--------------|
| **4-6** | Aggregation Pipeline Calculations | Financial accuracy - business decisions depend on correct numbers |
| **4-6** | Multi-temporal aggregation (6 dimensions) | Complex math - errors compound across time periods |
| **4-5** | RLS on transactions table | Security - tenant data isolation |
| **4-5** | Transaction data integrity | Data loss/corruption risk |

**Coverage Requirement:** 100% for aggregation math, RLS isolation

```python
# Example: Aggregation Pipeline - CRITICAL
def test_aggregation_pipeline_6_dimensions():
    """All 6 time dimensions calculate correctly - CRITICAL"""
    transactions = [...]  # Test data

    result = aggregate_transactions(transactions)

    assert result["daily"] == expected_daily
    assert result["weekly"] == expected_weekly
    assert result["monthly"] == expected_monthly
    assert result["quarterly"] == expected_quarterly
    assert result["yearly"] == expected_yearly
    assert result["year_to_date"] == expected_ytd
```

---

### HIGH Tests - Epic 4

| Story | Test Area | Why High |
|-------|-----------|----------|
| **4-1** | CSV upload success flow | Primary data entry method |
| **4-2** | Column mapping validation | Data import accuracy |
| **4-2** | Required column enforcement | Prevents incomplete imports |
| **4-4** | CSV validation error reporting | User needs clear feedback |
| **4-5** | Transaction creation from CSV | Core data import |

**Coverage Requirement:** 80% for upload flow, mapping, validation

```python
# Example: CSV Upload - HIGH
@pytest.mark.asyncio
async def test_csv_upload_full_flow(async_client, auth_headers):
    """Complete CSV upload flow works end-to-end - HIGH"""
    # Upload
    upload_response = await async_client.post(...)
    assert upload_response.status_code == 200

    # Map columns
    mapping_response = await async_client.post(...)
    assert mapping_response.status_code == 200

    # Validate
    validate_response = await async_client.post(...)
    assert validate_response.status_code == 200

    # Import
    import_response = await async_client.post(...)
    assert import_response.status_code == 201
```

---

### MEDIUM Tests - Epic 4

| Story | Test Area | Why Medium |
|-------|-----------|------------|
| **4-3** | Format auto-detection accuracy | Falls back to manual if wrong |
| **4-3** | Chilean POS format edge cases | Minority of files affected |
| **4-4** | Validation error message clarity | User can still proceed |
| **4-7** | 15-day retention enforcement | Background process, retry-able |
| **4-9** | Saved template loading | Convenience feature |

**Coverage Requirement:** 60% for format detection, error messages

---

### LOW Tests - Epic 4

| Story | Test Area | Why Low |
|-------|-----------|---------|
| **4-1** | Drag-drop visual feedback | Cosmetic animation |
| **4-8** | Progress bar animation | Visual polish |
| **4-10** | Chilean POS badge styling | Cosmetic badge |
| **4-1** | File picker button hover | Visual polish |

**Coverage Requirement:** Manual testing or skip

---

## Test Deferral Guidance

### When to Fix Immediately

**Always fix immediately if:**

1. **CRITICAL test fails** - Security, data integrity, or financial accuracy
2. **HIGH test fails with security implications** - Auth bypass, permission leak
3. **Regression in core workflow** - Previously working feature now broken
4. **Data loss risk** - Any test that catches potential data loss
5. **Multi-tenant isolation breach** - Any cross-tenant data access

```
IF priority == CRITICAL:
    FIX IMMEDIATELY - Do not merge, do not deploy

IF priority == HIGH AND (security_related OR data_loss_risk):
    FIX IMMEDIATELY - Block merge
```

---

### When to Defer

**May defer if:**

1. **LOW priority test fails** - Cosmetic/visual issues
2. **MEDIUM priority with workaround** - User can complete task another way
3. **Infrastructure/timing issues** - Flaky test due to async timing, not logic
4. **Blocked by unrelated feature** - Test needs Epic 5 feature to pass
5. **Coverage padding** - Test exists only to increase coverage number

```
IF priority == LOW:
    DEFER - Document in story, address in polish pass

IF priority == MEDIUM AND workaround_exists:
    DEFER - Document workaround, create follow-up story

IF test_is_flaky AND logic_is_correct:
    DEFER - Note flakiness, fix infrastructure later
```

---

### Deferral Documentation Template

When deferring a test, add this to the story file:

```markdown
### Deferred Tests

| Test | Priority | Reason | Follow-up |
|------|----------|--------|-----------|
| test_button_hover_animation | LOW | Cosmetic, manual verified | Epic 5 polish pass |
| test_format_detection_edge_case | MEDIUM | Rare scenario, falls back to manual | Story 4-11 follow-up |
```

---

## Decision Flowchart

```
                    Test Failing?
                         │
                         ▼
                   ┌─────────────┐
                   │ What        │
                   │ Priority?   │
                   └─────────────┘
                         │
         ┌───────────────┼───────────────┐
         │               │               │
         ▼               ▼               ▼
    ┌─────────┐    ┌─────────┐    ┌─────────────┐
    │CRITICAL │    │  HIGH   │    │MEDIUM / LOW │
    └─────────┘    └─────────┘    └─────────────┘
         │               │               │
         ▼               ▼               ▼
    ┌─────────┐    ┌─────────┐    ┌─────────────┐
    │  STOP   │    │Security │    │ Workaround  │
    │  FIX    │    │Related? │    │   Exists?   │
    │  NOW    │    └─────────┘    └─────────────┘
    └─────────┘         │               │
                   ┌────┴────┐     ┌────┴────┐
                   │         │     │         │
                   ▼         ▼     ▼         ▼
              ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐
              │  Yes   │ │   No   │ │  Yes   │ │   No   │
              │  FIX   │ │Document│ │ DEFER  │ │ DEFER  │
              │  NOW   │ │Fix if  │ │Document│ │Document│
              └────────┘ │time    │ │        │ │        │
                         └────────┘ └────────┘ └────────┘
```

### Decision Checklist

Before deferring any test, answer these questions:

- [ ] Is this a CRITICAL test? → If yes, STOP and fix
- [ ] Does this test security or data integrity? → If yes, STOP and fix
- [ ] Is this a regression? → If yes, investigate root cause
- [ ] Does a workaround exist for users? → If no, consider fixing
- [ ] Is this blocking other developers? → If yes, prioritize
- [ ] Have you documented the deferral? → Required for all deferrals

---

## Quick Reference

### One-Page Summary

| Priority | Definition | Target | Failing Action |
|----------|------------|--------|----------------|
| **CRITICAL** | Security, data, financial | 100% | STOP. Fix immediately. |
| **HIGH** | Core workflows | 80% | Fix before merge |
| **MEDIUM** | Edge cases, errors | 60% | Document, fix if time |
| **LOW** | Polish, cosmetic | Manual | Document, defer |

### MasMeCrece Quick Examples

| Priority | Example Tests |
|----------|---------------|
| **CRITICAL** | RLS isolation, JWT validation, aggregation math |
| **HIGH** | Login flow, company creation, CSV upload |
| **MEDIUM** | Invalid format errors, validation messages |
| **LOW** | Loading animations, button hover states |

### Epic 4 Quick Reference

| Priority | Epic 4 Focus Areas |
|----------|-------------------|
| **CRITICAL** | Aggregation pipeline (4-6), RLS on transactions (4-5) |
| **HIGH** | CSV parsing (4-1), column mapping (4-2), validation (4-4) |
| **MEDIUM** | Format detection (4-3), error messages, retention (4-7) |
| **LOW** | Drag-drop animations, progress bar, badges (4-8, 4-10) |

---

## References

- [Epic 3 Retrospective](../../sprint-artifacts/retrospectives/epic-3-retro-2025-11-25.md) - Source of testing priority matrix proposal
- [Testing Strategy](./TESTING_STRATEGY.md) - Comprehensive testing documentation
- [Epic 4 Technical Specification](../../sprint-artifacts/tech-spec-epic-4.md) - Epic 4 testing requirements

---

## Version History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2025-11-25 | Dev Team | Initial version - Epic 3 Retrospective Action Item #1 |

---

**End of Testing Priority Matrix Document**
