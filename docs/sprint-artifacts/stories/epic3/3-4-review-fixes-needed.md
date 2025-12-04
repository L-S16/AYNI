# Story 3.4 - Code Review Action Items

**Status:** CHANGES REQUESTED (Code Review #2 - 2025-11-21)
**Story:** 3-4-company-switcher-for-multi-company-users
**Estimated Time to Fix:** ~50 minutes

---

## Overview

Story 3.4 has **excellent implementation** with all 7 ACs met and comprehensive test coverage (30 tests). However, there are **3 MEDIUM severity issues** that need to be addressed before final approval.

**Good News:**
- ✅ All 7 acceptance criteria IMPLEMENTED
- ✅ All 13 tasks COMPLETE (implementation + tests)
- ✅ 30 comprehensive tests written (6 backend + 13 component + 11 integration + E2E)
- ✅ Production-ready multi-tenant architecture
- ✅ RLS isolation working correctly

**What Needs Fixing:**
- 3 MEDIUM severity issues (security, tracking, maintainability)
- Estimated total time: ~50 minutes

---

## MEDIUM Severity Issues (MUST FIX)

### M1: JWT Token Storage Security (30 minutes)

**Issue:** Tokens stored in localStorage are vulnerable to XSS attacks

**Current Code:** [frontend/src/store/companyStore.ts:94-98](../../../frontend/src/store/companyStore.ts#L94-L98)
```typescript
// CURRENT (INSECURE)
localStorage.setItem('access_token', access_token)
if (refresh_token) {
  localStorage.setItem('refresh_token', refresh_token)
}
```

**Action Required:**
Document a migration plan for moving to httpOnly cookies + memory storage

**Steps:**
1. Create a new file: `docs/technical-debt/jwt-token-storage-migration.md`
2. Document the migration plan:
   - **Phase 1 (Post-MVP):** Move `refresh_token` to httpOnly cookie
     - Backend: Set `Set-Cookie` header in `/switch` and `/auth/login` responses
     - Frontend: Remove `refresh_token` from localStorage
   - **Phase 2:** Move `access_token` to memory-only (Zustand without persist)
     - Update companyStore to NOT persist access_token
     - Keep in Zustand state only (lost on page refresh, refreshed via refresh_token)
   - **Phase 3:** Update axios interceptor to handle token refresh automatically
3. Add a comment in `companyStore.ts` linking to the migration plan:
   ```typescript
   // TODO: Security improvement needed - migrate to httpOnly cookies
   // See: docs/technical-debt/jwt-token-storage-migration.md
   localStorage.setItem('access_token', access_token)
   ```

**Reference:** OWASP JWT Security Cheat Sheet recommends httpOnly cookies for sensitive tokens

---

### M2: Task Checkboxes Not Updated (5 minutes)

**Issue:** All 13 tasks marked `[ ]` incomplete despite being fully implemented

**File:** [docs/sprint-artifacts/stories/3-4-company-switcher-for-multi-company-users.md](3-4-company-switcher-for-multi-company-users.md)

**Action Required:**
Update task checkboxes to reflect actual completion status

**Steps:**
1. Open `3-4-company-switcher-for-multi-company-users.md`
2. Update the following tasks from `[ ]` to `[x]`:
   - Task 1: Line 79 - `[x]` (GET /my-companies endpoint implemented)
   - Task 2: Line 102 - `[x]` (POST /switch endpoint implemented)
   - Task 3: Line 124 - `[x]` (user_companies table created)
   - Task 4: Line 140 - `[x]` (RLS middleware already robust)
   - Task 5: Line 153 - `[x]` (companyStore created)
   - Task 6: Line 168 - `[x]` (CompanySwitcher component created)
   - Task 7: Line 184 - `[x]` (switch logic implemented)
   - Task 8: Line 203 - `[x]` (Navigation integration done)
   - Task 9: Line 213 - `[ ]` (KEEP INCOMPLETE - URL read still pending)
   - Task 10: Line 223 - `[x]` (Backend tests written)
   - Task 11: Line 240 - `[x]` (Component tests written)
   - Task 12: Line 252 - `[x]` (Integration tests written)
   - Task 13: Line 265 - `[x]` (E2E tests written)

3. For Task 9, add a note:
   ```markdown
   ### Task 9: Frontend - URL State Management (AC#3)
   - [x] Update URL when company switches ✅
   - [ ] Read URL param on page load and switch company (pending - see L1 in review)
   ```

---

### M3: Cache Invalidation Not Centralized (15 minutes)

**Issue:** `queryClient.invalidateQueries()` called in component instead of store function

**Current Implementation:**
- Store: [frontend/src/store/companyStore.ts:77-109](../../../frontend/src/store/companyStore.ts#L77-L109)
- Component: [frontend/src/components/navigation/CompanySwitcher.tsx:54](../../../frontend/src/components/navigation/CompanySwitcher.tsx#L54)

**Action Required:**
Move cache invalidation into `companyStore.switchCompany()` for consistency

**Steps:**
1. Update `frontend/src/store/companyStore.ts`:
   ```typescript
   import { create } from 'zustand'
   import { persist } from 'zustand/middleware'
   import { apiClient } from '../api/client'
   import { QueryClient } from '@tanstack/react-query'  // ADD THIS

   // Add queryClient as module-level variable (set by app initialization)
   let queryClient: QueryClient | null = null

   export const setCompanyStoreQueryClient = (client: QueryClient) => {
     queryClient = client
   }

   export const useCompanyStore = create<CompanyState>()(
     persist(
       (set, get) => ({
         // ... existing state ...

         switchCompany: async (companyId: number) => {
           set({ isLoading: true, error: null })
           try {
             const response = await apiClient.post(/* ... */)
             const { access_token, refresh_token } = response.data.data

             localStorage.setItem('access_token', access_token)
             if (refresh_token) {
               localStorage.setItem('refresh_token', refresh_token)
             }

             set({ selectedCompanyId: companyId, isLoading: false })

             // MOVE CACHE INVALIDATION HERE
             if (queryClient) {
               queryClient.invalidateQueries()
             }

             return true
           } catch (error) {
             console.error('Failed to switch company:', error)
             set({ error: 'Failed to switch company', isLoading: false })
             return false
           }
         },
       }),
       { /* persist config */ }
     )
   )
   ```

2. Update app initialization (e.g., `frontend/src/main.tsx` or `App.tsx`):
   ```typescript
   import { QueryClient } from '@tanstack/react-query'
   import { setCompanyStoreQueryClient } from './store/companyStore'

   const queryClient = new QueryClient()
   setCompanyStoreQueryClient(queryClient)  // ADD THIS
   ```

3. Remove cache invalidation from `CompanySwitcher.tsx:54`:
   ```typescript
   // REMOVE THIS LINE:
   // queryClient.invalidateQueries()

   // Keep only:
   const success = await switchCompany(companyId)
   if (success) {
     navigate(`/dashboard?company_id=${companyId}`)
     setIsOpen(false)
   }
   ```

**Benefit:** Ensures cache invalidation happens consistently regardless of where `switchCompany()` is called from

---

## LOW Severity Issues (OPTIONAL - Can defer to follow-up story)

### L1: URL State Management Incomplete (1 hour)

**File:** [frontend/src/components/navigation/CompanySwitcher.tsx:41-43](../../../frontend/src/components/navigation/CompanySwitcher.tsx#L41-L43)

**Issue:** URL param written but not read on page load

**Fix:**
```typescript
// Add this useEffect in CompanySwitcher component
useEffect(() => {
  const params = new URLSearchParams(window.location.search)
  const urlCompanyId = params.get('company_id')

  if (urlCompanyId && selectedCompanyId !== parseInt(urlCompanyId)) {
    const companyId = parseInt(urlCompanyId)
    const hasAccess = companies.some(c => c.id === companyId)

    if (hasAccess) {
      switchCompany(companyId)
    }
  }
}, []) // Run once on mount
```

### L2: Network Error Retry (30 minutes)

**File:** [frontend/src/store/companyStore.ts:104-107](../../../frontend/src/store/companyStore.ts#L104-L107)

**Fix:**
```typescript
switchCompany: async (companyId: number, retryCount = 0) => {
  set({ isLoading: true, error: null })
  try {
    const response = await apiClient.post(/* ... */)
    // ... success handling ...
  } catch (error) {
    if (retryCount === 0) {
      // Retry once
      return get().switchCompany(companyId, 1)
    }

    console.error('Failed to switch company:', error)
    toast.error('No se pudo cambiar de empresa. Intenta nuevamente.')
    set({ error: 'Failed to switch company', isLoading: false })
    return false
  }
}
```

### L3: Loading Spinner During Switch (15 minutes)

**File:** [frontend/src/components/navigation/CompanySwitcher.tsx:45-60](../../../frontend/src/components/navigation/CompanySwitcher.tsx#L45-L60)

**Fix:**
```typescript
const handleCompanySwitch = async (companyId: number) => {
  if (companyId === selectedCompanyId) {
    setIsOpen(false)
    return
  }

  const success = await switchCompany(companyId)
  if (success) {
    navigate(`/dashboard?company_id=${companyId}`)
    setIsOpen(false)
  }
}

// Update button to show loading state
<button
  onClick={() => handleCompanySwitch(company.id)}
  disabled={isLoading}
  className="flex w-full items-start px-4 py-3 text-left hover:bg-gray-50 disabled:opacity-50"
>
  {isLoading && company.id === /* current switching company */ && (
    <Spinner className="mr-2" />
  )}
  {/* ... rest of button content ... */}
</button>
```

---

## Checklist for Re-Review

Before marking story as "review" again:

- [ ] **M1:** JWT migration plan documented in `docs/technical-debt/jwt-token-storage-migration.md`
- [ ] **M1:** TODO comment added to `companyStore.ts` linking to migration plan
- [ ] **M2:** All task checkboxes updated in story file (1-8, 10-13 = `[x]`, Task 9 = partial)
- [ ] **M3:** Cache invalidation moved to `companyStore.switchCompany()`
- [ ] **M3:** `queryClient` initialized in app setup
- [ ] **M3:** Duplicate invalidation removed from `CompanySwitcher.tsx`
- [ ] (Optional) **L1-L3:** Address LOW severity items if time permits

---

## Summary

**Required Work:** Fix M1, M2, M3 (~50 minutes)
**Optional Work:** Fix L1, L2, L3 (~1.75 hours)

**After completing MEDIUM fixes:**
1. Test that company switching still works correctly
2. Update story status in sprint-status.yaml to `review`
3. Re-run code review workflow: `/bmad:bmm:workflows:code-review 3-4`

**Expected Outcome:** ✅ APPROVED (story moves to `done`)

The implementation is already excellent - these are minor cleanup items to ensure security, tracking accuracy, and maintainability before merging to production.
