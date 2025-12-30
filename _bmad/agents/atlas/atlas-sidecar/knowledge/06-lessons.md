# Atlas Knowledge: Historical Lessons (Retrospectives)

> **Fragment:** 06-lessons
> **Sources:** Retrospective Notes, Code Reviews
> **Last Sync:** 2025-12-29

---

## What Worked

### 1. Developer → Reviewer Workflow (Epic 5)

> *"Without doing the review we would have had many more issues. Doing those reviews worked really well on this epic."* - Gabe

- Every story developed then reviewed before marking done
- Reviews built confidence in the code
- No major gaps found in stories - workflow is working
- The absence of major issues in review indicates high development standards

### 2. Course Corrections Are Valuable (Epic 4.5)

> *"Stopping the task of replacing the analytics engine and pivoting to integrate the existing gabeda_core was a huge overhaul and a huge endeavor - but we tackled it successfully and now we're ready to produce value."* - Gabe

- Recognized mid-Epic 4 that gabeda_core wasn't being utilized
- Made the hard decision to pause and integrate properly
- Created Epic 4.5 as an intervention rather than continuing down wrong path
- Result: Solid foundation instead of fragile reimplementation

### 3. Testing Documentation Excellence (Epic 3)

- 10 new testing docs created (2,419+ lines total)
- CI performance improved 90% (15-20 min → <2 min)
- All event loop issues solved and documented
- Async testing patterns codified for future reference

### 4. Chilean UX Standards (Epic 3)

- 48px touch targets implemented throughout
- Spanish-first labels and error messages
- America/Santiago default timezone
- RUT input mask with proper formatting

---

## What Failed

### 1. Testing Infrastructure Consumed Too Much Time (Epic 3)

- Stories 3-0-1 through 3-0-10 (10 stories!) spent on testing infrastructure
- pytest-asyncio event loop issues blocked all async tests
- No clear guidance on which tests were critical vs. deferrable

**User Feedback (Gabe):**
> "We spent too much time trying to fix our testing base. Something that may have helped was some kind of document that tells us 'this testing is critical', 'this is high', 'this is medium', 'this is low' so we can prioritize and proceed with feature creation."

**Resolution:** Created Testing Priority Matrix (Epic 3 Action Item #1)

### 2. Deployed Software That Didn't Work (Epic 5)

- All tests passed, but actual deployed application was broken
- Login page didn't even load
- Time wasted on back-and-forth manual testing

**User Feedback (Gabe):**
> "We deployed some version of the software that didn't actually work on the login level page. At least the login page should load."

**Resolution:** Post-deployment smoke test infrastructure (Story 6-0-1)

### 3. Architectural Disconnect - Existing Engine Not Used (Epic 4.5)

- Epic 4 designed without explicit integration points for gabeda_core
- Story 4-6 (Aggregation) was essentially reimplementing what gabeda_core already does
- Epic planning didn't include "Integrate gabeda_core" story

**User Feedback (Gabe):**
> "We already had the mapping process in place but we didn't really integrate that with the core DA, the Gabeda DA core, until now. That was something that we should have envisioned before."

**Resolution:** Asset Audit step added to epic planning checklist

---

## Patterns to Avoid

### 1. Don't Let Coverage Block Features

Coverage targets should guide, not block. A 70% target shouldn't stop a 65% story from merging if core functionality works.

### 2. Don't Skip Post-Deployment Verification

Unit tests passing doesn't mean the app works. Always verify deployments with smoke tests.

### 3. Don't Reimplement - Integrate First

When a reusable component exists, the first story should be "Integrate X" not "Build X from scratch."

### 4. Don't Batch Completions

Mark todos as completed immediately after finishing, not all at once.

### 5. Don't Forget Test User Reset

brownbullforest@gmail.com and khujta@gmail.com must always be resettable by cleanup scripts.

---

## Hard-Won Wisdom

### Epic-Level Lessons

| Epic | Key Lesson |
|------|------------|
| Epic 1 | Early deployment catches integration issues early |
| Epic 2 | Rate limiting essential for auth endpoints |
| Epic 3 | Testing Priority Matrix - prioritize by risk, not coverage % |
| Epic 4 | Update cleanup script with every new model |
| Epic 4.5 | Asset Audit before epic planning - integrate, don't reimplement |
| Epic 5 | Developer→Reviewer workflow works; post-deployment smoke tests essential |
| Epic 6 | Infrastructure improvements (6-0.x) before feature work |

### Process Agreements

From `docs/team-standards.md`:

1. **Asset Audit Before Epic Planning** - Before writing stories for a feature area, explicitly audit the codebase for existing engines, libraries, or modules that could be reused.

2. **Integration First, Implementation Second** - When a reusable component exists, the first story should be integration.

3. **Testing Priority Matrix** - Use CRITICAL/HIGH/MEDIUM/LOW to focus testing effort.

4. **Cleanup Scripts Are Infrastructure** - Treat `scripts/cleanup_all_test_data.py` as a first-class citizen. Update with every new model.

5. **Dynamic Test Data** - Always use `datetime.now().year` to avoid stale year issues.

6. **Shared Component Coordination** - When creating shared components, add task to identify and update existing implementations.

---

## Retrospective Continuity Tracker

### Completed Action Items

| Epic | Action Item | Status |
|------|-------------|--------|
| Epic 2 | Document async testing patterns | ✅ Done |
| Epic 2 | CI Optimization | ✅ Done (90% faster) |
| Epic 2 | Fix event loop errors | ✅ Done (0 remaining) |
| Epic 3 | Testing Priority Matrix | ✅ Done |
| Epic 3 | Apply testing priorities | ✅ Done |
| Epic 4.5 | Asset Audit in epic planning | ✅ Applied |
| Epic 4.5 | Update Story 4-6 status | ✅ Done |
| Epic 4.5 | Implement enrichment trigger | ✅ Done |
| Epic 5 | Post-deployment smoke tests | ✅ Story 6-0-1 |
| Epic 5 | Production test credentials | ✅ Story 6-0-2 |
| Epic 5 | Component integration checklist | ✅ Story 6-0-3 |

### Pending Action Items

| Epic | Action Item | Priority |
|------|-------------|----------|
| Epic 3 | Fix remaining 26 business logic test failures | LOW |
| Epic 3 | Address datetime.utcnow deprecation (557 warnings) | LOW |
| Epic 4.5 | gabeda_core ADR | MEDIUM |

---

## Deployment Lesson (2025-12-11)

**Context:** CI workflow was failing despite passing tests locally.

**Issue:** Scheduled workflows trigger at predictable times, creating race conditions with build steps.

**Resolution:**
1. Disable scheduled workflow triggers
2. Use on-push/on-PR triggers only
3. Let CI build cache naturally (no forced scheduling)

**Lesson:** Avoid scheduled CI workflows for test suites - they add complexity without value for most projects.

---

## Epic 7 Story 7-1: Extend Don't Rebuild (2025-12-29)

**Context:** Story 7-1 specified creating new `sector_aggregation_task` and new infrastructure, but Epic 6 already implemented most of it.

**Discovery:** Epic 6 (Performance Index) already had:
- `SectorAverage` model with `sector_id`, `period_month`, `avg_monthly_revenue`
- `calculate_sector_averages_task` with k-anonymity enforcement
- `Company.opt_in_benchmarking` and `Company.sector_id` columns
- Nightly task scheduling at 3:30 AM UTC

**Resolution:**
1. Extended existing migration instead of creating parallel schema
2. Added percentile columns (`p25`, `median`, `p75`, `p90`, `is_demo_data`) to existing table
3. Updated existing task with percentile calculations using PostgreSQL `percentile_cont`
4. Added Redis caching layer to existing task

**Lesson:** When story specs seem to duplicate existing work, investigate the codebase first. Story 7-1 became an extension of Epic 6 infrastructure rather than a parallel implementation. This applies the Epic 4.5 lesson: "Integrate, don't reimplement."

### Code Review Findings (2025-12-29)

**Issues Fixed:**
1. Tasks not marked complete in story file - fixed (28 subtasks → 25 complete, 3 deferred)
2. Schema deviation not documented - added "Issues Encountered" section
3. Missing code comment for sync Redis pattern - added explanation

**Deferred Items:**
- Task 4.6: Prometheus metrics - create dedicated observability story
- Task 10: Documentation - defer to tech-writer agent
- AC8 performance test - requires production validation

**Pattern Reinforcement:** Adversarial code review identified documentation gaps even when implementation is correct. Stories must have accurate task completion status.

---
