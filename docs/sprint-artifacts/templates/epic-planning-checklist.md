# Epic Planning Checklist - Five Story Types

**Purpose:** Ensure comprehensive epic planning by considering all five story types, preventing mid-epic scope additions and reactive planning.

**Source:** Epic 2 Retrospective (Action Item #1)
**Created:** 2025-11-18
**Owners:** Bob (Scrum Master) + Alice (Product Owner)

---

## How to Use This Checklist

When planning any new epic:

1. **Review this checklist BEFORE creating epic stories**
2. **For each story type below, ask:** "Does this epic need stories of this type?"
3. **Create placeholder stories** for each type that applies
4. **Estimate complexity** for all story types (not just features)
5. **Include in epic scope** - don't add reactively mid-epic

**Key Principle:** If you don't plan for it upfront, it becomes scope creep mid-epic.

---

## Pre-Development Checklist: Component Reuse

**Source:** Epic 5 Retrospective (Action Item #3)

**Purpose:** Prevent duplicate component implementations like the LocationBreakdownPanel issue in Epic 5.

### Before Creating New Components

When planning stories that involve UI components:

- [ ] **Searched `src/components/`** for similar functionality
- [ ] **Searched codebase** for similar patterns: `grep -r "ComponentName" src/`
- [ ] **Checked [Shared Components Inventory](../../frontend/shared-components.md)**
- [ ] Identified existing components that could be extended: _______________
- [ ] Reason for creating new component (if applicable): _______________

### If Creating a Shared Component

Stories that create reusable components MUST include these tasks:

- [ ] Listed existing implementations that should be updated: _______________
- [ ] Added task to "Update existing consumers to use new shared component"
- [ ] Will update [Shared Components Inventory](../../frontend/shared-components.md) after implementation

### Example: What Went Wrong in Epic 5

1. **Story 5-2** created `LocationBreakdownSection` (internal to AnnualDashboard, 107 lines)
2. **Story 5-5** created `LocationBreakdownPanel` (shared component with bar chart)
3. **AnnualDashboard was NOT updated** to use the new shared component
4. **Bug found in Story 5-9:** Inconsistent UI, duplicate code

**How to Prevent:**
- Story 5-5 should have included: "Update AnnualDashboard.tsx to use LocationBreakdownPanel"
- Code review should have asked: "Did we update existing consumers?"

---

## The Five Story Types

### ✅ 1. Feature Implementation Stories

**What:** Core functionality delivery focused on business value

**When to Create:**
- Every epic (this is the "main" work)
- User-facing features
- Backend APIs, frontend components, database models

**Planning Questions:**
- [ ] What features are we delivering?
- [ ] What are the acceptance criteria for each feature?
- [ ] Which features can be parallelized vs sequential?
- [ ] What's the MVP vs nice-to-have for each feature?

**Examples from Epic 2:**
- Story 2.1: Email/Password Registration & Login
- Story 2.5: Google OAuth 2.0 Integration
- Story 2.6: RBAC Implementation (4 roles)

**Examples for Epic 3:**
- Story 3.1: Company Management (CRUD operations)
- Story 3.2: Multi-Location Management
- Story 3.4: Company Settings & Preferences

**Estimation Tip:** Estimate implementation time (coding + basic unit tests)

---

### ✅ 2. Test Infrastructure Stories

**What:** Scripts, fixtures, utilities, and test data management needed to test features effectively

**When to Create:**
- Epic creates/modifies database entities → need cleanup scripts
- Epic uses new testing patterns → need test fixtures
- Epic requires mock services → need test utilities
- Epic needs test data generation → need seed scripts

**Planning Questions:**
- [ ] Will testing create database pollution? → Need cleanup scripts
- [ ] Will testing require new fixtures (async, auth, etc.)? → Create fixture story
- [ ] Will testing need mock services (email, payments)? → Create mock utilities
- [ ] Will testing need realistic test data? → Create seed data generators

**Examples from Epic 2:**
- Story 2.9: Database Cleanup Scripts (pattern-based deletion)
- Story 2.6: Async test fixtures (should've been Story 2.0)

**Examples for Epic 3:**
- **Story 3.0: Test Infrastructure Setup** (REQUIRED - create first)
  - Cleanup scripts for companies and locations
  - Pattern-based deletion ("Test Company", "Demo Co", etc.)
  - Preserve production test user's data
  - Test fixtures for multi-location scenarios

**Estimation Tip:** Don't skip this - allocate 10-20% of epic effort to test infrastructure

**CRITICAL:** Execute Story X.0 (Test Infrastructure) FIRST, before feature stories

---

### ✅ 3. Comprehensive Testing Stories

**What:** Testing for complex features with combinatorial complexity (N states × M roles = many test scenarios)

**When to Create:**
- Feature has multiple states/variants (RBAC: 4 roles)
- Feature has combinatorial complexity (5 company states × 3 user roles = 15 scenarios)
- Feature has critical edge cases (security, payments, data integrity)
- Integration tests needed (not just unit tests)

**Planning Questions:**
- [ ] Does the feature have multiple roles/states/variants?
- [ ] Calculate combinatorial complexity: N variants × M conditions = how many test scenarios?
- [ ] If >10 test scenarios, should we create sub-stories per variant?
- [ ] What are the critical edge cases (errors, boundary conditions, security)?
- [ ] Do we need both unit tests AND integration tests?

**Examples from Epic 2:**
- Story 2.6: RBAC with 4 roles × multiple permissions = 15 tests
  - **Lesson Learned:** Should've been planned as sub-stories upfront:
    - Story 2.6.1: Owner role tests
    - Story 2.6.2: Manager role tests
    - Story 2.6.3: Analyst role tests
    - Story 2.6.4: Viewer role tests
    - Story 2.6.5: Cross-role integration tests

**Examples for Epic 3:**
- Company with 5 states (draft, active, suspended, cancelled, deleted)
- 3 user roles interact with companies (Owner, Manager, Analyst)
- Combinatorial testing: 5 states × 3 roles = 15 test scenarios
- **Plan as sub-stories:**
  - Story 3.1.1: Owner company management tests
  - Story 3.1.2: Manager company management tests
  - Story 3.1.3: Analyst company management tests (read-only)
  - Story 3.1.4: Company state transition tests
  - Story 3.1.5: Edge cases (deletion with active locations, etc.)

**Estimation Tip:** Combinatorial complexity doesn't scale linearly
- 4 roles ≠ 4× the testing effort
- Estimate each sub-story separately
- Include time for test fixture setup and integration testing

**Formula:** If feature has N variants → estimate N sub-stories for testing

---

### ✅ 4. E2E Testing Stories

**What:** End-to-end tests validating complete user workflows (frontend ↔ backend integration)

**When to Create:**
- Epic delivers user-facing workflows (registration → login → dashboard)
- Epic has frontend + backend integration
- Epic modifies critical user paths (checkout, payments, data upload)

**Planning Questions:**
- [ ] What are the critical user workflows in this epic?
- [ ] Which workflows have frontend + backend interaction?
- [ ] What's the happy path for each workflow?
- [ ] What are the error/edge case workflows (failed login, network errors)?
- [ ] Should E2E tests be part of feature stories or separate?

**Recommendation:** Include E2E test requirement in feature story's Definition of Done (not separate stories)

**Examples from Epic 2:**
- **Should've had:** Story 2.1 includes E2E test for registration → login → dashboard workflow
- **Actually created:** Story 2.9.1 production smoke tests (too late - should've been during feature development)

**Examples for Epic 3:**
- Story 3.1 includes E2E test: Create company → verify company appears in list → edit company → delete company
- Story 3.2 includes E2E test: Create company → add location → assign user to location → verify RBAC
- Story 3.4 includes E2E test: Update company settings → verify changes reflected in dashboard

**Add to Definition of Done:**
- [ ] E2E test written for critical user workflow (if applicable)
- [ ] E2E test passes locally
- [ ] E2E test passes in CI
- [ ] Frontend ↔ backend integration validated

**Estimation Tip:** Add 20-30% to feature story estimate for E2E test creation

**When NOT to create E2E tests:**
- Infrastructure stories (no user-facing workflow)
- Backend-only APIs (use integration tests instead)
- Utilities or helper functions (use unit tests)

---

### ✅ 5. Deployment & Production Validation Stories

**What:** Production deployment, smoke tests, rollback procedures, environment configuration

**When to Create:**
- ALWAYS (every epic includes Story X.N: Production Deployment)
- Epic modifies production infrastructure (new services, migrations)
- Epic requires production-specific configuration (env vars, secrets)

**Planning Questions:**
- [ ] What needs to be deployed? (backend, frontend, database migrations, new services)
- [ ] What environment variables are new or changed?
- [ ] What are the production constraints? (email quotas, database limits, costs)
- [ ] What smoke tests validate production deployment?
- [ ] What's the rollback procedure if deployment fails?
- [ ] Are there production-specific concerns? (data migrations, zero-downtime, feature flags)

**Examples from Epic 2:**
- **Story 2.9.1: Production Deployment & Testing** (added mid-epic - should've been planned upfront)
  - Deploy to Railway (backend) + Render (frontend)
  - Configure SendGrid environment variables
  - Production smoke tests (7 critical scenarios)
  - Rollback procedures documented
  - Production constraints documented (limited email sending, single test user)

**Examples for Epic 3:**
- **Story 3.N: Production Deployment & Testing** (plan upfront)
  - Deploy company management features
  - Database migration for companies and locations tables
  - Production smoke tests: Create company, add location, verify RBAC, delete company
  - Rollback procedure if migration fails
  - Document production constraints (don't create 100 test companies in prod)

**Production Testing Constraints (Reference: docs/TESTING_STRATEGY.md):**
- Railway Pro limits: No intensive database operations
- SendGrid quotas: No mass email sending
- Single test user: brownbullforest@gmail.com
- No load testing in production (use local environment)
- Production = critical smoke tests ONLY (not comprehensive testing)

**Estimation Tip:** Allocate 1 full story (4-8 hours) for deployment + smoke tests + documentation

**CRITICAL:** This story is non-negotiable - ALWAYS include deployment story in epic planning

---

## Epic Planning Workflow

### Phase 1: Review Epic Scope
1. Read epic description and business goals
2. Identify features to deliver (Story Type #1)
3. Assess complexity and dependencies

### Phase 2: Apply Five Story Types Checklist
For each story type (1-5), ask: "Does this epic need stories of this type?"

**Story Type #1: Features** → YES (always)
- List feature stories
- Define acceptance criteria
- Estimate implementation time

**Story Type #2: Test Infrastructure** → Check:
- [ ] Creates/modifies database entities? → Need cleanup scripts (Story X.0)
- [ ] New testing patterns? → Need test fixtures
- [ ] Need mock services? → Create utilities

**Story Type #3: Comprehensive Testing** → Check:
- [ ] Feature has N states/roles/variants? → Estimate N sub-stories
- [ ] Calculate combinatorial complexity
- [ ] Plan sub-stories for each variant

**Story Type #4: E2E Testing** → Check:
- [ ] User-facing workflows? → Add E2E tests to feature story DoD
- [ ] Critical user paths? → Create E2E test scenarios
- [ ] Frontend + backend integration? → Plan E2E validation

**Story Type #5: Deployment** → YES (always)
- Create Story X.N: Production Deployment
- Define smoke tests
- Document rollback procedures
- Identify environment variables

### Phase 3: Create Story Files
1. Create Story X.0 (Test Infrastructure) FIRST
2. Create feature stories (Story X.1, X.2, X.3, etc.)
3. Create deployment story LAST (Story X.N)
4. Add E2E test requirements to feature story DoD

### Phase 4: Estimate Total Epic Effort
- Sum all story estimates
- Add 20% buffer for unknowns
- Verify timeline is realistic

### Phase 5: Sequence Stories
1. **Story X.0** executes FIRST (test infrastructure before features)
2. Feature stories execute in dependency order
3. **Story X.N** executes LAST (deployment after features complete)

---

## Common Planning Mistakes (Lessons from Epic 2)

### ❌ Mistake #1: Planning Only Features
**Problem:** Epic 2 planned 9 feature stories, ended up delivering 14 (5 added mid-epic)

**Why It Happened:** Didn't plan for test infrastructure, comprehensive testing, deployment

**How to Avoid:** Use this checklist - plan all 5 story types upfront

---

### ❌ Mistake #2: Underestimating Testing Complexity
**Problem:** RBAC (4 roles) estimated as "add some tests", actually needed 5 sub-stories

**Why It Happened:** Didn't calculate combinatorial complexity (4 roles × 10 permissions = 40 scenarios)

**How to Avoid:**
- Calculate combinatorial complexity upfront
- N variants → estimate N sub-stories
- Include test fixture setup time

---

### ❌ Mistake #3: Skipping Test Infrastructure
**Problem:** Database cleanup scripts created mid-epic (Story 2.9) after database was already polluted

**Why It Happened:** Assumed testing would "just work" without infrastructure

**How to Avoid:**
- Always create Story X.0 for test infrastructure
- Execute Story X.0 FIRST
- Cleanup scripts prevent pollution, don't fix it after the fact

---

### ❌ Mistake #4: Adding E2E Tests During Deployment
**Problem:** E2E tests created in Story 2.9.1 (deployment), not during feature development

**Why It Happened:** E2E testing not in Definition of Done for feature stories

**How to Avoid:**
- Add E2E test requirement to feature story DoD
- Write E2E tests alongside features
- Validate integration early, not at deployment

---

### ❌ Mistake #5: No Deployment Story
**Problem:** Deployment story (2.9.1) added mid-epic, should've been planned upfront

**Why It Happened:** Assumed CI/CD meant "deployment is automatic"

**How to Avoid:**
- ALWAYS create Story X.N: Production Deployment
- Even with CI/CD, deployment requires planning (env vars, smoke tests, rollback)
- Non-negotiable - include in every epic

---

## Success Metrics

After using this checklist, measure improvement:

**Epic 2 Metrics (Before Checklist):**
- Stories planned: 9
- Stories delivered: 14
- Scope additions: 5 stories (35% increase)
- Mid-epic scope creep: YES

**Epic 3 Target Metrics (With Checklist):**
- Stories planned: X (using 5 story types)
- Stories delivered: X (should match planned)
- Scope additions: 0-1 stories (<10% increase)
- Mid-epic scope creep: NO

**How to Measure Success:**
- Did we plan all 5 story types upfront? (YES/NO)
- Did we add unplanned stories mid-epic? (count)
- Did Story X.0 execute first? (YES/NO)
- Did we include deployment story? (YES/NO)
- Was scope creep <10%? (YES/NO)

**Review at Epic 3 Retrospective:** Did this checklist reduce scope creep?

---

## Template for Epic Planning Session

Use this template during epic planning:

```markdown
# Epic X Planning - Five Story Types Checklist

**Epic:** [Epic number and title]
**Planning Date:** [Date]
**Participants:** [PM, SM, Tech Lead, etc.]

## ✅ Story Type #1: Feature Implementation
- [ ] Story X.1: [Feature name]
- [ ] Story X.2: [Feature name]
- [ ] Story X.3: [Feature name]
- Estimated effort: [hours/points]

## ✅ Story Type #2: Test Infrastructure
- [ ] Story X.0: Test Infrastructure Setup
  - Cleanup scripts for [entities]
  - Test fixtures for [scenarios]
  - Mock services for [integrations]
- Estimated effort: [hours/points]

## ✅ Story Type #3: Comprehensive Testing
- Feature with combinatorial complexity: [feature name]
- Variants: [N states × M roles = X scenarios]
- Sub-stories needed:
  - [ ] Story X.Y.1: [Variant 1 tests]
  - [ ] Story X.Y.2: [Variant 2 tests]
  - [ ] Story X.Y.3: [Variant 3 tests]
- Estimated effort: [hours/points]

## ✅ Story Type #4: E2E Testing
- Critical user workflows:
  - [ ] Workflow 1: [description]
  - [ ] Workflow 2: [description]
- E2E tests added to feature story DoD: YES/NO
- Estimated effort: [included in feature stories +20-30%]

## ✅ Story Type #5: Deployment & Production Validation
- [ ] Story X.N: Production Deployment & Testing
  - Deploy: [backend/frontend/migrations]
  - Environment variables: [list new/changed vars]
  - Smoke tests: [list critical scenarios]
  - Rollback procedure: [documented in DEPLOYMENT.md]
- Estimated effort: [hours/points]

## Total Epic Effort
- Feature stories: [hours/points]
- Test infrastructure: [hours/points]
- Comprehensive testing: [hours/points]
- E2E testing: [included above]
- Deployment: [hours/points]
- **Total:** [hours/points]
- **With 20% buffer:** [hours/points]

## Story Sequencing
1. Story X.0: Test Infrastructure (FIRST)
2. Story X.1-X.N: Features (dependency order)
3. Story X.N: Production Deployment (LAST)
```

---

## Checklist Version History

- **v1.0** (2025-11-18): Initial version created from Epic 2 Retrospective lessons
- Source: Epic 2 Retrospective Action Item #1
- Next review: After Epic 3 completion

---

**Questions? Feedback?**
- Contact: Bob (Scrum Master) or Alice (Product Owner)
- This checklist will be updated after each epic based on lessons learned
