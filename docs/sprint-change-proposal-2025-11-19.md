# Sprint Change Proposal - RLS Testing & Epic 3 Readiness

**Date:** 2025-11-19
**Project:** masmecrece
**Workflow:** Correct-course
**Author:** BMad Method (with Gabe - Scrum Master)
**Status:** Ready for Implementation

---

## Executive Summary

During Story 3-0-3 (Fix Specific Failing Tests), GitHub Actions test fixing revealed critical security test failures. The RLS (Row-Level Security) tenant isolation tests show **0% pass rate with 7 security audit failures**. This blocks Epic 3 multi-tenant feature development since we cannot verify tenant isolation is working correctly.

**Recommendation:** Create SPIKE story to investigate RLS failures, then fix before proceeding with Epic 3 Story 3.1.

**Impact:** +1-2 days timeline impact before starting Epic 3 features, no MVP scope change.

---

## Section 1: Issue Summary

### Problem Statement

**Triggering Story:** Story 3-0-3 (Fix Specific Failing Tests)

**Issue Discovery:** While fixing GitHub Actions test failures, scope expanded beyond initial estimates, revealing critical security test failures:
- **RLS tenant isolation tests: 0% pass rate (0/14 tests passing)**
- **Security audit tests: 7 FAILURES** related to multi-tenant isolation
- **Epic 3 blocked:** Cannot safely implement Stories 3.1-3.7 (multi-tenant features) without RLS verification

### Context

**Story 3-0-3 Outcomes (Completed 2025-11-19):**
- ✅ Fixed critical async_db regression (unblocked User CRUD tests: 0% → 91%)
- ✅ Achieved 67.7% test coverage (close to 70% architecture goal)
- ✅ Fixed event loop issues from Story 3-0-1
- ❌ Discovered RLS tests have NEVER been passing (0% pass rate)
- ❌ Scope expansion led to Story 3-0-4 (SlowAPI headers - LOW priority follow-up)

**Senior Review #2 Warning (Story 3-0-3):**
> "Epic 3 should not proceed with multi-tenant features until RLS tests pass"
> "RLS test failures are a blocking concern for Epic 3"
> "Multi-tenant features should not proceed until tenant isolation can be verified in tests"

**Root Issue:** Epic 1 Story 1.8 (Multi-Tenant Security Audit Suite) was marked "done" but security tests were never verified as passing. We assumed RLS worked, but have no test evidence.

### Evidence

**Failed Security Tests (from Story 3-0-3 CI Evidence):**
1. `test_jwt_with_invalid_signature_rejected` - JWT signature validation issue
2. `test_tenant_b_cannot_access_tenant_a_companies` - **RLS VIOLATION** (cross-tenant access not blocked)
3. `test_direct_database_query_bypassing_application` - **RLS BYPASS** (direct queries not filtered)
4. `test_rls_context_switching` - **Tenant switching broken** (context not updating)
5. `test_helper_function_attempt_cross_tenant_query` - **Cross-tenant access detected**
6. `test_no_bypass_rls_grants_exist` - **BYPASSRLS privilege detected** on test database user
7. `test_connection_pool_issue` - RLS connection pooling problems

**CI Run:** https://github.com/Brownbull/ayni/actions/runs/19516228006

**Current Epic 3 Status:**
- Stories 3.1-3.7 in "ready-for-dev" state
- Cannot safely proceed until RLS security is verified
- Multi-tenant features (company creation, locations, company switcher) all depend on working RLS

---

## Section 2: Impact Analysis

### Epic Impact

**Epic 3: Company & Multi-Location Management**
- **Status:** BLOCKED until RLS testing is resolved
- **Stories Affected:** All 7 stories (3.1-3.7) depend on multi-tenant isolation
- **Timeline Impact:** +1-2 days for RLS investigation spike and fix

**Specific Story Impacts:**
- **Story 3.1** (Company creation flow): BLOCKED - Cannot create companies without verified tenant isolation
- **Story 3.2** (Playground demo company): BLOCKED - Demo data must respect RLS policies
- **Story 3.3** (Multi-location management): BLOCKED - Location data must be tenant-isolated
- **Stories 3.4-3.7**: BLOCKED - All depend on working multi-tenant foundation

**Epic 1 Retrospective Finding:**
- Story 1.8 (Multi-Tenant Security Audit Suite) was marked "done" in Epic 1
- Security audit tests exist but were never verified as passing
- Issue went undetected until Story 3-0-3 comprehensive test analysis

### Artifact Conflicts

**PRD Conflicts:**
- **FR2.7:** "Isolated data (no cross-contamination)" - Currently UNVERIFIED by tests
- **Multi-tenancy:** Core MVP requirement, cannot be removed from scope

**Architecture Conflicts:**
- **Key Principle:** "Multi-tenant isolation via PostgreSQL Row-Level Security"
- **Security Architecture:** RLS is foundational - database-level enforcement prevents code bypasses
- **Current State:** Architecture ASSUMES RLS works, but have no passing tests proving it
- **Impact:** Medium confidence gap - architecture is correct, implementation verification missing

**Definition of Done Gap:**
- Current DoD may not explicitly require "security tests passing" for Epic 3 stories
- Need to add security gate requirements to Epic 3 story DoD

### Story-Level Changes Required

**Immediate Actions:**
1. ✅ **Create Story 3-0-5 (SPIKE):** "RLS Test Investigation & Fix Strategy" (2-4 hours)
2. ✅ **Update Story 3-0-4:** Move from "backlog" to "deferred-post-mvp" (LOW priority)
3. ✅ **Block Story 3.1:** Change status from "ready-for-dev" to "blocked" (dependency on 3-0-5)
4. ✅ **Create Testing Gates:** Define Epic 3 testing requirements clearly

**Follow-up Actions (After Spike):**
- **If GO Decision:** Create Story 3-0-6 "Fix RLS Tenant Isolation Tests" (estimated 8-12 hours)
- **If NO-GO Decision:** Document mitigation strategy, escalate to Product Owner for scope decision

---

## Section 3: Recommended Approach

### Selected Path: Option 1 - Direct Adjustment

**Strategy:** Fix blocking security issue before building features, defer nice-to-have tests

**Immediate Actions (Before Story 3.1):**

#### 1. Create Story 3-0-5 (SPIKE): RLS Test Investigation & Fix Strategy

**Type:** SPIKE (investigation story, time-boxed)
**Priority:** HIGH - BLOCKING Story 3.1
**Estimated Effort:** 2-4 hours

**Deliverables:**
- Root cause analysis of all 7 RLS test failures
- Categorization: test infrastructure vs. application code vs. environment
- Fix strategy document with approach, effort estimate, and risk assessment
- GO/NO-GO decision on fixing before Story 3.1

**Acceptance Criteria:**
1. Understand WHY tests fail (not just THAT they fail)
2. Define specific fix strategy with realistic effort estimate
3. Make informed GO/NO-GO decision with clear rationale

**Decision Criteria:**
- **GO:** If fix is <12 hours and low risk → Proceed with Story 3-0-6 before Story 3.1
- **NO-GO:** If fix is >12 hours or requires architecture changes → Escalate to Product Owner

#### 2. Based on Spike, Execute Fix Strategy

**Path A (Most Likely): Create Story 3-0-6 "Fix RLS Tenant Isolation Tests"**
- **Priority:** HIGH - BLOCKING Story 3.1
- **Estimated Effort:** 8-12 hours (based on Story 3-0-3 async_db fix complexity)
- **Target:** 100% security audit test pass rate (7/7 tests)
- **Deliverables:** All RLS tests passing, security verified

**Path B (If Major Blocker Discovered): Document Mitigation Strategy**
- Manual security verification for Epic 3 stories
- Defer automated RLS tests to Epic 4
- Clear documentation of security assumptions
- Product Owner approval required

#### 3. Defer Story 3-0-4 to Post-MVP

**Story:** 3-0-4 (Fix SlowAPI Rate Limit Headers in Tests)
**Current Status:** backlog
**New Status:** deferred-post-mvp
**Rationale:**
- Headers are informational only (X-RateLimit-Limit, X-RateLimit-Remaining, X-RateLimit-Reset)
- Core rate limiting FUNCTIONALITY works correctly (429 responses, Retry-After headers)
- SlowAPI + httpx.AsyncClient architectural limitation identified
- 14 failing tests are header-presence assertions, not functional failures
- LOW priority - defer to post-MVP

#### 4. Define Epic 3 Testing Gates

**Gate 1: Epic 3 Entry (Before Story 3.1)**
- Security Audit Tests: **100% pass rate (7/7 tests)**
- Rationale: Multi-tenant isolation is THE core security requirement

**Gate 2: Mid-Epic Check (After Story 3.3)**
- Company CRUD Tests: **90% pass rate**
- Location CRUD Tests: **90% pass rate**
- Existing tests: **Current pass rates maintained**

**Gate 3: Epic 3 Completion (After Story 3.7)**
- All Epic 3 Feature Tests: **80% pass rate**
- Security Audit Tests: **100% pass rate maintained**
- Overall Test Coverage: **≥70%** (current: 67.7%)

**Continuous: Every Commit**
- No regressions in existing test pass rates

### Rationale for Recommended Approach

**Why Direct Adjustment (Option 1)?**
1. ✅ **Security First:** RLS isolation is THE core security requirement for multi-tenant SaaS
2. ✅ **Minimal Delay:** SPIKE (2-4 hours) provides decision clarity without blocking indefinitely
3. ✅ **Risk Mitigation:** Fixing RLS before building features prevents massive refactoring later
4. ✅ **Senior Review Guidance:** Explicit warning not to proceed with multi-tenant features until RLS tests pass
5. ✅ **Aligns with CI/CD Strategy:** "Option B - Minimal viable CI/CD" = Fix blocking issues, defer nice-to-haves

**Why NOT Rollback (Option 2)?**
- Would lose 40+ hours of valuable infrastructure work (Stories 3-0-1, 3-0-2, 3-0-3)
- Wouldn't solve the RLS problem (existed before these stories)
- Story 3-0-3 delivered major value: async_db fix, 67.7% coverage, User CRUD 0% → 91%

**Why NOT MVP Review (Option 3)?**
- This is a TESTING problem, not a feature feasibility problem
- Epic 3 (multi-tenant features) cannot be removed from MVP - it's core functionality
- RLS is foundational security - also cannot be removed
- Issue is test infrastructure verification, not architectural impossibility

**Trade-offs Accepted:**
- +1-2 days timeline impact before starting Epic 3 features (spike + fix)
- Deferring Story 3-0-4 (SlowAPI headers) to post-MVP
- Accepting ~30 event loop cleanup errors as known limitation (non-blocking)

---

## Section 4: Detailed Change Proposals

### Change #1: Update sprint-status.yaml

**File:** `docs/sprint-artifacts/sprint-status.yaml`

**Changes:**
1. Story 3-0-4 status: `backlog` → `deferred-post-mvp`
   - Add note: "Deferred: 2025-11-19 (Correct-course decision: informational headers only, defer to post-MVP)"

2. Add Story 3-0-5: `ready-for-dev`
   - Story: "3-0-5-rls-test-investigation-spike"
   - Status: ready-for-dev
   - Priority: HIGH - BLOCKING Story 3.1
   - Note: "SPIKE story | Source: Correct-course workflow (2025-11-19) | Goal: Understand WHY RLS tests fail, define fix strategy | Estimated: 2-4 hours"

3. Story 3.1 status: `ready-for-dev` → `blocked`
   - Add note: "BLOCKED by Story 3-0-5 (RLS investigation spike) - Cannot proceed with multi-tenant features until RLS security is verified"

### Change #2: Create Story 3-0-5 File

**File:** `docs/sprint-artifacts/stories/3-0-5-rls-test-investigation-spike.md` (NEW)

**Content:** Complete SPIKE story with:
- Clear investigation objectives (root cause analysis, fix strategy, go/no-go decision)
- 3 acceptance criteria (root cause, fix strategy, decision made)
- 5 tasks (analyze test infrastructure, analyze application code, reproduce failures, define strategy, present findings)
- Time-boxed to 2-4 hours
- References to Story 3-0-3 evidence and Architecture document

### Change #3: Create Testing Gates Documentation

**File:** `docs/sprint-artifacts/epic-3-testing-gates.md` (NEW)

**Content:** Comprehensive testing gates document with:
- Gate 1: 100% security tests before Story 3.1
- Gate 2: 90% company/location CRUD tests after Story 3.3
- Gate 3: 80% all tests + 70% coverage after Story 3.7
- Continuous: Maintain existing pass rates
- Deferred tests documented (Story 3-0-4, email verification, event loop errors)
- Test execution commands for developers
- Decision history for transparency

---

## Section 5: Implementation Handoff

### Development Team (Technical Execution)

**Responsible For:**
- Implementing Story 3-0-5 (SPIKE) - RLS Test Investigation
- Implementing Story 3-0-6 (Fix RLS Tests) if GO decision
- Ensuring Epic 3 stories meet testing gate requirements

**Deliverables:**
- Story 3-0-5: Root cause analysis document, fix strategy, effort estimate, decision
- Story 3-0-6 (if created): Working RLS tests with 100% pass rate (7/7 tests)
- Epic 3 stories: Feature tests passing per defined gates

**Timeline:**
- Story 3-0-5 (SPIKE): 2-4 hours
- Story 3-0-6 (if GO): 8-12 hours
- Total Epic 3 delay: 1-2 days before starting Story 3.1

### Scrum Master (Gabe) - Backlog Management

**Responsible For:**
- Creating Story 3-0-5 in sprint backlog (HIGH priority, ready-for-dev)
- Moving Story 3-0-4 to post-MVP backlog (LOW priority, deferred)
- Updating sprint-status.yaml with new story states
- Blocking Story 3.1 until Gate 1 passes (100% security tests)
- Managing Epic 3 story readiness and dependencies

**Deliverables:**
- Updated sprint-status.yaml with all changes
- Story 3-0-5 file created and tracked
- Epic 3 testing gates document published
- Clear story dependencies documented (3-0-5 blocks 3.1)

**Timeline:**
- Sprint artifact updates: Immediate (30 minutes)
- Story 3-0-5 oversight: 2-4 hours (review spike findings, make GO/NO-GO decision)

### Product Owner (Escalation if Needed)

**Escalation Trigger:**
- If Story 3-0-5 spike reveals fix effort >12 hours
- If fix requires architecture changes or scope reduction
- If NO-GO decision requires MVP scope adjustment

**Not Needed For:**
- Current plan (spike + expected fix within 8-12 hours)
- Deferring Story 3-0-4 (LOW priority, approved by Scrum Master)
- Testing gate definitions (Scrum Master authority)

---

## Section 6: Success Criteria

**Story 3-0-5 (SPIKE) Success:**
- ✅ Clear understanding of WHY RLS tests fail (not just THAT they fail)
- ✅ Categorized all 7 failures (test vs. application vs. environment)
- ✅ Fix strategy defined with realistic effort estimate and risk assessment
- ✅ GO/NO-GO decision made with clear rationale

**Story 3-0-6 Success (if GO decision):**
- ✅ All 7 security audit tests passing (100% pass rate)
- ✅ RLS tenant isolation verified in test environment
- ✅ Cross-tenant access properly blocked
- ✅ No regressions in existing tests

**Epic 3 Readiness:**
- ✅ Gate 1 PASSED: 100% security audit tests
- ✅ Story 3.1 unblocked and ready to start
- ✅ Clear testing expectations defined for all Epic 3 stories
- ✅ No MVP scope reduction required

**Overall Project Health:**
- ✅ Security-first approach maintained (verify before building)
- ✅ Testing strategy clarified (minimal viable CI/CD, expand with features)
- ✅ Technical debt addressed proactively (RLS tests fixed before features)
- ✅ Timeline impact minimal (+1-2 days vs. weeks of potential refactoring)

---

## Section 7: Risk Assessment

### Risks Mitigated by This Approach

**Risk #1: Building Multi-Tenant Features with Broken Security** ⬇️ HIGH → LOW
- **Before:** 0% RLS test pass rate, no security verification
- **After:** 100% RLS test pass rate required before Story 3.1
- **Mitigation:** SPIKE identifies issues early, fix before building features

**Risk #2: Massive Refactoring if Security Patterns Wrong** ⬇️ HIGH → LOW
- **Before:** Build Stories 3.1-3.7 without RLS verification, discover issues later
- **After:** Verify RLS works before implementing any multi-tenant features
- **Mitigation:** Fixing RLS early means all Epic 3 features built on verified foundation

**Risk #3: Scope Creep in Testing** ⬇️ MEDIUM → LOW
- **Before:** Unclear testing expectations, tendency to expand scope (Story 3-0-3 → 3-0-4)
- **After:** Clear testing gates defined, nice-to-have tests explicitly deferred
- **Mitigation:** Testing gates document provides explicit acceptance criteria

### Remaining Risks

**Risk #4: SPIKE Reveals Larger Issue** 🔴 MEDIUM
- **Scenario:** RLS fix requires >12 hours or architecture changes
- **Impact:** Epic 3 timeline extends beyond 1-2 days, may need Product Owner escalation
- **Mitigation:** SPIKE is time-boxed (2-4 hours), provides early warning for escalation
- **Probability:** Low (likely test infrastructure issue based on Story 3-0-3 patterns)

**Risk #5: Event Loop Cleanup Errors Cause CI Instability** 🟡 LOW
- **Scenario:** ~30 tests with RuntimeError in teardown eventually block CI
- **Impact:** Need to address event loop cleanup (similar to Story 3-0-1 scope)
- **Mitigation:** Accepted as known limitation, monitor CI stability
- **Probability:** Low (tests pass functionally, only cleanup errors)

---

## Section 8: Timeline Impact

**Original Epic 3 Timeline:**
- Stories 3.1-3.7 ready to start immediately (2025-11-19)
- Epic 3 completion: ~2-3 weeks (estimated)

**Revised Epic 3 Timeline:**
- Story 3-0-5 (SPIKE): 2-4 hours (2025-11-19 or 2025-11-20)
- GO/NO-GO Decision: Immediate after spike completion
- Story 3-0-6 (if GO): 8-12 hours (2025-11-20 or 2025-11-21)
- **Stories 3.1-3.7 start:** +1-2 days delay (2025-11-20 or 2025-11-21)
- Epic 3 completion: ~2-3 weeks from revised start date

**Impact on MVP:**
- **Scope:** No change - Epic 3 remains in MVP
- **Quality:** Improved - security verified before features
- **Timeline:** +1-2 days (minimal in context of 16-week MVP timeline)

---

## Appendix A: Related Documents

**Sprint Artifacts:**
- [Sprint Status](docs/sprint-artifacts/sprint-status.yaml) - Current sprint state
- [Story 3-0-3](docs/sprint-artifacts/stories/3-0-3-fix-specific-failing-tests.md) - Source of RLS issue discovery
- [Story 3-0-4](docs/sprint-artifacts/stories/3-0-4-fix-slowapi-rate-limit-headers-in-tests.md) - Deferred to post-MVP

**Project Documentation:**
- [Architecture](docs/architecture.md) - Multi-tenant security requirements
- [Epics](docs/epics.md) - Epic 1 Story 1.8 context
- [PRD FR2.7](docs/PRD/functional-requirements.md) - Tenant isolation requirement

**CI Evidence:**
- [Story 3-0-3 CI Run](https://github.com/Brownbull/ayni/actions/runs/19516228006) - Security test failures
- Story 3-0-3 Senior Review #2 - Detailed RLS failure analysis

---

## Appendix B: Decision History

**2025-11-19 - Correct-Course Workflow:**
- **Trigger:** Story 3-0-3 revealed RLS test failures (0% pass rate)
- **Analysis:** 6-section checklist systematically evaluated impact
- **Decision:** Option 1 - Direct Adjustment (SPIKE → Fix → Epic 3)
- **Approved By:** Gabe (Scrum Master)
- **Rationale:** Security-first, minimal delay, prevents massive refactoring

**Key Decisions Made:**
1. ✅ Create Story 3-0-5 (SPIKE) before Story 3.1
2. ✅ Defer Story 3-0-4 (SlowAPI headers) to post-MVP
3. ✅ Define Epic 3 testing gates (Gate 1: 100% security tests)
4. ✅ Accept event loop cleanup errors as known limitation
5. ✅ CI/CD Strategy: Option B (Minimal viable, expand with features)

---

**End of Sprint Change Proposal**

**Status:** Ready for Implementation
**Next Actions:** Development team begins Story 3-0-5 (SPIKE) immediately
**Expected Completion:** Story 3-0-5 complete within 2-4 hours, GO/NO-GO decision same day
