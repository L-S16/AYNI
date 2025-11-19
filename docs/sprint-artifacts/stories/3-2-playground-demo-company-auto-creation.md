# Story 3.2: Playground Demo Company Auto-Creation

Status: ready-for-dev

## Story

As a **new user**,
I want an auto-created demo company with realistic data,
so that I can explore platform features before uploading my own data.

## Acceptance Criteria

### AC#1: First Login Demo Creation Trigger

**Given** I have completed registration and email verification
**When** I log in for the first time
**Then** the backend checks `user.demo_created` flag
**And** if FALSE, I see industry selection modal with 5 options:
- Restaurant
- Distributor
- Clothing
- Electronics
- Medical

**And** I must select an industry before proceeding to dashboard

### AC#2: Demo Company Auto-Creation

**Given** I selected an industry from the modal
**When** I click "Create Demo" button
**Then** the backend creates a demo company with:
- Name: "Demo - {Selected Industry}" (e.g., "Demo - Restaurant")
- `is_demo` flag set to TRUE
- Owner: Current user
- Country: Chile (CL)
- Identifier: Auto-generated demo RUT (format: DEMO-{uuid})
- Industry: Selected industry
- Timezone: America/Santiago
- Currency: CLP

**And** the `user.demo_created` flag is set to TRUE
**And** my JWT token is refreshed with the demo company's tenant_id

### AC#3: Demo Locations Auto-Creation

**Given** the demo company was created
**When** the creation process continues
**Then** the system creates 3 demo locations:
1. "{Company Name} - Casa Matriz" (is_primary=TRUE, address: "Av. Providencia 123, Santiago")
2. "{Company Name} - Sucursal 1" (is_primary=FALSE, address: "Av. Las Condes 456, Las Condes")
3. "{Company Name} - Sucursal 2" (is_primary=FALSE, address: "Av. Apoquindo 789, Las Condes")

**And** all locations are linked to the demo company via company_id

### AC#4: Synthetic Transaction Generation

**Given** the demo locations exist
**When** the synthetic data generation runs
**Then** the system generates 10,000 synthetic transactions with:
- Date range: Last 12 months from today
- Realistic patterns for selected industry:
  - **Restaurant**: Lunch peak (12pm-2pm), dinner peak (7pm-9pm), higher on weekends
  - **Distributor**: Business hours (9am-6pm), no weekends, bulk quantities
  - **Clothing**: Retail hours (10am-8pm), seasonal peaks, individual units
  - **Electronics**: Retail hours (10am-8pm), higher ticket items, warranty patterns
  - **Medical**: Business hours (8am-7pm), consistent demand, prescription cycles
- Transaction fields:
  - transaction_datetime: Random within realistic hours for industry
  - transaction_id: DEMO-{location_id}-{sequence}
  - product_id: Industry-specific (e.g., "FOOD-001" for restaurant)
  - quantity: Realistic for industry (1-5 for retail, 10-100 for distributor)
  - price_total: Chilean pesos (CLP), realistic pricing
  - cost_total: 60-80% of price_total
  - margin: price_total - cost_total
  - customer_id: CUST-{random} (optional)
  - category: Industry-specific categories

**And** transactions are distributed across the 3 locations (60% Casa Matriz, 25% Sucursal 1, 15% Sucursal 2)

### AC#5: Demo Data Aggregation

**Given** synthetic transactions are generated
**When** the aggregation pipeline runs
**Then** the system calculates aggregates for all time granularities:
- Hourly aggregates (aggregates_hourly table)
- Daily aggregates (aggregates_daily table)
- Weekly aggregates (aggregates_weekly table)
- Monthly aggregates (aggregates_monthly table)
- Quarterly aggregates (aggregates_quarterly table)
- Yearly aggregates (aggregates_yearly table)

**And** each aggregate includes: revenue, transaction_count, avg_transaction, growth_pct (vs previous period)
**And** aggregates exist for each location and company-level rollups

### AC#6: Demo Banner Display

**Given** I'm viewing any page in the app
**When** my active company is a demo company (is_demo=TRUE)
**Then** I see a persistent banner at the top:
- Spanish text: "Estás usando datos de demostración. [Crea tu empresa real →]"
- English text: "You're using demo data. [Create your real company →]"
- Blue/info color scheme (not red/warning)
- Link to company creation page
- Dismiss button (X) that hides banner for current session only

**And** the banner reappears on next login until I create a real company
**And** dismissal state is stored in sessionStorage (not localStorage)

### AC#7: Demo Company Restrictions

**Given** my active company is a demo company (is_demo=TRUE)
**When** I attempt to upload CSV data via /api/v1/data/upload
**Then** the backend returns 400 Bad Request with error:
- Spanish: "Esta es una cuenta de demostración. Crea una empresa real para subir datos."
- English: "This is a demo account. Create a real company to upload data."

**And** the CSV upload UI shows a disabled state with explanatory tooltip
**And** all other features (dashboards, analytics, benchmarking) work normally

### AC#8: Real Company Creation from Demo

**Given** I'm using a demo company
**When** I click "Crea tu empresa real" from the banner or create company manually
**Then** I can create a real company following Story 3.1 flow
**And** both demo and real company remain accessible via company switcher
**And** I can switch between demo and real company anytime
**And** the demo banner only appears when demo company is active

### AC#9: Simulated Sector Benchmarking Data

**Given** the demo company exists
**When** I view benchmarking/percentile features
**Then** the system shows simulated sector data:
- My demo company percentile: 68th (realistic mid-high performance)
- Sector average: Calculated to place demo at 68th percentile
- Performance tier: Blue (Strong, 75-89% range) - slightly aspirational
- Peer count: "Comparing with 150+ similar businesses"

**And** benchmarking calculations use synthetic peer data (not real companies)
**And** synthetic peers are flagged internally to exclude from real benchmarking

## Tasks / Subtasks

### Task 1: Backend - User Demo Flag & Industry Selection (AC: #1, #2)
- [ ] Add `demo_created` boolean field to users table (default: FALSE)
  - [ ] Create Alembic migration: add column `demo_created`
  - [ ] Update User model in `backend/app/models/user.py`
- [ ] Create API endpoint: GET /api/v1/users/me/demo-status
  - [ ] Return {demo_created: boolean, has_companies: boolean}
  - [ ] Used by frontend to show industry modal
- [ ] Create API endpoint: POST /api/v1/demo/create
  - [ ] Accept: {industry: string} (Restaurant/Distributor/Clothing/Electronics/Medical)
  - [ ] Validate industry is one of 5 allowed values
  - [ ] Call demo company creation service
  - [ ] Return CompanyResponse with demo company data

### Task 2: Backend - Demo Company Creation Service (AC: #2, #3)
- [ ] Create `backend/app/services/demo_company.py`
  - [ ] `create_demo_company(user_id, industry)` async function
  - [ ] Generate demo company:
    - name: f"Demo - {industry}"
    - country: "CL"
    - identifier: f"DEMO-{uuid4()}"
    - is_demo: TRUE
    - industry: industry parameter
    - timezone: "America/Santiago"
    - currency: "CLP"
    - owner_id: user_id
  - [ ] Create 3 demo locations using location service
  - [ ] Set user.demo_created = TRUE
  - [ ] Return company object
- [ ] Add transaction wrapping (BEGIN/COMMIT/ROLLBACK)
- [ ] Handle errors gracefully (rollback on failure)

### Task 3: Backend - Synthetic Transaction Generator (AC: #4)
- [ ] Create `backend/app/services/synthetic_data.py`
  - [ ] `generate_synthetic_transactions(company_id, industry, months=12, count=10000)` function
  - [ ] Industry-specific patterns:
    - [ ] Restaurant: lunch/dinner peaks, weekend boost
    - [ ] Distributor: business hours only, bulk quantities
    - [ ] Clothing: retail hours, seasonal variation
    - [ ] Electronics: retail hours, high-ticket items
    - [ ] Medical: business hours, consistent demand
  - [ ] Chilean holiday awareness (Fiestas Patrias, Christmas)
  - [ ] Realistic pricing for each industry (CLP)
  - [ ] Location distribution: 60%/25%/15%
  - [ ] Batch insert transactions (1000 rows at a time)
- [ ] Add helper functions:
  - [ ] `get_realistic_price_range(industry)` → (min, max) CLP
  - [ ] `get_business_hours(industry)` → (open_hour, close_hour)
  - [ ] `generate_product_id(industry, index)` → product identifier
  - [ ] `calculate_margin(price, industry)` → cost and margin

### Task 4: Backend - Demo Data Aggregation (AC: #5)
- [ ] Reuse existing aggregation pipeline from Epic 1/4
- [ ] Create `backend/app/services/demo_aggregation.py`
  - [ ] `run_demo_aggregation(company_id)` async function
  - [ ] Trigger multi-temporal aggregation for all granularities
  - [ ] Calculate growth_pct comparing demo periods
  - [ ] Store in aggregates_* tables with is_demo context
- [ ] Add validation: verify all aggregates created successfully
- [ ] Log completion with metrics (transaction count, aggregate count)

### Task 5: Backend - Demo Company Restrictions (AC: #7)
- [ ] Update CSV upload endpoint: /api/v1/data/upload
  - [ ] Check if current company has is_demo=TRUE
  - [ ] If TRUE, return 400 Bad Request:
    ```json
    {
      "status": "error",
      "message": "Esta es una cuenta de demostración. Crea una empresa real para subir datos.",
      "message_en": "This is a demo account. Create a real company to upload data."
    }
    ```
  - [ ] If FALSE, proceed with normal CSV upload flow
- [ ] Add middleware helper: `is_demo_company(company_id)` → boolean
- [ ] Document restriction in API docs (OpenAPI schema)

### Task 6: Backend - Simulated Benchmarking Data (AC: #9)
- [ ] Create `backend/app/services/demo_benchmarking.py`
  - [ ] `generate_synthetic_peer_data(industry, company_revenue)` function
  - [ ] Calculate sector average to place demo at 68th percentile
  - [ ] Generate synthetic peer distribution (150 companies)
  - [ ] Flag synthetic data with is_demo=TRUE in benchmarks table
- [ ] Update benchmarking service:
  - [ ] Exclude demo companies from real sector averages
  - [ ] Include synthetic peers only when querying demo company benchmarks
  - [ ] Return consistent percentile: 68th for demo companies
- [ ] Add tier calculation: Blue tier (Strong, 75-89%)

### Task 7: Frontend - Industry Selection Modal (AC: #1)
- [ ] Create `frontend/src/components/demo/IndustrySelectionModal.tsx`
  - [ ] Modal triggered on first login if demo_created=FALSE
  - [ ] Display 5 industry options with icons:
    - Restaurant (🍽️)
    - Distributor (📦)
    - Clothing (👕)
    - Electronics (💻)
    - Medical (⚕️)
  - [ ] Single selection (radio buttons or large clickable cards)
  - [ ] "Create Demo" button (disabled until selection)
  - [ ] Loading state during demo creation
  - [ ] Error handling (retry on failure)
- [ ] Add to App.tsx routing logic:
  - [ ] Check demo status on app load
  - [ ] Show modal if needed
  - [ ] Block navigation until demo created or dismissed

### Task 8: Frontend - Demo Banner Component (AC: #6)
- [ ] Create `frontend/src/components/demo/DemoBanner.tsx`
  - [ ] Fixed position at top of page (z-index high)
  - [ ] Spanish text with link to company creation
  - [ ] Dismiss button (X) that hides for session
  - [ ] sessionStorage key: `demoBannerDismissed_{companyId}`
  - [ ] Blue/info color scheme (not warning red)
  - [ ] Responsive design (mobile-friendly)
- [ ] Integrate into Layout.tsx:
  - [ ] Show banner when active company has is_demo=TRUE
  - [ ] Hide when sessionStorage dismissal exists
  - [ ] Reset dismissal on company switch

### Task 9: Frontend - Demo Restrictions UI (AC: #7)
- [ ] Update CSV upload page `frontend/src/pages/Upload.tsx`
  - [ ] Check if active company is demo (from Zustand store)
  - [ ] If demo:
    - Disable upload button
    - Show tooltip: "Demo accounts cannot upload data"
    - Add info message: "Create a real company to upload your data"
    - Link to company creation
  - [ ] If real company: normal upload flow
- [ ] Update upload API call to handle 400 error
  - [ ] Show error toast with Spanish message
  - [ ] Suggest creating real company

### Task 10: Frontend - Demo Company Indicator (AC: #8)
- [ ] Update CompanySwitcher dropdown component
  - [ ] Show "Demo" badge next to demo companies
  - [ ] Visual indicator (different icon or color)
  - [ ] Tooltip: "This is a demo company with synthetic data"
- [ ] Update dashboard header
  - [ ] Show subtle "Demo Data" indicator when viewing demo
  - [ ] Link to create real company
- [ ] Ensure company creation flow works from demo context

### Task 11: Testing - Backend Demo Flow Tests (AC: #1-5, #7, #9)
- [ ] Create `backend/tests/api/test_demo.py`
  - [ ] Test POST /api/v1/demo/create with each industry
  - [ ] Verify demo company created with correct attributes
  - [ ] Verify 3 locations created
  - [ ] Verify 10,000 transactions generated
  - [ ] Verify aggregates calculated for all granularities
  - [ ] Verify user.demo_created set to TRUE
  - [ ] Test CSV upload restriction (400 error for demo companies)
  - [ ] Test benchmarking returns simulated data for demo
- [ ] Create `backend/tests/services/test_synthetic_data.py`
  - [ ] Test industry-specific patterns (Restaurant peaks, etc.)
  - [ ] Test date range (12 months)
  - [ ] Test location distribution (60%/25%/15%)
  - [ ] Test realistic pricing for each industry
  - [ ] Test transaction field generation

### Task 12: Testing - Frontend Demo Components (AC: #1, #6, #7)
- [ ] Create `frontend/src/components/demo/IndustrySelectionModal.test.tsx`
  - [ ] Test modal renders with 5 industry options
  - [ ] Test industry selection updates state
  - [ ] Test "Create Demo" button disabled until selection
  - [ ] Test API call on submit
  - [ ] Test loading state during creation
- [ ] Create `frontend/src/components/demo/DemoBanner.test.tsx`
  - [ ] Test banner renders for demo companies
  - [ ] Test banner hidden for real companies
  - [ ] Test dismiss button hides banner
  - [ ] Test dismissal persists in sessionStorage
  - [ ] Test banner reappears on company switch
- [ ] Create `frontend/src/pages/Upload.test.tsx` (update existing)
  - [ ] Test upload disabled for demo companies
  - [ ] Test error message displayed
  - [ ] Test upload works for real companies

### Task 13: E2E Testing - Complete Demo Flow (AC: #1-8)
- [ ] Create `frontend/tests/e2e/demo-flow.spec.ts`
  - [ ] Test new user registration → login → industry modal
  - [ ] Test industry selection → demo creation → dashboard load
  - [ ] Verify demo banner appears on dashboard
  - [ ] Verify demo data visible (12 months of transactions)
  - [ ] Test dashboard navigation with demo data
  - [ ] Test CSV upload blocked with error message
  - [ ] Test create real company from demo banner link
  - [ ] Test company switcher shows both demo and real
  - [ ] Verify demo banner only on demo company
- [ ] Verify performance: Demo creation completes in <10 seconds

## Dev Notes

### Synthetic Data Generation Strategy

**Industry-Specific Patterns:**

```python
INDUSTRY_PATTERNS = {
    "Restaurant": {
        "business_hours": (7, 23),  # 7am-11pm
        "peak_hours": [(12, 14), (19, 21)],  # Lunch & Dinner
        "weekend_multiplier": 1.3,
        "price_range_clp": (5000, 50000),  # $5k-$50k
        "avg_margin_pct": 0.65,  # 35% margin
        "products": ["FOOD-{i:03d}" for i in range(1, 51)]
    },
    "Distributor": {
        "business_hours": (9, 18),  # 9am-6pm
        "peak_hours": [(10, 12)],  # Morning
        "weekend_multiplier": 0,  # No weekends
        "price_range_clp": (50000, 500000),  # Bulk orders
        "avg_margin_pct": 0.80,  # 20% margin
        "products": ["DIST-{i:03d}" for i in range(1, 31)]
    },
    "Clothing": {
        "business_hours": (10, 20),  # 10am-8pm
        "peak_hours": [(18, 20)],  # Evening
        "weekend_multiplier": 1.5,
        "price_range_clp": (10000, 100000),
        "avg_margin_pct": 0.50,  # 50% margin (retail)
        "products": ["CLOTH-{i:03d}" for i in range(1, 41)]
    },
    "Electronics": {
        "business_hours": (10, 20),
        "peak_hours": [(16, 19)],
        "weekend_multiplier": 1.2,
        "price_range_clp": (50000, 1000000),  # High ticket
        "avg_margin_pct": 0.70,  # 30% margin
        "products": ["ELEC-{i:03d}" for i in range(1, 31)]
    },
    "Medical": {
        "business_hours": (8, 19),  # 8am-7pm
        "peak_hours": [(9, 11), (15, 17)],
        "weekend_multiplier": 0.5,  # Half capacity weekends
        "price_range_clp": (3000, 200000),
        "avg_margin_pct": 0.60,  # 40% margin
        "products": ["MED-{i:03d}" for i in range(1, 61)]
    }
}
```

**Chilean Holidays to Consider:**
- New Year (Jan 1)
- Fiestas Patrias (Sep 18-19) - highest sales for Restaurant/Retail
- Christmas (Dec 25) - peak retail season
- Easter (variable)

**Location Distribution:**
- Casa Matriz (primary): 60% of transactions
- Sucursal 1: 25% of transactions
- Sucursal 2: 15% of transactions

### Demo Company Isolation

**Database Flagging:**
- `companies.is_demo = TRUE`
- `transactions` linked to demo company have implicit demo flag via company_id
- `aggregates_*` tables include demo data but are filtered in real benchmarking
- `benchmarks` table has `is_synthetic = TRUE` for simulated peer data

**Benchmarking Logic:**
```python
# Real sector averages (exclude demo companies)
real_companies = session.query(Company).filter(Company.is_demo == False)

# Demo benchmarking (include only synthetic peers)
if current_company.is_demo:
    # Return pre-calculated synthetic benchmarks
    return get_synthetic_benchmarks(company.industry)
else:
    # Calculate from real company data
    return calculate_sector_averages(real_companies)
```

### Demo Creation Performance

**Target:** <10 seconds for complete demo setup

**Optimization Strategy:**
1. Use Celery background task for synthetic data generation (non-blocking)
2. Batch insert transactions (1000 rows per batch)
3. Run aggregation pipeline asynchronously
4. Show loading modal with progress: "Generating 10,000 transactions..."
5. Redirect to dashboard when company created (data loads in background)

**Async Flow:**
```python
# In POST /api/v1/demo/create endpoint
company = create_demo_company(user, industry)  # Fast sync
create_demo_locations(company)  # Fast sync
task = generate_demo_data.delay(company.id, industry)  # Async Celery
return {"company": company, "task_id": task.id, "status": "processing"}

# Frontend polls /api/v1/demo/status/{task_id}
# When complete, refresh dashboard data
```

### API Contracts

**Create Demo Company:**
```json
// Request
POST /api/v1/demo/create
Authorization: Bearer {jwt_token}
{
  "industry": "Restaurant"
}

// Response (Success)
{
  "status": "success",
  "data": {
    "company": {
      "id": 5,
      "name": "Demo - Restaurant",
      "is_demo": true,
      "industry": "Restaurant",
      "locations": [
        {"id": 10, "name": "Demo - Restaurant - Casa Matriz", "is_primary": true},
        {"id": 11, "name": "Demo - Restaurant - Sucursal 1", "is_primary": false},
        {"id": 12, "name": "Demo - Restaurant - Sucursal 2", "is_primary": false}
      ]
    },
    "task_id": "uuid-task-id",
    "status": "processing",
    "estimated_time": "5-10 seconds"
  },
  "message": "Demo company created. Generating synthetic data..."
}
```

**Check Demo Data Status:**
```json
// Request
GET /api/v1/demo/status/{task_id}

// Response (Processing)
{
  "status": "success",
  "data": {
    "task_status": "processing",
    "progress": 45,
    "message": "Generating synthetic transactions... (4,500 / 10,000)"
  }
}

// Response (Complete)
{
  "status": "success",
  "data": {
    "task_status": "completed",
    "progress": 100,
    "transactions_generated": 10000,
    "aggregates_calculated": true,
    "message": "Demo data ready!"
  }
}
```

### Learnings from Previous Story (3-1)

**From Story 3-1 (Company Creation with First Location)**:
- Company creation with auto-location pattern is established
- RUT validation algorithm documented and tested
- user_companies junction table pattern for roles
- JWT refresh with tenant_id on company creation
- Transaction wrapping for atomic operations (company + location + user_company)
- RLS context setup immediately after company creation

**Key Patterns to Reuse**:
- Use `create_company()` service method from Story 3.1
- Extend with `is_demo=TRUE` parameter
- Reuse location creation logic for 3 demo locations
- Follow same JWT refresh pattern
- Apply same RLS context setting
- Use wrapped API response format: `{status, data, message}`

**Files to Reference**:
- `backend/app/services/company.py` - Company creation logic
- `backend/app/services/location.py` - Location creation logic
- `backend/app/api/v1/endpoints/companies.py` - Company endpoints
- `frontend/src/pages/CompanyCreate.tsx` - Company creation UI patterns

[Source: stories/3-1-company-creation-flow-with-first-location.md]

### Architecture Alignment

**Tech Spec References (Epic 3):**
- Demo company creation workflow: [Source: tech-spec-epic-3.md#Workflow-4-Playground-Demo-Creation]
- Demo data generation: [Source: tech-spec-epic-3.md#DemoDataService]
- Synthetic transaction patterns: [Source: tech-spec-epic-3.md#Workflows-and-Sequencing]
- Demo company restrictions: [Source: tech-spec-epic-3.md#AC32-Demo-Company-Isolation]

**Architecture References:**
- Database seeding infrastructure: [Source: architecture.md#Database-Seeding]
- Celery background tasks: [Source: architecture.md#Backend-Background-Processing]
- Multi-temporal aggregation: [Source: architecture.md#Aggregation-Pipeline-Flow]

### Project Structure Notes

**New Files to Create:**
- Backend:
  - `backend/app/services/demo_company.py` - Demo company creation orchestration
  - `backend/app/services/synthetic_data.py` - Transaction generation logic
  - `backend/app/services/demo_aggregation.py` - Demo data aggregation
  - `backend/app/services/demo_benchmarking.py` - Synthetic peer data
  - `backend/app/api/v1/endpoints/demo.py` - Demo-specific endpoints
  - `backend/alembic/versions/xxx_add_demo_flag.py` - Migration for demo_created field
  - `backend/tests/api/test_demo.py` - Demo API tests
  - `backend/tests/services/test_synthetic_data.py` - Synthetic data tests

- Frontend:
  - `frontend/src/components/demo/IndustrySelectionModal.tsx` - Industry selection
  - `frontend/src/components/demo/DemoBanner.tsx` - Persistent demo banner
  - `frontend/src/api/demo.ts` - Demo API client
  - `frontend/src/pages/Upload.tsx` (update) - Add demo restrictions
  - `frontend/tests/e2e/demo-flow.spec.ts` - E2E demo tests

**Files to Modify:**
- Backend:
  - `backend/app/models/user.py` - Add demo_created field
  - `backend/app/api/v1/endpoints/data.py` - Add demo company check
  - `backend/app/services/benchmarking.py` - Exclude demo from real averages

- Frontend:
  - `frontend/src/components/layout/Layout.tsx` - Add DemoBanner
  - `frontend/src/components/companies/CompanySwitcher.tsx` - Add demo badge
  - `frontend/src/store/uiStore.ts` - Track demo dismissal

### Security Considerations

**Demo Data Isolation:**
- ✅ Demo companies flagged with is_demo=TRUE (immutable after creation)
- ✅ Demo transactions isolated by company_id via RLS
- ✅ Synthetic benchmarking data flagged separately (is_synthetic=TRUE)
- ✅ Real sector averages EXCLUDE demo companies (filter: is_demo=FALSE)
- ✅ Demo companies CANNOT upload real CSV data (enforced at API level)

**User Data Protection:**
- ✅ Demo data generation does NOT access other users' real data
- ✅ Synthetic patterns use randomized data only
- ✅ No PII included in demo transactions (customer_id is synthetic)

**Performance Limits:**
- ❌ Prevent abuse: Limit 1 demo company per user (enforced by demo_created flag)
- ✅ Celery task timeout: 30 seconds max for demo data generation
- ✅ Fallback: If generation fails, create demo with minimal data (1,000 transactions)

### Testing Strategy

**Backend Tests:**
- Unit tests for synthetic data patterns (industry-specific logic)
- Integration tests for demo company creation (company + locations + transactions)
- API tests for demo creation endpoint
- Tests for CSV upload restriction (400 error)
- Tests for benchmarking isolation (demo vs real)

**Frontend Tests:**
- Component tests for industry modal (5 options, selection, submission)
- Component tests for demo banner (display, dismissal, persistence)
- Component tests for upload restrictions (disabled state, error message)
- E2E test for complete flow: registration → industry → demo → dashboard

**Coverage Target:**
- 80% for demo-specific services (synthetic_data.py, demo_company.py)
- E2E test must verify: modal → creation → dashboard with data in <10 seconds

**Performance Test:**
- Verify demo creation completes in <10 seconds (p95)
- Verify 10,000 transactions generate without timeout
- Verify dashboard loads with demo data in <2 seconds

## References

- Epic 3 Requirements: [Source: docs/epics.md#Epic-3-Story-3.4]
- Tech Spec Epic 3: [Source: docs/sprint-artifacts/tech-spec-epic-3.md]
- Architecture - Database Seeding: [Source: docs/architecture.md#Database-Seeding]
- Architecture - Celery Tasks: [Source: docs/architecture.md#Backend-Background-Processing]
- Story 3.0 - Test Infrastructure: [Source: stories/3-0-test-infrastructure-setup.md]
- Story 3.1 - Company Creation: [Source: stories/3-1-company-creation-flow-with-first-location.md]
- UX Design - Demo Experience: [Source: docs/ux-design-specification.md#Demo-Company-Onboarding]

## Dev Agent Record

### Context Reference

- [docs/sprint-artifacts/stories/3-2-playground-demo-company-auto-creation.context.xml](3-2-playground-demo-company-auto-creation.context.xml)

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

- **2025-11-18**: Story created from Epic 3.4 requirements (mapped to 3-2 in sprint status)
- **Status**: drafted → ready for story-context workflow
- **Note**: Story 3.1 (Company Creation) is a BLOCKER - demo creation reuses company creation service
