# Epic Technical Specification: Multi-Tenant Company & Location Management

Date: 2025-11-18
Author: Gabe
Epic ID: 3
Status: Draft

---

## Overview

Epic 3 delivers the multi-tenant foundation that enables users to create and manage companies with Chilean RUT validation, support multiple locations per company, and experience the platform through a pre-populated playground demo. This epic implements the core organizational structure that all subsequent features (data uploads, dashboards, benchmarking) depend on.

The epic covers FR2.1-2.28 from the PRD, focusing on company lifecycle management (creation, settings, switching), multi-location support (add/edit/delete locations with primary designation), and an onboarding-ready playground demo with synthetic data. This establishes the tenant isolation architecture required for secure SaaS operations and sets up the scaffolding for multi-location analytics introduced in Epic 5.

## Objectives and Scope

**In Scope:**
- Company CRUD operations with Chilean RUT validation (XX.XXX.XXX-X format with check digit)
- Auto-creation of primary location ("Casa Matriz") on company creation
- Multi-company support per user account with company switcher UI
- Location management (add/edit/delete) with address OR website validation
- Company settings management (name, industry, country, timezone, currency, fiscal year)
- Playground demo company with 12 months synthetic data (10,000 transactions, 3 locations)
- Demo banner UI with dismissal per session
- RLS context switching when user changes companies
- Data retention policy display (CSV deletion after 15 days, anonymized data retention)
- Company data export (GDPR-like JSON export)
- Company deletion with cascade (soft delete)

**Out of Scope:**
- Franchise-specific features (different P&L ownership, royalty tracking) - deferred to post-MVP
- User invitation system (covered in Epic 2, Story 2.7)
- RBAC enforcement beyond company-level access (full RBAC in Epic 2)
- CSV upload functionality (Epic 4)
- Dashboard rendering (Epic 5)
- Benchmarking data (Epic 7)

## System Architecture Alignment

This epic implements the multi-tenant architecture decisions from ADR-002 (PostgreSQL RLS for Multi-Tenant Isolation). All company and location tables use Row-Level Security policies with `app.current_tenant` context variable set from JWT tokens.

**Architecture Components Referenced:**
- **Backend:** FastAPI endpoints under `/api/v1/companies` and `/api/v1/companies/{id}/locations`
- **Database:** PostgreSQL RLS policies on `companies`, `locations`, `transactions`, and all `aggregates_*` tables
- **Frontend:** React components (CompanyCreate, CompanySwitcher, LocationsList, DemoBanner) with Zustand state management
- **Authentication:** JWT tokens include `tenant_id` claim, refreshed on company switch
- **Data Seeding:** Uses existing `seed.py` infrastructure (Epic 1, Story 1.7) for playground demo data

**Constraints:**
- RLS context MUST be set before any query to tenant-scoped tables
- `tenant_id` NEVER accepted from client requests (only from authenticated JWT)
- Company switcher requires JWT refresh to update `tenant_id` claim
- Demo companies blocked from CSV uploads via `is_demo` flag check

## Detailed Design

### Services and Modules

| Service/Module | Responsibility | Inputs | Outputs | Owner |
|----------------|----------------|--------|---------|-------|
| **CompanyService** | Company CRUD, RUT validation, RLS context management | User ID, company data, RUT string | Company object, validation errors | Backend |
| **LocationService** | Location CRUD, primary location designation | Company ID, location data | Location object, validation errors | Backend |
| **DemoDataService** | Generate synthetic transactions for playground | Industry type, date range | Transactions (10k rows), locations (3), aggregates | Backend |
| **RUTValidator** | Chilean RUT format validation and check digit calculation | RUT string (XX.XXX.XXX-X) | Boolean valid, formatted RUT | Backend |
| **TenantContextMiddleware** | Extract tenant_id from JWT, set PostgreSQL RLS context | HTTP request with JWT | PostgreSQL session with RLS context | Backend |
| **CompanyStore** (Zustand) | Frontend state for selected company, company list | Company selection events | Current company ID, company list | Frontend |
| **CompanyCreate.tsx** | Company creation form with RUT input masking | User input | POST /api/v1/companies | Frontend |
| **CompanySwitcher.tsx** | Company switcher dropdown in navigation | Company list from API | Company switch event, JWT refresh | Frontend |
| **LocationsList.tsx** | Location management UI | GET /api/v1/companies/{id}/locations | Location CRUD operations | Frontend |
| **DemoBanner.tsx** | Persistent demo banner with dismissal | Demo company flag | Banner visibility state | Frontend |

### Data Models and Contracts

**Database Schema Extensions:**

```sql
-- Companies table (extends from Epic 1)
CREATE TABLE companies (
    id SERIAL PRIMARY KEY,
    owner_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    country VARCHAR(2) NOT NULL, -- ISO 3166-1 alpha-2 (CL, US, etc.)
    identifier VARCHAR(50) NOT NULL, -- RUT for Chile, other for non-Chile
    industry VARCHAR(100), -- Restaurant, Distributor, Clothing, Electronics, Medical
    timezone VARCHAR(50) DEFAULT 'America/Santiago',
    currency VARCHAR(3) DEFAULT 'CLP',
    fiscal_year_start INTEGER DEFAULT 1, -- Month (1-12)
    is_demo BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(identifier),
    CHECK (country IN ('CL', 'US', 'AR', 'PE', 'CO', 'MX', 'BR', 'OTHER')),
    CHECK (fiscal_year_start BETWEEN 1 AND 12)
);

-- Row-Level Security
ALTER TABLE companies ENABLE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation_policy ON companies
    USING (id = current_setting('app.current_tenant', TRUE)::INTEGER);

-- User-Company junction table (for multi-company support)
CREATE TABLE user_companies (
    id SERIAL PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    role VARCHAR(20) NOT NULL, -- Owner, Manager, Analyst, Viewer
    created_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(user_id, company_id)
);

-- Locations table
CREATE TABLE locations (
    id SERIAL PRIMARY KEY,
    company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    address TEXT, -- For physical stores
    website VARCHAR(500), -- For web-based businesses
    is_primary BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    CHECK (address IS NOT NULL OR website IS NOT NULL) -- At least one required
);

-- Ensure only one primary location per company
CREATE UNIQUE INDEX idx_one_primary_location_per_company
    ON locations(company_id)
    WHERE is_primary = TRUE;

-- RLS for locations
ALTER TABLE locations ENABLE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation_policy ON locations
    USING (company_id = current_setting('app.current_tenant', TRUE)::INTEGER);
```

**Pydantic Models (Backend):**

```python
from pydantic import BaseModel, Field, validator
from datetime import datetime
from typing import Optional

class CompanyCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    country: str = Field(..., regex="^[A-Z]{2}$")
    identifier: str = Field(..., min_length=1, max_length=50)
    industry: Optional[str] = None
    timezone: str = "America/Santiago"
    currency: str = "CLP"
    fiscal_year_start: int = Field(1, ge=1, le=12)

    @validator('identifier')
    def validate_rut_if_chile(cls, v, values):
        if values.get('country') == 'CL':
            return RUTValidator.validate_and_format(v)
        return v

class CompanyResponse(BaseModel):
    id: int
    name: str
    country: str
    identifier: str
    industry: Optional[str]
    timezone: str
    currency: str
    fiscal_year_start: int
    is_demo: bool
    created_at: datetime
    updated_at: datetime

class LocationCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    address: Optional[str] = None
    website: Optional[str] = None

    @validator('website')
    def validate_at_least_one(cls, v, values):
        if not v and not values.get('address'):
            raise ValueError('Either address or website must be provided')
        return v

class LocationResponse(BaseModel):
    id: int
    company_id: int
    name: str
    address: Optional[str]
    website: Optional[str]
    is_primary: bool
    created_at: datetime
    updated_at: datetime
```

**TypeScript Interfaces (Frontend):**

```typescript
interface Company {
  id: number;
  name: string;
  country: string;
  identifier: string;
  industry?: string;
  timezone: string;
  currency: string;
  fiscal_year_start: number;
  is_demo: boolean;
  created_at: string;
  updated_at: string;
}

interface Location {
  id: number;
  company_id: number;
  name: string;
  address?: string;
  website?: string;
  is_primary: boolean;
  created_at: string;
  updated_at: string;
}

interface CompanyCreateForm {
  name: string;
  country: string;
  identifier: string;
  industry?: string;
  timezone: string;
  currency: string;
  fiscal_year_start: number;
}
```

### APIs and Interfaces

**Company Endpoints:**

```python
# POST /api/v1/companies - Create company with auto-location
@router.post("/companies", response_model=CompanyResponse)
async def create_company(
    company_data: CompanyCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> CompanyResponse:
    """
    Create new company with automatic primary location creation.

    Flow:
    1. Validate RUT if country=CL
    2. Check identifier uniqueness
    3. Create company record
    4. Auto-create primary location "{company_name} - Casa Matriz"
    5. Add user as Owner in user_companies
    6. Return company with refreshed JWT (tenant_id)

    Errors:
    - 400: Invalid RUT format or duplicate identifier
    - 422: Validation error
    """

# GET /api/v1/users/me/companies - List all companies for current user
@router.get("/users/me/companies", response_model=List[CompanyResponse])
async def get_my_companies(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> List[CompanyResponse]:
    """
    Retrieve all companies where current user has any role.
    Used by company switcher dropdown.
    """

# PUT /api/v1/companies/{company_id} - Update company settings (Owner only)
@router.put("/companies/{company_id}", response_model=CompanyResponse)
async def update_company(
    company_id: int,
    company_data: CompanyUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> CompanyResponse:
    """
    Update company settings (name, industry, timezone, currency, fiscal_year_start).

    Authorization: Owner role only (403 for non-owners)
    Immutable: identifier (RUT) cannot be changed after creation
    """

# DELETE /api/v1/companies/{company_id} - Soft delete company (Owner only)
@router.delete("/companies/{company_id}", status_code=204)
async def delete_company(
    company_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Soft delete company with cascade:
    - Mark company.deleted_at = NOW()
    - Cascade to locations, transactions, aggregates (RLS handles isolation)

    Authorization: Owner role only
    """

# GET /api/v1/companies/{company_id}/export - Export company data (Owner only)
@router.get("/companies/{company_id}/export")
async def export_company_data(
    company_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> FileResponse:
    """
    Generate ZIP with JSON exports:
    - company.json
    - locations.json
    - transactions.json (anonymized)
    - aggregates.json

    GDPR-like data export for Chilean Data Protection Law compliance.
    """

# POST /api/v1/companies/switch - Switch active company (updates JWT)
@router.post("/companies/switch")
async def switch_company(
    company_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> dict:
    """
    Switch active company context.

    Flow:
    1. Verify user has access to company_id
    2. Generate new JWT with updated tenant_id
    3. Set PostgreSQL RLS context: SET app.current_tenant = company_id
    4. Return new access_token

    Frontend must replace token and refresh all data.
    """
```

**Location Endpoints:**

```python
# GET /api/v1/companies/{company_id}/locations - List all locations
@router.get("/companies/{company_id}/locations", response_model=List[LocationResponse])
async def get_locations(
    company_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> List[LocationResponse]:
    """
    Retrieve all locations for company (RLS enforced).
    Used by location management UI and dashboard filters.
    """

# POST /api/v1/companies/{company_id}/locations - Create location
@router.post("/companies/{company_id}/locations", response_model=LocationResponse)
async def create_location(
    company_id: int,
    location_data: LocationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> LocationResponse:
    """
    Create new location for company.

    Validation:
    - Either address OR website required
    - If first location, auto-set is_primary=True
    """

# PUT /api/v1/locations/{location_id} - Update location
@router.put("/locations/{location_id}", response_model=LocationResponse)
async def update_location(
    location_id: int,
    location_data: LocationUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> LocationResponse:
    """
    Update location name, address, or website.
    is_primary cannot be changed here (use set_primary endpoint).
    """

# DELETE /api/v1/locations/{location_id} - Delete location
@router.delete("/locations/{location_id}", status_code=204)
async def delete_location(
    location_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Delete location if company has 2+ locations.

    Errors:
    - 400: "No puedes eliminar la última ubicación" (if last location)
    """

# POST /api/v1/locations/{location_id}/set-primary - Set as primary location
@router.post("/locations/{location_id}/set-primary", response_model=LocationResponse)
async def set_primary_location(
    location_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> LocationResponse:
    """
    Set location as primary (unsets previous primary).
    Atomic operation with transaction.
    """
```

**Demo Company Endpoint:**

```python
# POST /api/v1/demo/create - Create playground demo company
@router.post("/demo/create", response_model=CompanyResponse)
async def create_demo_company(
    industry: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> CompanyResponse:
    """
    Create demo company with synthetic data.

    Flow:
    1. Create company with is_demo=True, name="Demo - {industry}"
    2. Create 3 locations (Casa Matriz, Sucursal 1, Sucursal 2)
    3. Generate 10,000 synthetic transactions (12 months)
    4. Run aggregation pipeline
    5. Return company

    Called automatically on first user login if user.demo_created=False.
    Industry options: Restaurant, Distributor, Clothing, Electronics, Medical
    """
```

### Workflows and Sequencing

**Workflow 1: Company Creation with Auto-Location**

```
User → Frontend → Backend → Database

1. User fills CompanyCreate form (name, country, identifier, industry, timezone, currency)
2. Frontend validates inputs (RUT format if Chile)
3. POST /api/v1/companies
4. Backend:
   a. Validate RUT check digit if country=CL
   b. Check identifier uniqueness
   c. BEGIN TRANSACTION
   d. INSERT INTO companies (...)
   e. INSERT INTO locations (name="{company.name} - Casa Matriz", is_primary=TRUE)
   f. INSERT INTO user_companies (user_id, company_id, role='Owner')
   g. Generate new JWT with tenant_id=company.id
   h. COMMIT TRANSACTION
5. Return CompanyResponse + new access_token
6. Frontend:
   a. Store new token
   b. Update Zustand selectedCompanyId
   c. Redirect to /dashboard or /onboarding
```

**Workflow 2: Company Switcher**

```
User → Frontend → Backend → Database

1. User clicks company switcher dropdown
2. GET /api/v1/users/me/companies
3. Backend:
   a. Query user_companies JOIN companies WHERE user_id={current_user.id}
   b. Return list of companies with role badges
4. Frontend displays dropdown with:
   - Company name
   - Role badge (Owner/Manager/Analyst/Viewer)
   - Location count (optional)
5. User selects different company
6. POST /api/v1/companies/switch {company_id}
7. Backend:
   a. Verify user has access to company_id
   b. Generate new JWT with tenant_id=company_id
   c. SET app.current_tenant = company_id
   d. Return new access_token
8. Frontend:
   a. Replace token in memory
   b. Update Zustand selectedCompanyId
   c. Invalidate all React Query caches
   d. Refetch dashboard data
   e. Update URL: /dashboard?company_id={company_id}
```

**Workflow 3: Location Management**

```
User → Frontend → Backend → Database

Add Location:
1. User navigates to Settings → Locations
2. GET /api/v1/companies/{company_id}/locations
3. User clicks "+ Add Location"
4. User fills form (name, address OR website)
5. POST /api/v1/companies/{company_id}/locations
6. Backend:
   a. Validate: address OR website provided
   b. Check if first location → set is_primary=TRUE
   c. INSERT INTO locations (RLS ensures company_id matches tenant)
7. Return LocationResponse
8. Frontend refreshes location list

Delete Location:
1. User clicks delete icon on location
2. Frontend checks location count
3. If count=1, show error: "No puedes eliminar la última ubicación"
4. If count>1, show confirmation modal
5. DELETE /api/v1/locations/{location_id}
6. Backend:
   a. Verify company has 2+ locations
   b. DELETE FROM locations WHERE id={location_id}
7. Frontend refreshes location list
```

**Workflow 4: Playground Demo Creation (First Login)**

```
User → Backend → Database

1. User completes registration (Epic 2)
2. User logs in for first time
3. Backend checks user.demo_created flag
4. If FALSE:
   a. Show industry selection modal (Restaurant/Distributor/Clothing/Electronics/Medical)
   b. User selects industry
   c. POST /api/v1/demo/create {industry}
   d. Backend:
      i. Create company (is_demo=TRUE, name="Demo - {industry}")
      ii. Create 3 locations
      iii. Generate 10,000 synthetic transactions (12 months)
          - Use realistic patterns (restaurant: lunch/dinner peaks, Chilean holidays)
          - Random product IDs, quantities, prices
      iv. Run aggregation pipeline (hourly → daily → monthly → yearly)
      v. Update user.demo_created=TRUE
   e. Return company
5. Frontend:
   a. Store company in Zustand
   b. Show DemoBanner component
   c. Redirect to /dashboard
```

**Workflow 5: RUT Validation Algorithm**

```python
def validate_rut(rut: str) -> bool:
    """
    Validate Chilean RUT format and check digit.

    Format: XX.XXX.XXX-X (e.g., 12.345.678-5)
    """
    # Remove formatting
    clean_rut = rut.replace(".", "").replace("-", "")

    # Extract number and check digit
    number = clean_rut[:-1]
    check_digit = clean_rut[-1].upper()

    # Calculate expected check digit
    reversed_digits = [int(d) for d in reversed(number)]
    multipliers = [2, 3, 4, 5, 6, 7] * 3  # Cycle 2-7
    total = sum(d * m for d, m in zip(reversed_digits, multipliers))
    remainder = total % 11
    expected = 11 - remainder

    # Map to check digit
    if expected == 11:
        expected_digit = "0"
    elif expected == 10:
        expected_digit = "K"
    else:
        expected_digit = str(expected)

    return check_digit == expected_digit
```

## Non-Functional Requirements

### Performance

- **Company Creation:** <3 seconds for complete flow (company + location + user_companies + JWT generation)
- **Company Switcher Load:** <500ms to fetch user's company list
- **Company Switch:** <1 second for JWT refresh + RLS context switch + frontend cache invalidation
- **Location List:** <300ms to fetch all locations for company
- **Demo Data Generation:** <10 seconds for 10,000 synthetic transactions + aggregation pipeline
- **RUT Validation:** <50ms for check digit calculation (client-side and server-side)

Performance targets align with NFR1.8 (API response time <500ms p95) from PRD.

### Security

- **Multi-Tenant Isolation (CRITICAL):**
  - PostgreSQL RLS policies enforced on ALL tenant-scoped tables (companies, locations, transactions, aggregates)
  - `app.current_tenant` context variable set from JWT `tenant_id` claim ONLY
  - NEVER accept `tenant_id` from client requests (query params, request body, headers)
  - Middleware MUST set RLS context before any database query
  - Log all cross-tenant access attempts as security incidents

- **RUT Validation:**
  - Server-side validation REQUIRED (do not trust client-side only)
  - Prevent duplicate identifiers across platform
  - Sanitize RUT input to prevent SQL injection

- **Authorization:**
  - Company settings (update/delete/export) restricted to Owner role
  - Location management available to Owner and Manager roles
  - RBAC checks enforced at API endpoint level (Epic 2 RBAC system)

- **JWT Security:**
  - Access token: 24-hour expiration
  - Refresh token: 30-day expiration, rotated on company switch
  - Token includes `tenant_id` claim for RLS context
  - Secure httpOnly cookies for refresh tokens

- **Demo Company Isolation:**
  - Demo companies flagged with `is_demo=TRUE`
  - CSV upload endpoint blocks demo companies: 400 "This is a demo account"
  - Demo data isolated from production benchmarking aggregates

### Reliability/Availability

- **Database Transactions:**
  - Company creation uses ACID transaction (company + location + user_companies)
  - Rollback on failure (partial creation not allowed)
  - Primary location designation uses atomic UPDATE with WHERE clause

- **Cascade Deletion:**
  - Soft delete on companies (mark `deleted_at`, retain for audit)
  - Hard cascade on user deletion (if user deleted, companies owned solo also deleted)
  - Location deletion prevented if last location (validation check)

- **Demo Data Generation:**
  - Background Celery task for synthetic data generation (non-blocking)
  - Fallback: if demo creation fails, user can retry or skip to real company creation
  - No impact on other users if demo generation fails

- **Company Switcher:**
  - Frontend handles JWT refresh failures gracefully (retry once, then force re-login)
  - Cache invalidation must complete before showing new company data (prevent stale data)

### Observability

- **Logging:**
  - Log all company creations: user_id, company_id, country, industry, is_demo
  - Log company switches: user_id, from_company_id, to_company_id, timestamp
  - Log RUT validation failures: rut_attempted, validation_error
  - Log location deletions: company_id, location_id, user_id
  - Log demo company creations: user_id, industry, transaction_count, generation_time

- **Metrics:**
  - Counter: `companies_created_total` (labels: country, industry, is_demo)
  - Counter: `company_switches_total` (labels: user_id)
  - Histogram: `demo_generation_duration_seconds`
  - Gauge: `active_companies_per_user` (track multi-company adoption)

- **Tracing:**
  - Distributed tracing for company creation flow (span: validate_rut → create_company → create_location → generate_jwt)
  - Trace company switch flow (span: validate_access → switch_tenant → refresh_jwt → invalidate_cache)

- **Alerts:**
  - Alert if RUT validation failure rate >20% (potential UX issue or attack)
  - Alert if company creation latency >5 seconds p95
  - Alert if demo generation fails >10% of attempts

## Dependencies and Integrations

**Backend Dependencies:**
- **FastAPI** (>=0.114.2): REST API framework for company/location endpoints
- **SQLModel** (>=0.0.21): ORM for companies, locations, user_companies tables
- **Alembic** (>=1.12.1): Database migrations for new tables and RLS policies
- **asyncpg** (>=0.29.0): PostgreSQL async driver for RLS context setting
- **PyJWT** (>=2.8.0): JWT token generation with `tenant_id` claim
- **Pydantic** (>2.0): Data validation for CompanyCreate, LocationCreate schemas
- **Celery[redis]** (5.5.3): Background task processing for demo data generation
- **fastapi-users[sqlalchemy]** (15.0.1): User authentication integration (Epic 2)
- **slowapi** (>=0.1.9): Rate limiting for company creation endpoints

**Frontend Dependencies:**
- **React** (19.2.0): UI components (CompanyCreate, CompanySwitcher, LocationsList)
- **React Router DOM** (7.9.5): Navigation and URL state management (/dashboard?company_id=X)
- **Zustand** (5.0.8): State management for selectedCompanyId
- **React Query** (@tanstack/react-query 5.90.7): Server state management, cache invalidation on company switch
- **React Hook Form** (7.66.1): Form validation for company/location forms
- **Zod** (4.1.12): Schema validation for form inputs
- **Axios** (1.13.2): HTTP client for API calls with JWT interceptor
- **i18next** (25.6.2) + **react-i18next** (16.3.1): Localization for Spanish error messages
- **Tailwind CSS** (via autoprefixer 10.4.22): Styling for company switcher dropdown

**External Integrations:**
- **PostgreSQL 15+**: Database with Row-Level Security support
- **Redis**: Celery task queue for demo data generation
- **SendGrid** (6.12.5): Email verification (Epic 2 integration, used for user invitations)

**Internal Service Dependencies:**
- **Authentication Service** (Epic 2): JWT generation, user verification
- **RBAC Service** (Epic 2): Role-based authorization checks (Owner/Manager/Analyst/Viewer)
- **Database Seeding** (Epic 1, Story 1.7): `seed.py` infrastructure for demo data generation
- **Aggregation Pipeline** (Epic 1 or 4): Multi-temporal aggregation for demo transactions

**No External API Dependencies:**
- RUT validation implemented in-house (no external Chilean government API)

## Acceptance Criteria (Authoritative)

Derived from Epic 3 stories in epics.md:

### AC1: Company Creation with RUT Validation (Story 3.1)
1. User can create company with form fields: name, country dropdown (Chile/Other), identifier field, industry dropdown, timezone
2. When country=Chile, identifier field validates RUT format (XX.XXX.XXX-X) and check digit calculation
3. System prevents duplicate company identifiers across platform (UNIQUE constraint)
4. On successful submission, backend creates company record + auto-generates primary location "{company_name} - Casa Matriz"
5. User is set as Owner role in user_companies junction table
6. JWT token refreshed with tenant_id claim
7. RLS context set immediately (user can query company data)
8. User redirected to onboarding or dashboard

### AC2: Multi-Company Support (Story 3.2)
9. User can create unlimited companies per account
10. Company switcher dropdown visible in main navigation showing current company name with chevron icon
11. Dropdown lists all companies where user has any role (Owner/Manager/Analyst/Viewer)
12. Each company entry shows: company name, role badge, location count
13. On company selection, backend updates RLS context (SET app.current_tenant), refreshes JWT with new tenant_id
14. Frontend invalidates React Query caches and refetches dashboard data
15. URL updates to /dashboard?company_id={id}
16. Selected company persists across page refreshes (Zustand + localStorage)

### AC3: Location Management (Story 3.3)
17. User can view list of all locations for current company in Settings → Locations tab
18. Location list shows: name, address/website, is_primary badge, edit/delete actions
19. User can add location with form: name (required), address (for physical stores), website (for web businesses)
20. Validation: Either address OR website required (at least one)
21. New location linked to current company, available in dashboard filters
22. User can edit location (name, address, website) but cannot change is_primary via edit
23. User can delete location only if company has 2+ locations
24. If user attempts to delete last location, show error: "No puedes eliminar la última ubicación"
25. First location auto-marked as is_primary during company creation

### AC4: Playground Demo Company (Story 3.4)
26. On first user login, backend auto-creates demo company with name="Demo - {industry}"
27. User selects industry from 5 options: Restaurant, Distributor, Clothing, Electronics, Medical
28. Demo company includes: 12 months synthetic transactions (10,000 rows), 3 demo locations, pre-calculated aggregates
29. Demo banner persists on all pages: "Estás usando datos de demostración. [Crea tu empresa real →]"
30. Demo banner dismissible per session (localStorage flag)
31. User can explore full platform: dashboards, performance index, benchmarking with simulated sector data
32. User can create real company anytime (demo remains accessible via company switcher)
33. Demo company blocks CSV uploads with error: "This is a demo account"

### AC5: Company Settings (Story 3.5)
34. Owner can navigate to Settings → Company and see editable fields: name, industry, country, timezone, currency, fiscal_year_start
35. On update, backend validates changes, updates company record, dashboard reflects new timezone/currency
36. Settings include data retention policy info: "Archivos CSV se eliminan a los 15 días. Datos procesados se conservan indefinidamente."
37. Company identifier (RUT) visible but immutable after creation
38. Only Owner role can access company settings (403 for non-owners)

### AC6: Data Retention & Privacy Compliance (Story 3.7)
39. User can view Data & Privacy section in settings with explanation: CSV files deleted after 15 days, processed data retained indefinitely (anonymized), PII removed during processing
40. Data processing timeline visualization shows: Upload → Process (15 days) → Delete CSV → Retain aggregated data
41. User can download company data export (JSON ZIP with all transactions, aggregates, user data)
42. User can request full company deletion with confirmation: "This cannot be undone"
43. Deletion removes all company data including users, transactions, aggregates (soft delete with cascade)

## Traceability Mapping

| AC# | Spec Section(s) | Component(s)/API(s) | Test Idea |
|-----|-----------------|---------------------|-----------|
| AC1-8 | Data Models (Companies table), APIs (POST /companies), Workflows (Company Creation) | CompanyService, RUTValidator, CompanyCreate.tsx | Unit: RUT validation algorithm; Integration: Company creation with auto-location; E2E: Complete registration → company creation flow |
| AC9-16 | APIs (GET /users/me/companies, POST /companies/switch), Workflows (Company Switcher) | CompanyService, TenantContextMiddleware, CompanySwitcher.tsx, Zustand store | Unit: JWT tenant_id claim generation; Integration: RLS context switch; E2E: Create 2 companies, switch between them, verify data isolation |
| AC17-25 | Data Models (Locations table), APIs (Location CRUD), Workflows (Location Management) | LocationService, LocationsList.tsx | Unit: Address OR website validation; Integration: Location CRUD with RLS; E2E: Add 2 locations, delete 1, attempt to delete last (should fail) |
| AC26-33 | APIs (POST /demo/create), Workflows (Playground Demo Creation) | DemoDataService, DemoBanner.tsx | Unit: Synthetic data generation patterns; Integration: Demo company creation with 10k transactions; E2E: First login → industry selection → demo dashboard exploration |
| AC34-38 | APIs (PUT /companies/{id}), Data Models (Company settings) | CompanyService, CompanySettings.tsx | Unit: RBAC check (Owner only); Integration: Update timezone/currency reflects in dashboard; E2E: Owner updates settings, non-owner sees 403 |
| AC39-43 | APIs (GET /export, DELETE /companies/{id}) | CompanyService, DataPrivacy.tsx | Unit: JSON export generation; Integration: Soft delete cascade; E2E: Export company data ZIP, verify contents, delete company |
| NFR: Multi-Tenant Isolation | Security (Multi-Tenant Isolation), Data Models (RLS policies) | TenantContextMiddleware, PostgreSQL RLS | Security: Attempt cross-tenant access (should fail with 403 or empty result); Load test: 100 concurrent users switching companies |
| NFR: Performance | Performance section, APIs (all endpoints) | All backend services | Load test: Company creation <3s p95; Company switcher <500ms; Location list <300ms |
| NFR: RUT Validation Security | Security (RUT Validation), Workflows (RUT Validation Algorithm) | RUTValidator | Fuzz test: Invalid RUT formats; SQL injection attempts in identifier field |

## Risks, Assumptions, Open Questions

### Risks

**RISK-1: Multi-Tenant Data Leakage (CRITICAL)**
- **Description:** Improper RLS context setting could expose data across tenants
- **Mitigation:**
  - Comprehensive security tests for cross-tenant access attempts
  - Middleware ensures RLS context set before ANY database query
  - Code review checklist item: "Is tenant_id derived from JWT only?"
  - Automated security scanning in CI/CD pipeline
- **Owner:** Backend team + Security audit (Story 1.8 multi-tenant security audit)

**RISK-2: RUT Validation Bypass**
- **Description:** Invalid RUTs could be accepted if client-side validation bypassed or server-side has bugs
- **Mitigation:**
  - Server-side validation is mandatory (never trust client)
  - Fuzz testing with 1000+ invalid RUT formats
  - Monitor RUT validation failure rate (alert if >20%)
- **Owner:** Backend team

**RISK-3: Company Switcher Performance Degradation**
- **Description:** Users with 100+ companies (unlikely but possible) could experience slow switcher
- **Mitigation:**
  - Pagination on GET /users/me/companies if >50 companies
  - Search/filter in company switcher dropdown
  - Cache company list in React Query (24h TTL)
- **Owner:** Frontend team

**RISK-4: Demo Data Generation Failure**
- **Description:** Demo creation could fail, blocking new user onboarding
- **Mitigation:**
  - Allow users to skip demo and create real company immediately
  - Background Celery task with retry logic (3 attempts)
  - Fallback to minimal demo (1,000 transactions instead of 10,000)
- **Owner:** Backend team

**RISK-5: JWT Refresh on Company Switch**
- **Description:** JWT refresh failure could leave user in broken state (no active company)
- **Mitigation:**
  - Frontend retries once on 401/403
  - If refresh fails twice, force logout and show clear error
  - Zustand state persists previous company_id for rollback
- **Owner:** Frontend team

### Assumptions

**ASSUMPTION-1:** Users will typically manage 1-3 companies
- Validation: Track `active_companies_per_user` metric, alert if >10 common
- Revisit pagination/search if assumption violated

**ASSUMPTION-2:** RUT validation algorithm is accurate for all Chilean RUTs
- Validation: Test with real RUT dataset (if available) or Chilean tax authority docs
- No external API dependency (implement in-house)

**ASSUMPTION-3:** Demo data patterns (restaurant peaks, Chilean holidays) are realistic enough
- Validation: User feedback surveys after 30 days
- Iterate on synthetic data patterns based on feedback

**ASSUMPTION-4:** Soft delete is sufficient for company deletion (no hard delete needed)
- Validation: Confirm with Chilean Data Protection Law 19.628 requirements
- Hard delete can be implemented later if legally required

**ASSUMPTION-5:** First location always named "{company_name} - Casa Matriz" acceptable for non-Chilean users
- Validation: i18n consideration - translate "Casa Matriz" to "Headquarters" for English users
- User can rename immediately after creation

### Open Questions

**QUESTION-1:** Should we support company transfer of ownership?
- Current spec: Owner is immutable (set on company creation)
- Potential need: Owner wants to transfer company to another user
- Decision needed: Add "Transfer Ownership" feature in this epic or defer to future story?

**QUESTION-2:** What happens when user deletes their account but owns companies with other users?
- Current spec: Cascade delete on user deletion
- Edge case: Company has Owner (deleted) + 2 Managers (active)
- Options: (a) Prevent user deletion if owner of multi-user company, (b) Auto-promote Manager to Owner, (c) Mark company as "orphaned"

**QUESTION-3:** Should demo companies count towards benchmarking data?
- Current spec: Demo data isolated from production benchmarks (is_demo flag)
- Rationale: Synthetic data would skew real sector averages
- Confirmation needed: This is correct approach per Epic 7 benchmarking requirements

**QUESTION-4:** RUT validation for non-Chilean LATAM countries?
- Current spec: Only Chilean RUT validated, others accept any string
- Future consideration: Add validation for Argentina CUIT, Peru RUC, etc.
- Decision: Defer to post-MVP unless significant LATAM expansion planned

**QUESTION-5:** Company switcher UI placement?
- Current spec: "Main navigation" (unspecified exact location)
- Options: (a) Top-left next to logo, (b) Top-right next to user menu, (c) Sidebar
- UX decision needed: Review with UX design (Epic 2, Story 2.8 frontend components)

## Test Strategy Summary

### Unit Tests (Backend)

**RUT Validation:**
- Test valid RUT formats: 12.345.678-5, 76.543.210-K, 9.876.543-0
- Test invalid check digits: 12.345.678-9 (should fail)
- Test invalid formats: 12345678-5 (missing dots), 12.345.678 (missing check digit)
- Test edge cases: 1.111.111-K, 99.999.999-9
- Coverage: 100% of `RUTValidator.validate_rut()` function

**Company Service:**
- `create_company()`: Success, duplicate identifier, missing required fields, transaction rollback on location creation failure
- `update_company()`: Success (Owner), 403 (non-Owner), immutable identifier validation
- `delete_company()`: Soft delete success, cascade to locations/transactions

**Location Service:**
- `create_location()`: Address-only, website-only, both provided, neither provided (should fail)
- `delete_location()`: Success (2+ locations), failure (last location), verify error message
- `set_primary_location()`: Atomic primary designation switch

### Integration Tests (Backend)

**Multi-Tenant Isolation:**
- Create 2 companies with different users
- Attempt to access Company A data while RLS context set to Company B (should return empty or 403)
- Verify RLS context switch on POST /companies/switch updates tenant_id
- Verify middleware sets RLS context from JWT before all queries

**Company Creation Flow:**
- POST /companies → verify company created, primary location auto-created, user_companies entry, JWT refreshed
- Verify RLS context works immediately after creation (query locations table)

**Demo Company Generation:**
- POST /demo/create with industry="Restaurant"
- Verify 3 locations created, 10,000 transactions, aggregates calculated
- Verify is_demo=TRUE flag set
- Verify demo company blocked from CSV upload

### Frontend Tests (Vitest + React Testing Library)

**CompanyCreate Component:**
- Render form with all fields (name, country, identifier, industry, timezone, currency)
- RUT input masking (XX.XXX.XXX-X format)
- Country dropdown changes identifier field label (RUT vs Tax ID)
- Form validation errors display
- Successful submission updates Zustand store and redirects

**CompanySwitcher Component:**
- Render dropdown with multiple companies
- Display role badges (Owner/Manager/Analyst)
- Click company triggers API call, JWT refresh, cache invalidation
- Selected company persists to localStorage

**LocationsList Component:**
- Render location list with edit/delete buttons
- Add location modal with address/website validation
- Delete last location shows error, delete other locations succeeds
- Primary badge displayed correctly

### E2E Tests (Playwright)

**Critical Path 1: New User Onboarding with Demo**
1. Register new user (Epic 2 flow)
2. First login → industry selection modal appears
3. Select "Restaurant" → demo company created
4. Demo banner visible with "Estás usando datos de demostración"
5. Dashboard shows 12 months of synthetic data
6. Click "Crea tu empresa real" → CompanyCreate form
7. Fill RUT (valid Chilean), create company
8. Verify switch to real company (demo still in switcher)

**Critical Path 2: Multi-Company Workflow**
1. Login as existing user
2. Create Company A with RUT validation
3. Verify primary location "Casa Matriz" created
4. Add 2 additional locations to Company A
5. Create Company B with US identifier
6. Switch to Company B via dropdown
7. Verify Company B locations displayed (not Company A)
8. Upload CSV to Company B (Epic 4 prerequisite, skip if not ready)
9. Switch back to Company A, verify data isolation

**Security Test: Cross-Tenant Access Attempt**
1. Login as User A, create Company A
2. Note Company A ID from URL (/dashboard?company_id=123)
3. Login as User B (different account), create Company B
4. Manually change URL to /dashboard?company_id=123 (Company A)
5. Verify 403 or redirect to User B's company
6. Attempt API call: GET /api/v1/companies/123/locations with User B's JWT
7. Verify 403 or empty result (RLS policy blocks access)

### Performance Tests

**Load Test: Company Creation**
- 100 concurrent users creating companies
- Target: <3 seconds p95 latency
- Verify database transactions don't deadlock

**Load Test: Company Switcher**
- User with 20 companies switches rapidly between them
- Target: <1 second per switch (including JWT refresh + cache invalidation)
- Verify no memory leaks in frontend Zustand store

**Load Test: Demo Data Generation**
- 50 concurrent new users triggering demo creation
- Target: <10 seconds per demo, all succeed or fallback gracefully
- Verify Celery queue doesn't backlog

### Accessibility Tests

- CompanyCreate form keyboard navigable (Tab order correct)
- CompanySwitcher dropdown ARIA labels for screen readers
- Location management actions accessible via keyboard (Enter/Space to delete)
- Error messages announced to screen readers

### Localization Tests

- All Spanish error messages display correctly: "No puedes eliminar la última ubicación"
- Demo banner Spanish text: "Estás usando datos de demostración"
- RUT field label changes based on language (English: "Tax ID (RUT)", Spanish: "RUT")

---

**Test Coverage Goals:**
- Backend: 80% code coverage (pytest-cov)
- Frontend: 70% code coverage (vitest coverage)
- E2E: All critical paths (3 scenarios minimum)
- Security: Cross-tenant access blocked (100% pass rate)
- Performance: <3s company creation, <1s company switch
