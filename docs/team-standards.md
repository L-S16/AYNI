# MasMeCrece Team Standards

**Purpose:** This document captures all team agreements, standards, and conventions established through retrospectives and development sessions. It serves as the authoritative reference for how we work together.

**Last Updated:** 2025-12-03
**Maintained By:** Team (updated after each retrospective)

---

## Table of Contents

1. [Git & Version Control](#git--version-control)
2. [Testing Standards](#testing-standards)
3. [Code Quality](#code-quality)
4. [API Design](#api-design)
5. [Frontend Standards](#frontend-standards)
6. [Database & Data](#database--data)
7. [Infrastructure & DevOps](#infrastructure--devops)
8. [Process & Workflow](#process--workflow)
9. [Chilean Localization](#chilean-localization)
10. [Retrospective Action Items](#retrospective-action-items)

---

## Git & Version Control

### Branch Naming

```
feature/{epic}-{story}-{short-description}
fix/{epic}-{story}-{short-description}
hotfix/{description}
```

**Examples:**
- `feature/4-5-transactions-import`
- `fix/4-3-format-detection-bug`
- `hotfix/rls-context-missing`

### Commit Messages

Follow conventional commits format:

```
type(scope): short description

[optional body]

🤖 Generated with [Claude Code](https://claude.com/claude-code)

Co-Authored-By: Claude <noreply@anthropic.com>
```

**Types:** `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`

### Deployment Branches

| Branch | Environment | Auto-Deploy |
|--------|-------------|-------------|
| `main` | Production | Yes |
| `staging` | Staging | Yes |
| `develop` | Development | Yes |

### Pull Request Process

1. Create PR against target branch
2. Ensure all CI checks pass
3. Request code review
4. Address feedback
5. Squash merge when approved

---

## Testing Standards

### Testing Priority Matrix

**Source:** Epic 3 Retrospective Action Item #1

| Priority | Definition | Coverage Target | Example |
|----------|------------|-----------------|---------|
| **CRITICAL** | Security, data integrity, financial accuracy | 100% | RLS isolation, aggregation math, payment processing |
| **HIGH** | Core user workflows | 80% | CSV upload → parse → save flow, authentication |
| **MEDIUM** | Edge cases, error handling | 60% | Invalid file formats, network errors |
| **LOW** | Polish, UI details | Manual or skip | Loading spinners, button states |

**Reference:** [docs/devops/testing/TESTING_PRIORITY_MATRIX.md](devops/testing/TESTING_PRIORITY_MATRIX.md)

### Test Organization

```
backend/tests/
├── api/           # API endpoint tests
├── services/      # Service layer tests
├── workers/       # Celery task tests
├── security/      # RLS, RBAC tests (CRITICAL)
└── integration/   # Cross-component tests

frontend/
├── src/**/__tests__/  # Component tests
└── e2e/               # Playwright E2E tests
```

### Test Commands

```bash
# Backend tests
cd backend
uv run pytest tests/ -v

# Specific test file
uv run pytest tests/api/test_data_upload.py -v

# Frontend tests
cd frontend
npm test

# E2E tests
npx playwright test
```

### Key Testing Agreements

1. **Don't let coverage targets block feature delivery** - A 65% coverage story can merge if core functionality works
2. **RLS tests are CRITICAL** - Never skip tenant isolation tests
3. **Async test patterns documented** - Reference [docs/devops/testing/async-test-patterns.md](devops/testing/async-test-patterns.md)

---

## Code Quality

### Python (Backend)

**Linting:** Ruff with these rules:
```toml
[tool.ruff.lint]
select = ["E", "W", "F", "I", "B", "C4", "UP", "ARG001", "T201"]
```

**Type Checking:** Mypy with `--ignore-missing-imports`

**Standards:**
- Use `from __future__ import annotations` for modern type syntax
- Prefer `X | None` over `Optional[X]`
- Use `list[]`, `dict[]` not `List[]`, `Dict[]`
- No `datetime.utcnow()` - use `datetime.now(timezone.utc)`

### TypeScript (Frontend)

- Strict mode enabled
- No `any` types without justification
- Use React functional components with hooks
- Tailwind CSS for styling

### Running Quality Checks

```bash
# Backend
cd backend
ruff check .
mypy app/ --ignore-missing-imports

# Frontend
cd frontend
npx tsc --noEmit
npm run lint
```

---

## API Design

### Endpoint Patterns

```
GET    /api/v1/{resource}           # List
GET    /api/v1/{resource}/{id}      # Get one
POST   /api/v1/{resource}           # Create
PUT    /api/v1/{resource}/{id}      # Update
DELETE /api/v1/{resource}/{id}      # Delete
```

### DELETE Requests with Confirmation

**Source:** Epic 4 Learnings

**Problem:** DELETE requests with body data don't work reliably across HTTP clients.

**Solution:** Use query parameters for confirmation:

```python
# Backend
@router.delete("/{upload_id}")
async def delete_upload(
    upload_id: int,
    confirmation_text: str = Query(...),  # NOT in body
):
    if confirmation_text.upper() != "ELIMINAR":
        raise HTTPException(400, "Confirmation required")
```

```typescript
// Frontend
await apiClient.delete(`/data/uploads/${uploadId}`, {
  params: { confirmation_text: confirmationText }  // NOT data
})
```

### Rate Limiting

- Per-company rate limiting using `CompanyRateLimit` model
- Tier-based limits: free/basic/pro/enterprise
- Redis backend for distributed rate limiting

### RLS Context

**CRITICAL:** Always set RLS context before database operations in Celery tasks:

```python
db.execute(
    text("SELECT set_config('app.current_tenant', :id, false)"),
    {"id": str(company_id)}
)
```

---

## Frontend Standards

### Component Organization

```
src/components/
├── {feature}/
│   ├── ComponentName.tsx
│   ├── __tests__/
│   │   └── ComponentName.test.tsx
│   └── index.ts
```

### State Management

- **Zustand** for global state (auth, company selection)
- **React Query** for server state (API data)
- **Local state** for component-specific UI state

### UI/UX Standards

- **48px minimum touch targets** (Chilean mobile accessibility)
- **Spanish-first labels and error messages**
- **America/Santiago default timezone**

### Form State Priority

**Source:** Epic 4 Learnings

When components have both "detected" (auto) and "configured" (user) state:
- Always prioritize user-configured state in UI display
- Use detected values only as fallback defaults

```tsx
// Correct priority order
detectedNumberFormat={
  formatConfigs[columnName]?.numberFormat ||      // User override first
  formatDetection?.detected_number_format ||       // Then auto-detected
  'chilean'                                        // Then default
}
```

---

## Database & Data

### Multi-Tenant Isolation (RLS)

- All tenant tables have `company_id` column
- RLS policies enforce tenant isolation
- Test users have BYPASSRLS privilege (expected)
- API-layer tests validate tenant isolation

### Migrations

```bash
cd backend
uv run alembic revision --autogenerate -m "description"
uv run alembic upgrade head
```

### Enum Migrations (CRITICAL)

**Source:** Story 4.5-8 - Production Incident 2025-12-05

**THE PROBLEM:** When you add new values to a Python `Enum` class, the PostgreSQL enum type is NOT automatically updated. This causes **silent failures** in production (works locally, fails in production).

**ALWAYS create a migration when adding enum values:**

```bash
uv run alembic revision -m "add_NEW_VALUE_to_enum_name"
```

**Migration Pattern:**
```python
def upgrade():
    conn = op.get_bind()
    result = conn.execute(sa.text("""
        SELECT enumlabel FROM pg_enum
        WHERE enumtypid = (SELECT oid FROM pg_type WHERE typname = 'your_enum_name')
    """))
    existing_values = {row[0] for row in result}

    if 'NEW_VALUE' not in existing_values:
        op.execute(sa.text("ALTER TYPE your_enum_name ADD VALUE 'NEW_VALUE' AFTER 'PREVIOUS_VALUE'"))
```

**Reference:** [docs/troubleshooting/enum-migration-pitfall.md](troubleshooting/enum-migration-pitfall.md)

### Cleanup Script

**Source:** Epic 3 Retrospective

**CRITICAL:** Keep cleanup script updated with every new feature/model.

```bash
# Run cleanup
python scripts/cleanup_all_test_data.py

# Or via backend
cd backend
uv run python ../scripts/cleanup_all_test_data.py
```

**Test Users (Sacred - Always Resettable):**
- `brownbullforest@gmail.com`
- `khujta@gmail.com`

**Reference:** [scripts/cleanup_all_test_data.py](../scripts/cleanup_all_test_data.py)

---

## Infrastructure & DevOps

### Local Development Setup

```bash
# Backend
cd backend
uv sync
source .venv/bin/activate
uv run uvicorn app.main:app --reload

# Frontend
cd frontend
npm install
npm run dev

# Services
docker compose up -d  # PostgreSQL, Redis
```

### Environment Variables

- **Never commit secrets** - Use `.env` files
- Copy from `.env.example` when setting up
- Railway manages production secrets

### CI/CD Performance

- **Target:** CI < 2 minutes
- **Achieved:** 90% improvement from Epic 3

---

## Process & Workflow

### Story Lifecycle

```
backlog → drafted → ready-for-dev → in-progress → review → done
```

### Code Review Checklist

Before requesting review:
1. All tests passing locally
2. Ruff/mypy clean
3. TypeScript compilation passes
4. Task checkboxes updated in story file
5. Acceptance criteria verified
6. **If enum values added:** Migration created for PostgreSQL enum type (see [Enum Migrations](#enum-migrations-critical))

### Definition of Done

- [ ] All acceptance criteria met
- [ ] Tests written (per Testing Priority Matrix)
- [ ] Code reviewed and approved
- [ ] Documentation updated if needed
- [ ] No regressions in existing functionality

### Epic Planning

**Source:** Epic 4.5 Retrospective

Before starting epic:
1. **Asset Audit** - "What existing code/engines can we reuse?"
2. Review PRD for mentioned libraries/engines
3. First story for reusable assets = Integration, not reimplementation

---

## Chilean Localization

### Language

- **Primary:** Spanish (Chile)
- **Error messages:** Always in Spanish
- **Confirmation keywords:** "ELIMINAR", "CONFIRMAR"

### Formatting

| Type | Chilean Format | US Format |
|------|----------------|-----------|
| **Numbers** | 1.234.567,89 | 1,234,567.89 |
| **Dates** | DD/MM/YYYY | MM/DD/YYYY |
| **Currency** | $1.234.567 CLP | $1,234,567.00 USD |
| **RUT** | 12.345.678-9 | N/A |

### Timezone

- **Default:** America/Santiago
- **Store in DB:** UTC
- **Display to user:** America/Santiago

---

## Retrospective Action Items

### Epic 3 Action Items (Status)

| # | Item | Status | Reference |
|---|------|--------|-----------|
| 1 | Create Testing Priority Matrix | ✅ Done | [TESTING_PRIORITY_MATRIX.md](devops/testing/TESTING_PRIORITY_MATRIX.md) |
| 2 | Keep Cleanup Script Updated | 🔄 Ongoing | [cleanup_all_test_data.py](../scripts/cleanup_all_test_data.py) |
| 3 | Apply Testing Priorities to Epic 4 | ✅ Done | Story files include priority |
| 4 | Fix Remaining Business Logic Tests | ⏸️ Deferred | LOW priority |
| 5 | Address datetime.utcnow Deprecation | ⏸️ Deferred | LOW priority |

### Epic 4.5 Action Items (New)

| # | Item | Status | Reference |
|---|------|--------|-----------|
| 1 | Asset Audit in Epic Planning | 📋 New | Check existing engines before writing stories |
| 2 | Update Story 4.5-7 to done | 📋 Pending | sprint-status.yaml |
| 3 | Implement enrichment trigger | 📋 Pending | Auto-trigger or manual endpoint |
| 4 | gabeda_core ADR | 📋 Pending | Document integration decision |
| 5 | Cleanup script for enrichment | 📋 Pending | Add enrichment test data cleanup |

---

## Changelog

| Date | Source | Changes |
|------|--------|---------|
| 2025-12-05 | Story 4.5-8 Production Incident | Added Enum Migrations (CRITICAL) section, updated Code Review Checklist |
| 2025-12-03 | Epic 4.5 Retrospective | Initial document created |
| 2025-12-03 | Epic 4 Learnings | DELETE body → query params, FormatOverride state priority |
| 2025-11-25 | Epic 3 Retrospective | Testing Priority Matrix, cleanup script standards |

---

*This document is a living standard. Update it after each retrospective or when team agreements change.*
