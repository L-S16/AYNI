# Contributing to MasMeCrece

Thank you for contributing to MasMeCrece! This document outlines our development process, quality standards, and expectations for all contributors.

## Table of Contents

- [Getting Started](#getting-started)
- [Development Workflow](#development-workflow)
- [Definition of Done](#definition-of-done)
- [Pre-Review Checklist](#pre-review-checklist)
- [Testing Standards](#testing-standards)
- [Code Review Process](#code-review-process)
- [Commit Guidelines](#commit-guidelines)
- [Pull Request Guidelines](#pull-request-guidelines)

---

## Getting Started

### Prerequisites

- Python 3.11+
- Node.js 18+
- Docker and Docker Compose
- Git

### Local Development Setup

1. Clone the repository
2. Follow setup instructions in `docs/architecture/development-environment-setup.md`
3. **Install CI development tools**: `make setup-ci-tools` (actionlint + act)
4. Run local environment: `docker-compose up -d`
5. Backend: `cd backend && uv run uvicorn app.main:app --reload`
6. Frontend: `cd frontend && npm run dev`

### CI Development Tools

**actionlint** and **act** are installed automatically with `make setup-ci-tools`:

- **actionlint**: Validates GitHub Actions workflow syntax (< 5 seconds)
- **act**: Runs GitHub Actions workflows locally in Docker

Quick commands:
```bash
make ci-lint      # Validate workflow syntax
make ci-dry-run   # Preview what would run
make ci-test      # Run workflows locally
```

See [LOCAL_CI_DEVELOPMENT.md](docs/devops/ci/LOCAL_CI_DEVELOPMENT.md) for full guide.

---

## Development Workflow

### 1. Story Assignment
- Stories are assigned from the sprint backlog in `docs/sprint-artifacts/sprint-status.yaml`
- Each story has a dedicated markdown file in `docs/sprint-artifacts/stories/`
- Read the story file completely before starting development

### 2. Development Process
- Create a feature branch: `git checkout -b story/X-Y-short-description`
- Implement the feature following the story's acceptance criteria
- Write tests alongside implementation (not after)
- Use cleanup scripts for test data management (see `scripts/`)
- Run full test suite frequently (not just individual tests)

### 3. Testing
- **Unit Tests**: Test individual functions and components
- **Integration Tests**: Test API endpoints and database interactions
- **E2E Tests**: Test critical user workflows (see [E2E Testing](#e2e-testing))
- **Local Testing**: Use cleanup scripts (`scripts/cleanup_*.py`) to manage test data
- **Coverage**: Maintain 70%+ coverage for both backend and frontend

### 4. Code Review
- Complete the [Pre-Review Checklist](#pre-review-checklist) before requesting review
- Request review only when CI is green
- Address reviewer feedback promptly
- Reviews must verify full test suite passes (not just individual tests)

---

## Definition of Done

A story is considered **DONE** when ALL of the following criteria are met:

### Code Implementation
- [ ] All acceptance criteria from the story file are met
- [ ] Code follows project conventions and style guidelines
- [ ] No hardcoded secrets or sensitive data
- [ ] Code is formatted (Black for Python, Prettier for TypeScript)
- [ ] No console errors or warnings in browser/terminal

### Testing Requirements
- [ ] Unit tests written for all new functions/components
- [ ] Integration tests written for all API endpoints
- [ ] **Smoke tests pass locally** (`./scripts/smoke-test.sh` - production-like config with `RATE_LIMIT_ENABLED=true`)
- [ ] **Integration tests with rate limiting enabled** (if auth-related - validates SlowAPI Response parameter requirement)
- [ ] **Framework requirements validated** (e.g., SlowAPI Response parameter present on `@conditional_limit` endpoints)
- [ ] **E2E test written for critical user workflow (if applicable)**
- [ ] **E2E test passes locally**
- [ ] **E2E test passes in CI**
- [ ] **Frontend ↔ backend integration validated**
- [ ] Full test suite passes locally (not just individual tests)
- [ ] Test coverage meets threshold (70%+ backend, 70%+ frontend)
- [ ] All tests are properly isolated (no database state pollution)

#### E2E Testing Clarification
**"If applicable"** means:
- ✅ **YES**: User-facing stories with frontend + backend interaction
  - Examples: User registration, company creation, location management
- ❌ **NO**: Infrastructure stories without user-facing workflows
  - Examples: Database migrations, test infrastructure setup, cleanup scripts

**E2E Test Requirements:**
- Must test complete user workflow (e.g., "Register → Verify Email → Login → Dashboard")
- Must validate frontend and backend integration
- Must use Playwright test framework
- Must include assertions for UI state AND API responses
- See `frontend/e2e/` for examples

#### Running Local Smoke Tests

Before marking a story "done", run smoke tests to catch production configuration issues early:

```bash
./scripts/smoke-test.sh
```

**When to run:**
- After completing implementation
- Before requesting code review
- After addressing code review feedback

**What it tests:**
- Critical authentication paths with production config (`RATE_LIMIT_ENABLED=true`)
- Health checks (database, Redis, API)
- RBAC permission enforcement
- Rate limiting with production-like configuration

**Why this matters:**
- Story 2-10 (rate limiting): SlowAPI Response parameter issue would have been caught
- Story 3-0-6 (OAuth callback): Response format mismatch would have been caught
- Story 3-0-7 investigation: Tests without production config missed integration issues

**If tests fail:** Fix issues before marking story done. Smoke test failures indicate production-breaking bugs.

#### Testing with Production-Like Configuration

If your story adds or modifies rate-limited endpoints, run integration tests with production configuration enabled:

```bash
# Run integration tests with rate limiting enabled
RATE_LIMIT_ENABLED=true \
pytest backend/tests/integration/test_your_feature.py -v
```

**Why this matters:**
- Tests that bypass production config can miss critical issues
- Story 2-10 (rate limiting): Tests without `RATE_LIMIT_ENABLED=true` missed SlowAPI Response parameter requirement
- Production config often exposes integration issues not caught in unit tests
- Prevents "works in dev, breaks in prod" scenarios

**Framework-specific requirements** (like SlowAPI Response parameter) are only enforced when production config is enabled. Testing without this config creates a false sense of security.

#### Framework-Specific Requirements

Some frameworks have non-obvious requirements not caught by type checking or linting. These must be validated through testing with production-like configuration:

**SlowAPI (Rate Limiting):**
- **Requirement**: All endpoints with `@conditional_limit` decorator MUST have `Response` parameter
- **Why**: SlowAPI injects rate limit headers into the Response object when `RATE_LIMIT_ENABLED=true`
- **How to validate**: Run integration tests with `RATE_LIMIT_ENABLED=true` environment variable
- **Example failure**: Story 2-10 missed this requirement, causing 11 endpoints to fail in production
- **Code pattern**:
  ```python
  from slowapi import Limiter
  from fastapi import Response

  @router.post("/auth/login")
  @conditional_limit("5/minute")  # ← Requires Response parameter below
  async def login(
      credentials: LoginRequest,
      response: Response,  # ← REQUIRED for SlowAPI
      db: AsyncSession = Depends(get_async_db)
  ):
      # Implementation
  ```

**FastAPI Dependencies:**
- Verify all `Depends()` functions return correct types
- Test authentication dependencies with real tokens
- Validate dependency injection works in production config

**SQLModel RLS (Row-Level Security):**
- Verify RLS policies applied correctly
- Test multi-tenant isolation
- Validate queries respect company_id filtering

**Lessons Learned:**
- Story 2-10: SlowAPI Response parameter requirement not documented, causing post-implementation fixes
- Story 3-0-6: OAuth response format mismatch not caught by type checking
- Story 3-0-7: Investigation revealed testing gaps that would have prevented these issues

### CI/CD Requirements
- [ ] CI pipeline passes (all checks green on GitHub Actions)
- [ ] No linting errors
- [ ] No TypeScript compilation errors
- [ ] All automated tests pass in CI environment

### Documentation
- [ ] Code is self-documenting with clear variable/function names
- [ ] Complex logic has explanatory comments
- [ ] API endpoint changes documented (if applicable)
- [ ] Story file updated with implementation notes
- [ ] Breaking changes documented

### Data Management (if applicable)
- [ ] Cleanup scripts created/updated for new data entities
- [ ] Cleanup scripts tested locally
- [ ] Test data patterns follow convention (test@, demo@, "Test Company", etc.)
- [ ] Database migrations created and tested (if schema changed)

### Code Review
- [ ] Code review requested from team member
- [ ] All reviewer comments addressed
- [ ] Code review approved
- [ ] No unresolved conversations

### Deployment Readiness
- [ ] Environment variables documented (if new vars added)
- [ ] Production deployment considerations reviewed
- [ ] Rollback procedure understood (if high-risk change)

---

## Pre-Review Checklist

**Complete this checklist BEFORE submitting a pull request for code review.**

Submitting code for review before completing this checklist wastes reviewer time and delays the development process. Ensure ALL items are checked before clicking "Request Review."

### Before Submitting for Code Review:
- [ ] **Full test suite passes locally** (not just individual tests)
  - Run: `pytest` (backend) and `npm test` (frontend)
  - Verify: NO failures, 70%+ coverage
- [ ] **CI pipeline passes** (all checks green on GitHub Actions)
  - Check: GitHub Actions tab shows green checkmarks
  - If red: Fix issues before requesting review
- [ ] **Test coverage meets threshold** (70%+ backend, 70%+ frontend)
  - Backend: `pytest --cov=app --cov-report=term-missing`
  - Frontend: `npm run test:coverage`
- [ ] **No console errors or warnings** in browser/terminal
  - Check browser DevTools console (no red errors)
  - Check terminal output (no warnings during build)
- [ ] **Cleanup scripts run successfully** (if test data created)
  - Run: `python scripts/cleanup_test_data.py --dry-run`
  - Verify: Script executes without errors
- [ ] **E2E tests pass** (if applicable to this story)
  - Run: `npm run test:e2e` (frontend)
  - Verify: All E2E tests green
- [ ] **Code is formatted**
  - Python: `black .` and `isort .`
  - TypeScript: `npm run format`
- [ ] **No hardcoded secrets or sensitive data**
  - Search codebase for: API keys, passwords, tokens
  - Use environment variables for all secrets
- [ ] **Component Integration Check** (if creating/modifying components)
  - Searched for existing similar components
  - Checked [Shared Components Inventory](docs/frontend/shared-components.md)
  - Updated existing consumers if creating a shared component
  - Added new shared components to inventory

### Reviewer Expectations:
- Reviewers can **reject** pull requests if:
  - CI is red
  - Tests are failing
  - Pre-review checklist incomplete
- Reviewers **must**:
  - Run full test suite locally (verify reported results)
  - Check test quality (not just code quality)
  - Verify E2E tests exist for applicable stories

---

## Testing Standards

### Testing Documentation

**IMPORTANT**: Read these documents before writing tests:

- **[Testing Strategy](docs/TESTING_STRATEGY.md)** - Comprehensive guide covering:
  - Production testing constraints (Railway limits, SendGrid quotas)
  - Async testing patterns with detailed examples
  - Common pitfalls and solutions
  - RBAC testing strategy
  - E2E testing guidelines

- **[Testing Quick Reference](docs/TESTING_QUICK_REFERENCE.md)** - One-page cheatsheet:
  - Async test template (copy-paste ready)
  - Quick fixes for common errors
  - Pre-review checklist
  - Essential commands

**Epic 2 Action Items #2 and #7**: These documents address lessons learned from Epic 2 retrospective.

### Test Coverage Requirements
- **Backend**: 70%+ coverage (measured by pytest-cov)
- **Frontend**: 70%+ coverage (measured by Vitest)
- Critical paths: 90%+ coverage (auth, RBAC, payment flows)

### Test Isolation
- Tests must be independent (no shared state between tests)
- Use fixtures for test data setup/teardown
- Database state must be clean between tests
- Async tests: Use `@pytest_asyncio.fixture` decorator (see [Async Testing Patterns](#async-testing-patterns))

### Async Testing Patterns

**Common Issue**: Tests written synchronously for asynchronous methods fail with event loop errors.

**Solution**: Use `@pytest_asyncio.fixture` decorator for async fixtures.

**Quick Example:**
```python
import pytest_asyncio
from app.tests.utils import create_test_user

@pytest_asyncio.fixture
async def test_user(db_session):
    """Create a test user and clean up after test."""
    user = await create_test_user(
        email="test@example.com",
        password="SecurePass123!",
        role="viewer"
    )
    yield user
    # Cleanup happens automatically via cascade or explicit deletion
    await db_session.delete(user)
    await db_session.commit()

async def test_login_flow(client, test_user):
    """Test user login returns JWT tokens."""
    response = await client.post("/auth/login", json={
        "email": test_user.email,
        "password": "SecurePass123!"
    })
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
```

**Common Pitfalls:**
- **Event loop issues**: `RuntimeError: Task got Future attached to a different loop`
  - Fix: Use `@pytest_asyncio.fixture` instead of `@pytest.fixture`
- **Database state pollution**: Full test suite fails, individual tests pass
  - Fix: Ensure fixtures properly clean up data (use `yield` + cleanup)
- **Async fixture scoping**: Tests hang or timeout
  - Fix: Use `scope="function"` for database fixtures (default)

**When to use async vs sync tests:**
- **Async**: Database operations, API calls, background tasks
- **Sync**: Pure functions, utility classes, mocked tests

**For detailed examples and solutions**, see [Testing Strategy - Async Testing Patterns](docs/TESTING_STRATEGY.md#async-testing-patterns).

### E2E Testing

End-to-end tests validate complete user workflows across frontend and backend.

**When to write E2E tests:**
- User registration and authentication flows
- Critical business workflows (company creation, location management)
- Multi-step user journeys (create → update → delete)
- Frontend ↔ backend integration points

**E2E Test Structure:**
```typescript
import { test, expect } from '@playwright/test';

test.describe('Company Management E2E', () => {
  test('should create company and add location', async ({ page }) => {
    // 1. Authenticate
    await page.goto('/login');
    await page.fill('[name="email"]', 'test@example.com');
    await page.fill('[name="password"]', 'SecurePass123!');
    await page.click('button[type="submit"]');

    // 2. Create Company
    await page.goto('/companies/new');
    await page.fill('[name="name"]', 'Test Company');
    await page.click('button:has-text("Create")');

    // 3. Verify Company Created (UI + API)
    await expect(page.locator('text=Test Company')).toBeVisible();
    const response = await page.request.get('/api/v1/companies');
    const companies = await response.json();
    expect(companies.some(c => c.name === 'Test Company')).toBe(true);

    // 4. Add Location
    await page.click('button:has-text("Add Location")');
    await page.fill('[name="location_name"]', 'Main Office');
    await page.click('button:has-text("Save")');

    // 5. Verify Location Created
    await expect(page.locator('text=Main Office')).toBeVisible();
  });
});
```

**E2E Test Best Practices:**
- Test complete workflows (not individual actions)
- Validate both UI state AND API responses
- Use realistic test data (no "asdf" or "test123")
- Clean up test data after each test
- Run E2E tests locally before pushing to CI

**E2E Test Location:**
- Frontend: `frontend/e2e/`
- Run locally: `npm run test:e2e`
- Production smoke tests: `frontend/e2e/production-smoke.spec.ts`

### Test Data Management

**Cleanup Scripts:**
- Use pattern-based deletion (not hardcoded IDs)
- Always include `--dry-run` mode for safety
- Test cleanup scripts before using in development

**Test Data Patterns:**
- Email: `test@example.com`, `demo@company.com`, `*@example.com`
- Names: "Test User", "Demo Company", "Example Location"
- Preserve production test user: `brownbullforest@gmail.com`

**Available Cleanup Scripts:**
- `scripts/cleanup_all_test_data.py` - Pattern-based deletion with dry-run (includes Epic 4 tables: transactions, uploads, mapping_templates, 6 aggregate tables)
- `scripts/cleanup_test_data.py` - Test suite cleanup
- `scripts/cleanup_keep_only_production.py` - Preserve production user only

**Usage:**
```bash
# Dry-run (preview what will be deleted)
python scripts/cleanup_all_test_data.py --dry-run

# Execute deletion
python scripts/cleanup_all_test_data.py

# Keep only production user
python scripts/cleanup_keep_only_production.py
```

### Production vs Local Testing

**Two-Environment Strategy** (see [Testing Strategy - Testing Environments](docs/TESTING_STRATEGY.md#testing-environments))

**Local Environment:**
- Comprehensive testing (unit, integration, E2E)
- Database cleanup scripts (safe to delete test data)
- Fast iteration with Docker Compose
- No API costs (console email provider)
- Unlimited operations (no quotas or limits)

**Production Environment:**
- Smoke tests ONLY (critical paths)
- NO cleanup scripts (production safety)
- Limited to single test user (`brownbullforest@gmail.com`)
- Constraints: Email quotas (SendGrid), database limits (Railway Pro)

**What CAN be tested in production:**
- ✅ Health endpoints (`/health`, `/api/v1/health`)
- ✅ Authentication (login with test user)
- ✅ Critical read operations (GET requests)
- ✅ Basic CRUD operations (limited)

**What CANNOT be tested in production:**
- ❌ Mass data creation (database limits)
- ❌ Email flows (SendGrid quotas)
- ❌ Load testing (cost constraints)
- ❌ Password reset flows (requires email sending)
- ❌ RBAC comprehensive tests (too many operations)

**Epic 2 Lesson**: Production ≠ local deployed. Constraints must be documented upfront, not discovered mid-execution.

**For complete production constraints documentation**, see [Testing Strategy - Production Testing Constraints](docs/TESTING_STRATEGY.md#production-testing-constraints).

---

## Code Review Process

### Roles

**Developer (Story Owner):**
- Complete pre-review checklist before requesting review
- Ensure CI is green before requesting review
- Respond to reviewer feedback within 24 hours
- Test reviewer suggestions before accepting

**Reviewer:**
- Run full test suite locally (do not trust reported results)
- Verify E2E tests exist for applicable stories
- Check test quality (not just code quality)
- Provide constructive feedback with examples
- Approve only when all DoD criteria met

### Review Criteria

**Code Quality:**
- Follows project conventions and style guidelines
- Clear, self-documenting code
- No code smells (long functions, deep nesting, duplication)
- Proper error handling

**Component Integration Check (Epic 5 Retrospective Action Item #3):**
- [ ] **No Duplication:** PR does not introduce components that duplicate existing functionality
  - Searched for similar components in `src/components/`
  - Checked [Shared Components Inventory](docs/frontend/shared-components.md)
- [ ] **Consumer Updates:** If a shared component was created, existing consumers were updated
  - Listed in PR description which files were updated
  - Or documented why existing consumers don't need updating
- [ ] **Inventory Updated:** New shared components are documented in inventory
  - Added to `docs/frontend/shared-components.md` with purpose, props, and consumers

**Test Quality:
- Tests actually test what they claim to test
- Test isolation verified (no database pollution)
- Edge cases covered
- Async tests use proper patterns
- **Author confirms smoke tests passed locally** (`./scripts/smoke-test.sh`)
- **Production config tested** (if rate-limited endpoints added - `RATE_LIMIT_ENABLED=true`)
- **Framework requirements validated** (e.g., SlowAPI Response parameter present on `@conditional_limit` endpoints)

**Security:**
- No hardcoded secrets or API keys
- RBAC enforced on all protected endpoints
- Input validation present
- SQL injection prevention (parameterized queries)

**Documentation:**
- Story file updated with implementation notes
- Complex logic explained
- Breaking changes documented

### Review Workflow

1. Developer completes pre-review checklist
2. Developer requests review (CI must be green)
3. Reviewer runs full test suite locally
4. Reviewer provides feedback
5. Developer addresses feedback
6. Reviewer approves (or requests changes)
7. Developer merges to main (or deploys)

---

## Commit Guidelines

### Commit Message Format

```
<type>(<scope>): <subject>

<body>

<footer>
```

**Types:**
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `test`: Adding or updating tests
- `refactor`: Code refactoring (no functional changes)
- `chore`: Maintenance tasks (dependencies, config)
- `ci`: CI/CD changes

**Examples:**
```
feat(auth): add Google OAuth 2.0 integration

- Implement OAuth flow with FastAPI-users
- First authenticated user becomes owner
- Add OAuth callback endpoint

Closes #42
```

```
fix(rbac): resolve test isolation issues in role tests

- Use @pytest_asyncio.fixture for async fixtures
- Fix database state pollution between tests
- Improve from 60% → 91% passing tests

Story: 2.6.4
```

---

## Pull Request Guidelines

### PR Title
- Use same format as commit messages: `<type>(<scope>): <subject>`
- Example: `feat(company): add multi-location management`

### PR Description Template

```markdown
## Story
Story X.Y: [Story Title]

## Summary
Brief description of changes (2-3 sentences).

## Changes
- List of changes made
- Organized by category (backend, frontend, tests, docs)

## Testing
- [ ] Unit tests pass
- [ ] Integration tests pass
- [ ] E2E tests pass (if applicable)
- [ ] Manual testing completed

## Acceptance Criteria Met
- [ ] AC1: Description
- [ ] AC2: Description
- [ ] AC3: Description

## Screenshots (if applicable)
[Add screenshots for UI changes]

## Deployment Notes
- Environment variables added: `NEW_VAR=value`
- Database migrations: `alembic upgrade head`
- Breaking changes: None

## Checklist
- [ ] Pre-review checklist completed
- [ ] CI is green
- [ ] DoD criteria met
```

### PR Size
- **Preferred**: Small, focused PRs (1 story = 1 PR)
- **Max**: 500 lines changed (excluding tests and generated code)
- **Large PRs**: Break into sub-stories if possible

### PR Merging
- Require 1 approval before merging
- Squash commits when merging (keep history clean)
- Delete branch after merge

---

## Additional Resources

### Testing Documentation
- **[Testing Strategy](docs/TESTING_STRATEGY.md)** - Comprehensive testing guide (Epic 2 Action Items #2 & #7)
  - Production testing constraints (Railway limits, SendGrid quotas)
  - Async testing patterns with examples
  - Common pitfalls and solutions
  - RBAC testing strategy
  - E2E testing guidelines
- **[Testing Quick Reference](docs/TESTING_QUICK_REFERENCE.md)** - One-page cheatsheet
  - Async test template (copy-paste ready)
  - Quick fixes for common errors
  - Pre-review checklist
  - Essential commands

### Development Documentation
- **Development Setup**: [docs/architecture/development-environment-setup.md](docs/architecture/development-environment-setup.md)
- **Architecture**: [docs/architecture.md](docs/architecture.md)
- **Deployment**: [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)
- **PRD**: [docs/PRD/index.md](docs/PRD/index.md)

---

## Questions?

If you have questions about the contribution process, reach out to:
- **Scrum Master (Bob)**: Sprint process, story clarification
- **Senior Dev (Charlie)**: Technical implementation, testing patterns
- **QA Engineer (Dana)**: Testing strategy, production constraints
- **Project Lead (Gabe)**: Vision, priorities, blockers

---

**Last Updated:** 2025-11-18
**Version:** 1.1.0
**Epic 2 Retrospective Action Items:**
- Action Item #2: Production testing constraints documented → [Testing Strategy](docs/TESTING_STRATEGY.md) ✅
- Action Item #4: E2E test requirements added to Definition of Done ✅
- Action Item #6: Pre-review checklist added before code review submission ✅
- Action Item #7: Async testing patterns documented → [Testing Strategy](docs/TESTING_STRATEGY.md) ✅
