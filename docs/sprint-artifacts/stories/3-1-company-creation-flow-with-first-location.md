# Story 3.1: Company Creation Flow with First Location

Status: ready-for-dev

## Story

As a **verified user**,
I want to create a company with Chilean RUT or other identifier,
so that I can start managing my business data.

## Acceptance Criteria

### AC#1: Company Creation Form Display

**Given** I am a verified user
**When** I click "Create Company" button
**Then** I see a form with the following fields:
- Company name (text, required)
- Country dropdown (Chile/Other, required)
- Identifier field (changes based on country selection)
  - If Chile: RUT with format XX.XXX.XXX-X
  - If Other: Free text field
- Industry dropdown (Restaurant/Distributor/Clothing/Electronics/Medical/Other)
- Timezone selector (default: America/Santiago for Chile)

**And** the form has clear labels in Spanish
**And** all fields show inline validation

### AC#2: Chilean RUT Validation

**Given** I select "Chile" as country
**When** I enter an identifier in the RUT field
**Then** the system validates:
- Format matches XX.XXX.XXX-X pattern (auto-formatting as I type)
- Check digit (DV) is calculated correctly using Chilean algorithm
- RUT doesn't already exist in the database (duplicate prevention)

**And** if validation fails, I see specific error message:
- "Formato de RUT inválido" (invalid format)
- "Dígito verificador incorrecto" (wrong check digit)
- "RUT ya registrado" (duplicate RUT)

### AC#3: Company Creation with First Location

**Given** I have filled out valid company data
**When** I submit the form
**Then** the backend creates:
- Company record with provided data
- Auto-generated primary location with name: "{Company Name} - Casa Matriz"
- user_companies junction record setting me as Owner
- Initial RLS context for my tenant_id

**And** my JWT token is refreshed with tenant_id claim
**And** I am redirected to onboarding or dashboard
**And** I see success message: "Empresa creada exitosamente"

### AC#4: RLS Context Setup

**Given** company creation succeeded
**When** I make subsequent API requests
**Then** RLS context is automatically set to my company's tenant_id
**And** I can immediately query my company data
**And** I cannot see other companies' data

### AC#5: Non-Chilean Company Creation

**Given** I select a country other than "Chile"
**When** I fill the identifier field with free text
**Then** validation only checks:
- Field is not empty
- Identifier is unique in the database

**And** no RUT format or check digit validation occurs
**And** company is created successfully with non-Chilean identifier

## Tasks / Subtasks

### Task 1: Backend - Company Model & Schema (AC: #1, #2, #3, #4)
- [ ] Create/update `backend/app/models/company.py`
  - [ ] Add fields: name, country, identifier, industry, timezone, owner_id
  - [ ] Add UNIQUE constraint on identifier
  - [ ] Add created_at, updated_at timestamps
- [ ] Create/update `backend/app/schemas/company.py`
  - [ ] CompanyCreate schema with validation
  - [ ] CompanyResponse schema
  - [ ] RUT validation method with Chilean DV algorithm
- [ ] Create Alembic migration for companies table
  - [ ] Include RLS policy creation
  - [ ] Add indexes on owner_id, identifier

### Task 2: Backend - Location Model & Auto-Creation (AC: #3)
- [ ] Create/update `backend/app/models/location.py`
  - [ ] Add fields: company_id, name, address, website, is_primary
  - [ ] Add foreign key to companies with CASCADE delete
- [ ] Create service method `auto_create_primary_location`
  - [ ] Generate name: "{company.name} - Casa Matriz"
  - [ ] Set is_primary=True
  - [ ] Link to newly created company
- [ ] Create Alembic migration for locations table
  - [ ] Include RLS policy creation
  - [ ] Add index on company_id

### Task 3: Backend - User-Company Junction (AC: #3)
- [ ] Create/update `backend/app/models/user_company.py`
  - [ ] Fields: user_id, company_id, role (enum: owner, manager, analyst, viewer)
  - [ ] Composite primary key (user_id, company_id)
  - [ ] created_at timestamp
- [ ] Create Alembic migration for user_companies table
  - [ ] Add foreign keys with CASCADE delete

### Task 4: Backend - Company Creation Endpoint (AC: #1, #2, #3, #4, #5)
- [ ] Create `backend/app/api/v1/endpoints/companies.py`
  - [ ] POST /api/v1/companies endpoint
  - [ ] Extract current_user from JWT (dependency injection)
  - [ ] Validate company data (RUT if Chile, free text otherwise)
  - [ ] Check for duplicate identifier
  - [ ] Create company in transaction:
    - [ ] Insert company record
    - [ ] Create primary location ("Casa Matriz")
    - [ ] Create user_company record (role=owner)
  - [ ] Set RLS context with new company's tenant_id
  - [ ] Refresh JWT with tenant_id claim
  - [ ] Return CompanyResponse with wrapped format
- [ ] Add comprehensive error handling:
  - [ ] Duplicate identifier → 409 Conflict
  - [ ] Invalid RUT → 400 Bad Request
  - [ ] Database errors → 500 Internal Server Error

### Task 5: Backend - RUT Validation Utility (AC: #2)
- [ ] Create `backend/app/utils/rut_validator.py`
  - [ ] `validate_rut(rut: str) -> bool` function
  - [ ] Implement Chilean DV calculation algorithm
  - [ ] `format_rut(rut: str) -> str` for XX.XXX.XXX-X formatting
  - [ ] `clean_rut(rut: str) -> str` to remove dots/dashes
- [ ] Add unit tests for RUT validation
  - [ ] Test valid RUTs
  - [ ] Test invalid RUTs
  - [ ] Test edge cases (short, long, special chars)

### Task 6: Backend - RLS Policy Setup (AC: #4)
- [ ] Create `backend/app/services/rls.py`
  - [ ] `set_rls_context(session, tenant_id)` function
  - [ ] Middleware to set RLS on every request
  - [ ] Extract tenant_id from JWT token
- [ ] Update SQL migrations with RLS policies:
  - [ ] ALTER TABLE companies ENABLE ROW LEVEL SECURITY
  - [ ] CREATE POLICY tenant_isolation_policy ON companies
  - [ ] Similar for locations and user_companies tables

### Task 7: Frontend - Company Creation Form Component (AC: #1, #2, #5)
- [ ] Create `frontend/src/pages/CompanyCreate.tsx`
  - [ ] Form with react-hook-form + zod validation
  - [ ] Country selector dropdown
  - [ ] Conditional identifier field (RUT vs text)
  - [ ] Industry dropdown
  - [ ] Timezone selector
  - [ ] Submit button with loading state
- [ ] Create `frontend/src/components/companies/RUTInput.tsx`
  - [ ] Auto-formatting as user types (XX.XXX.XXX-X)
  - [ ] Real-time validation
  - [ ] Error message display in Spanish
  - [ ] Visual feedback (check mark for valid, X for invalid)

### Task 8: Frontend - API Integration (AC: #3)
- [ ] Create `frontend/src/api/companies.ts`
  - [ ] `createCompany(data: CompanyCreateData)` function
  - [ ] POST to /api/v1/companies
  - [ ] Handle success response (navigate to dashboard)
  - [ ] Handle error responses (show toast messages)
- [ ] Update auth store to handle JWT refresh with tenant_id
- [ ] Implement React Query mutation for company creation
  - [ ] Loading states
  - [ ] Error handling
  - [ ] Success callback (navigate + invalidate queries)

### Task 9: Frontend - Form Validation & UX (AC: #1, #2)
- [ ] Implement zod schema for form validation
  - [ ] Required fields validation
  - [ ] RUT format validation (regex)
  - [ ] RUT check digit client-side validation
  - [ ] Country-specific validation rules
- [ ] Add inline validation feedback
  - [ ] Show errors only after field blur or submit
  - [ ] Green checkmarks for valid fields
  - [ ] Clear, Spanish error messages
- [ ] Add form submission flow
  - [ ] Disable button during submission
  - [ ] Show loading spinner
  - [ ] Handle network errors gracefully

### Task 10: Testing - Backend API Tests (AC: #2, #3, #4, #5)
- [ ] Create `backend/tests/api/test_companies.py`
  - [ ] Test successful company creation (Chile)
  - [ ] Test successful company creation (non-Chile)
  - [ ] Test RUT validation (valid/invalid)
  - [ ] Test duplicate identifier prevention
  - [ ] Test auto-creation of primary location
  - [ ] Test user_company record creation (owner role)
  - [ ] Test RLS context setup
  - [ ] Test tenant isolation (can't see other companies)
- [ ] Use fixtures from Story 3.0 (test_user, db_session)

### Task 11: Testing - Frontend Component Tests (AC: #1, #2)
- [ ] Create `frontend/src/pages/CompanyCreate.test.tsx`
  - [ ] Test form renders all fields
  - [ ] Test country selection changes identifier field
  - [ ] Test RUT auto-formatting
  - [ ] Test form validation (required fields)
  - [ ] Test form submission with valid data
  - [ ] Test error handling (duplicate RUT, network error)
- [ ] Create `frontend/src/components/companies/RUTInput.test.tsx`
  - [ ] Test auto-formatting on input
  - [ ] Test validation (valid/invalid RUTs)
  - [ ] Test error message display

### Task 12: E2E Testing with Playwright (AC: #1, #2, #3)
- [ ] Create `frontend/tests/e2e/company-creation.spec.ts`
  - [ ] Test complete flow: Login → Create Company → Success
  - [ ] Test Chilean company creation with RUT
  - [ ] Test non-Chilean company creation
  - [ ] Test validation errors display correctly
  - [ ] Test duplicate RUT error handling
  - [ ] Verify navigation to dashboard after creation
  - [ ] Verify success toast appears

## Dev Notes

### RUT Validation Algorithm (Chilean)

The Chilean RUT (Rol Único Tributario) uses module 11 algorithm for check digit calculation:

```python
def validate_rut(rut: str) -> bool:
    """
    Validate Chilean RUT with check digit (DV)
    Format: XX.XXX.XXX-X where X is the check digit
    """
    # Remove formatting
    clean_rut = rut.replace(".", "").replace("-", "")
    if len(clean_rut) < 2:
        return False

    # Split body and check digit
    body = clean_rut[:-1]
    dv = clean_rut[-1].upper()

    # Calculate expected check digit
    suma = 0
    multiplo = 2

    for digit in reversed(body):
        suma += int(digit) * multiplo
        multiplo += 1
        if multiplo > 7:
            multiplo = 2

    expected_dv = 11 - (suma % 11)

    if expected_dv == 11:
        expected_dv = "0"
    elif expected_dv == 10:
        expected_dv = "K"
    else:
        expected_dv = str(expected_dv)

    return dv == expected_dv
```

**Test RUTs** (from Story 3.0):
- `11.111.111-1` - Valid test RUT
- `99.999.999-9` - Valid test RUT
- `12.345.678-5` - Valid test RUT

### Architecture Notes

**Database Tables:**

```sql
-- Companies table
CREATE TABLE companies (
    id SERIAL PRIMARY KEY,
    owner_id UUID NOT NULL REFERENCES users(id),
    name VARCHAR(255) NOT NULL,
    country VARCHAR(2) NOT NULL, -- ISO 3166-1 alpha-2
    identifier VARCHAR(50) NOT NULL UNIQUE, -- RUT for Chile
    industry VARCHAR(100),
    timezone VARCHAR(50) DEFAULT 'America/Santiago',
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- RLS Policy
ALTER TABLE companies ENABLE ROW LEVEL SECURITY;
CREATE POLICY tenant_isolation_policy ON companies
    USING (id = current_setting('app.current_tenant', TRUE)::INTEGER);

-- Locations table
CREATE TABLE locations (
    id SERIAL PRIMARY KEY,
    company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    address TEXT, -- For physical stores
    website VARCHAR(500), -- For web businesses
    is_primary BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- RLS Policy for locations
ALTER TABLE locations ENABLE ROW LEVEL SECURITY;
CREATE POLICY tenant_isolation_policy ON locations
    USING (company_id = current_setting('app.current_tenant', TRUE)::INTEGER);

-- User-Company junction
CREATE TABLE user_companies (
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    role VARCHAR(20) NOT NULL CHECK (role IN ('owner', 'manager', 'analyst', 'viewer')),
    created_at TIMESTAMP DEFAULT NOW(),
    PRIMARY KEY (user_id, company_id)
);
```

**API Contract:**

```json
// Request
POST /api/v1/companies
Authorization: Bearer {jwt_token}
Content-Type: application/json

{
  "name": "Mi Restaurante",
  "country": "CL",
  "identifier": "12.345.678-5",
  "industry": "Restaurant",
  "timezone": "America/Santiago"
}

// Response (Success)
{
  "status": "success",
  "data": {
    "id": 1,
    "name": "Mi Restaurante",
    "country": "CL",
    "identifier": "12.345.678-5",
    "industry": "Restaurant",
    "timezone": "America/Santiago",
    "locations": [
      {
        "id": 1,
        "name": "Mi Restaurante - Casa Matriz",
        "is_primary": true
      }
    ],
    "role": "owner",
    "created_at": "2025-11-18T10:30:00-03:00"
  },
  "message": "Empresa creada exitosamente"
}

// Response (Error - Duplicate RUT)
{
  "status": "error",
  "message": "RUT ya registrado",
  "errors": [
    {
      "field": "identifier",
      "message": "Este RUT ya está asociado a otra empresa"
    }
  ]
}
```

### Frontend Component Structure

```
frontend/src/
├── pages/
│   └── CompanyCreate.tsx          # Main company creation page
├── components/
│   └── companies/
│       ├── RUTInput.tsx            # RUT input with formatting & validation
│       ├── CompanyForm.tsx         # Reusable company form
│       └── IndustrySelector.tsx    # Industry dropdown
├── api/
│   └── companies.ts                # API client functions
├── utils/
│   ├── rutValidator.ts             # Client-side RUT validation
│   └── formatRut.ts                # RUT formatting utility
└── schemas/
    └── company.ts                  # Zod schemas for validation
```

### Learnings from Previous Story (3-0)

**From Story 3-0 (Test Infrastructure Setup)**:
- RUT validation algorithm is documented and ready to use
- Test RUTs are defined for testing: `11.111.111-1`, `99.999.999-9`, `12.345.678-5`
- RLS helper functions will be available in `backend/tests/utils/rls_helpers.py`
- Company test fixtures will be in `backend/tests/fixtures/companies.py`
- Pattern-based cleanup scripts exist to remove test data

**Key Patterns to Follow**:
- Use async/await consistently (codebase standard from architecture)
- Transaction wrapping for all database operations
- Set RLS context on every database interaction
- Follow wrapped API response format: `{status, data, message}`
- Spanish error messages for user-facing errors
- Comprehensive logging with tenant_id context

[Source: stories/3-0-test-infrastructure-setup.md#Dev-Notes]

### Project Structure Notes

**New Files to Create:**
- Backend:
  - `backend/app/models/company.py`
  - `backend/app/models/location.py`
  - `backend/app/models/user_company.py`
  - `backend/app/schemas/company.py`
  - `backend/app/api/v1/endpoints/companies.py`
  - `backend/app/utils/rut_validator.py`
  - `backend/app/services/rls.py`
  - `backend/alembic/versions/xxx_add_companies_locations.py`
  - `backend/tests/api/test_companies.py`

- Frontend:
  - `frontend/src/pages/CompanyCreate.tsx`
  - `frontend/src/components/companies/RUTInput.tsx`
  - `frontend/src/components/companies/CompanyForm.tsx`
  - `frontend/src/components/companies/IndustrySelector.tsx`
  - `frontend/src/api/companies.ts`
  - `frontend/src/utils/rutValidator.ts`
  - `frontend/src/utils/formatRut.ts`
  - `frontend/src/schemas/company.ts`
  - `frontend/src/pages/CompanyCreate.test.tsx`
  - `frontend/tests/e2e/company-creation.spec.ts`

**Pattern Alignment:**
- Follow fastapi-users pattern for JWT token handling
- Use SQLAlchemy async patterns from existing codebase
- Follow React Query patterns for API calls
- Use react-hook-form + zod for form validation (established in Epic 2)

### Testing Strategy

**Backend Tests:**
- Unit tests for RUT validation (`test_rut_validator.py`)
- Integration tests for company creation API (`test_companies.py`)
- RLS tests for tenant isolation
- Test fixtures from Story 3.0 for database setup

**Frontend Tests:**
- Component tests with Vitest (form rendering, validation)
- E2E tests with Playwright (complete creation flow)
- Test actual page renders (not blank screens - per Gabe's testing philosophy)
- Chrome DevTools verification for console errors

**Coverage Target:**
- 90% for critical paths (company creation, RUT validation, RLS setup)
- E2E test must verify complete flow from login to company creation success

### Security Considerations

**Critical Security Patterns:**
- ❌ NEVER accept tenant_id from client requests
- ✅ ALWAYS derive tenant_id from authenticated JWT token
- ✅ ALWAYS set RLS context before any database query
- ✅ Validate RUT uniqueness to prevent duplicates
- ✅ Use parameterized queries (SQLAlchemy prevents SQL injection)
- ✅ Log all company creation events with user_id for audit trail

**RLS Context Flow:**
```python
# On every request (middleware)
await session.execute(
    text("SELECT set_config('app.current_tenant', :tenant_id, false)"),
    {"tenant_id": current_user.tenant_id}
)

# All subsequent queries automatically filtered by tenant
```

### References

- Epic 3 Requirements: [Source: docs/epics.md#Epic-3-Story-3.1]
- Architecture - Multi-Tenant Security: [Source: docs/architecture.md#Security-Architecture]
- Architecture - RLS Policies: [Source: docs/architecture.md#Database-Schema]
- Architecture - API Contracts: [Source: docs/architecture.md#API-Contracts]
- Story 3.0 - Test Infrastructure: [Source: stories/3-0-test-infrastructure-setup.md]
- RLS ADR: [Source: docs/architecture/architecture-decision-records-adrs.md#ADR-002]

## Definition of Done

- [ ] All 3 acceptance criteria met and verified
- [ ] Feature implementation complete (backend + frontend)
- [ ] Feature tests written and passing (**≥90% pass rate for this feature**)
- [ ] **Epic 3 Testing Gates maintained** (see [epic-3-testing-gates.md](../epic-3-testing-gates.md))
  - [ ] Gate 1 verified: Security audit tests at 100% (7/7 tests)
  - [ ] No regressions in existing tests (continuous gate maintained)
  - [ ] Update Gate Status Tracker after completion
- [ ] Code review approved
- [ ] Story marked as "done" in sprint-status.yaml
- [ ] Dev Agent Record completed (file list, completion notes, debug log)

**Testing Gate Verification Commands:**
```bash
# Verify Gate 1 (Security - must remain at 100%)
pytest tests/security/test_tenant_isolation.py -v

# Verify no regressions (Continuous Gate)
pytest tests/crud/test_user.py -v  # Should maintain 90.9% (10/11)
pytest tests/api/test_rate_limiting.py -v  # Should maintain 27.0% (10/37)

# Verify new feature tests (Gate 2 target: 90%)
pytest tests/crud/test_company.py -v
pytest tests/api/test_companies.py -v
```

---

## Dev Agent Record

### Context Reference

- [Story Context File](./3-1-company-creation-flow-with-first-location.context.xml) - Generated 2025-11-18

### Agent Model Used

<!-- Will be filled by dev agent -->

### Debug Log References

<!-- Will be filled during implementation -->

### Completion Notes List

<!-- Will be filled during implementation -->

### File List

<!-- Will be filled during implementation -->

## Senior Developer Review (AI)

<!-- Review section will be added by code-review workflow -->

## Change Log

- **2025-11-18**: Story created from Epic 3.1 requirements
- **Status**: drafted → ready for story-context workflow
- **Note**: Story 3.0 (Test Infrastructure Setup) should be completed first as it's a BLOCKER for Epic 3
