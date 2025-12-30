# Epic Technical Specification: Cross-Tenant Benchmarking

Date: 2025-12-29
Author: Gabe
Epic ID: 7
Status: Draft

---

## Overview

Epic 7 implements cross-tenant benchmarking capabilities that allow opted-in users to compare their business performance against anonymized sector peers. This is the "killer feature" of MasMeCrece - transforming raw business data into competitive intelligence through percentile rankings, sector comparisons, and gamification elements.

Building on the Performance Index infrastructure established in Epic 6 (calculation engine, tier badges, animated reveals, historical trends), Epic 7 adds the critical multi-tenant aggregation layer that makes benchmarking meaningful. The epic implements k-anonymity protection (k=5 minimum companies per sector) to ensure privacy while enabling valuable cross-company insights.

Key capabilities delivered:
- **K-Anonymity Aggregation Engine**: Sector-level statistics calculated nightly with privacy guarantees
- **Opt-In/Opt-Out Flow**: Clear onboarding experience with value proposition and consent management
- **Percentile Rankings**: Real-time position calculation against sector peers
- **Cold Start Strategy**: Demo data for sectors below k-anonymity threshold
- **Sector Consolidation**: Initial 3-sector model (Retail, Food Service, Other) for faster critical mass

## Objectives and Scope

### In-Scope

1. **K-Anonymity Aggregation** (Story 7-1)
   - Nightly Celery task calculating sector averages
   - Privacy threshold: k=5 companies minimum per sector
   - Aggregate metrics: avg, median, p25, p50, p75, p90, company count
   - sector_averages table with Redis caching (24h TTL)

2. **Opt-In/Opt-Out Onboarding** (Story 7-2)
   - Multi-step onboarding wizard with benchmarking consent step
   - Value proposition display: "See how you compare to 500+ similar businesses"
   - Toggle control with privacy explanation modal
   - opt_in_benchmarking column in companies table

3. **Percentile Ranking Calculation & Display** (Story 7-3)
   - Real-time percentile calculation against sector peers
   - Integration with Epic 6 PerformanceIndexCard component
   - Historical percentile tracking (percentile_history table)
   - Color-coded tier display (reusing Epic 6 TierBadge)

4. **Opt-Out User Experience** (Story 7-4)
   - Degraded but functional experience for non-participants
   - Greyed-out comparison indicators with "Opt-in to unlock" tooltips
   - Conversion funnel tracking for opt-in rate optimization
   - Re-engagement prompts for opt-out users

5. **Sector Consolidation** (Story 7-5)
   - Initial 3-sector model: Retail, Food Service, Other
   - Sector assignment during company creation
   - Future expansion path to 10+ granular sectors

6. **Cold Start with Demo Data** (Story 7-6)
   - Hardcoded demo dataset for sectors below k=5 threshold
   - Clear "Demo Preview" badge when using synthetic data
   - Seamless transition when sector reaches critical mass

### Out-of-Scope

- Multi-level benchmarking (company vs location) - deferred to Epic 8
- Inter-company comparison for multi-company owners - deferred
- Percentile educational content/help system - deferred
- Advanced sector insights (what top performers do differently) - deferred
- WhatsApp sharing of benchmarking results - deferred to Epic 8

## System Architecture Alignment

### Component Dependencies

| Component | Role | Architecture Reference |
|-----------|------|------------------------|
| PostgreSQL + RLS | Sector averages storage, privacy isolation | Section 3.1 |
| Redis | Cached sector averages (24h TTL), percentile cache | Section 3.2 |
| Celery | Nightly aggregation task, sector average calculation | Section 3.3 |
| React Query | Frontend caching, optimistic updates | Section 4.1 |
| Zustand | Benchmarking opt-in state, sector context | Section 4.2 |

### Data Flow

```
Company Data (RLS isolated)
    ↓
Nightly Aggregation Task (2 AM UTC)
    ↓
K-Anonymity Check (k ≥ 5?)
    ↓ YES                    ↓ NO
sector_averages table    Skip sector (log)
    ↓
Redis Cache (24h TTL)
    ↓
/api/v1/analytics/percentile
    ↓
Frontend: PerformanceIndexCard + PercentileRanking
```

### Constraints

1. **Privacy Compliance**: Chilean Law 19.628 - no individual company data exposed
2. **K-Anonymity**: Minimum k=5 companies per sector before showing benchmarks
3. **Opt-In Model**: Default opt-in recommended but user can opt-out
4. **Performance**: Nightly aggregation <10 seconds (NFR1.7)
5. **Existing Infrastructure**: Must integrate with Epic 6 PerformanceIndexCard

---

## Detailed Design

### Services and Modules

| Service/Module | Responsibility | Inputs | Outputs | Owner |
|----------------|----------------|--------|---------|-------|
| SectorAggregationService | Calculate k-anonymous sector averages | Opt-in companies, time period | SectorAverages records | Backend |
| PercentileCalculationService | Calculate company percentile in sector | Company revenue, sector averages | Percentile (0-100) | Backend |
| BenchmarkingOptInService | Manage opt-in/opt-out state | Company ID, opt-in boolean | Updated company | Backend |
| ColdStartDataProvider | Provide demo data for underpopulated sectors | Sector, period | Demo SectorAverages | Backend |
| sector_aggregation_task | Nightly Celery task | None (scheduled) | Updated sector_averages | Backend |
| BenchmarkingOptInStep | Onboarding wizard component | User context | Opt-in selection | Frontend |
| PercentileDisplay | Percentile visualization | Percentile value, tier | UI with ranking | Frontend |
| SectorComparisonCard | Sector comparison UI | Sector averages, company data | Comparison visualization | Frontend |

### Data Models and Contracts

#### sector_averages Table (NEW)

```sql
CREATE TABLE sector_averages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    industry VARCHAR(50) NOT NULL,  -- 'retail', 'food_service', 'other'
    country VARCHAR(2) NOT NULL DEFAULT 'CL',
    period_type VARCHAR(10) NOT NULL,  -- 'monthly', 'yearly'
    period_date DATE NOT NULL,
    avg_revenue DECIMAL(15,2) NOT NULL,
    median_revenue DECIMAL(15,2) NOT NULL,
    p25_revenue DECIMAL(15,2) NOT NULL,
    p50_revenue DECIMAL(15,2) NOT NULL,
    p75_revenue DECIMAL(15,2) NOT NULL,
    p90_revenue DECIMAL(15,2) NOT NULL,
    company_count INTEGER NOT NULL,
    is_demo_data BOOLEAN DEFAULT FALSE,
    calculated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),

    CONSTRAINT sector_averages_k_anonymity CHECK (company_count >= 5 OR is_demo_data = TRUE),
    UNIQUE (industry, country, period_type, period_date)
);

CREATE INDEX idx_sector_averages_lookup ON sector_averages(industry, country, period_type, period_date);
```

#### percentile_history Table (NEW)

```sql
CREATE TABLE percentile_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    company_id UUID NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    period_date DATE NOT NULL,
    period_type VARCHAR(10) NOT NULL DEFAULT 'monthly',
    percentile INTEGER NOT NULL CHECK (percentile >= 0 AND percentile <= 100),
    tier VARCHAR(10) NOT NULL,  -- 'elite', 'strong', 'average', 'needs_improvement'
    sector_company_count INTEGER NOT NULL,
    calculated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),

    UNIQUE (company_id, period_date, period_type)
);

-- RLS Policy
ALTER TABLE percentile_history ENABLE ROW LEVEL SECURITY;
CREATE POLICY percentile_history_tenant_isolation ON percentile_history
    FOR ALL USING (company_id IN (
        SELECT company_id FROM user_companies
        WHERE user_id = current_setting('app.current_user_id')::uuid
    ));

CREATE INDEX idx_percentile_history_company ON percentile_history(company_id, period_date DESC);
```

#### Companies Table Extension

```sql
ALTER TABLE companies ADD COLUMN opt_in_benchmarking BOOLEAN DEFAULT TRUE;
ALTER TABLE companies ADD COLUMN sector VARCHAR(50) DEFAULT 'other';
```

#### Pydantic Schemas

```python
# backend/app/schemas/benchmarking.py

class SectorAveragesResponse(BaseModel):
    industry: str
    country: str = "CL"
    period_type: str
    period_date: date
    avg_revenue: Decimal
    median_revenue: Decimal
    p25_revenue: Decimal
    p50_revenue: Decimal
    p75_revenue: Decimal
    p90_revenue: Decimal
    company_count: int
    is_demo_data: bool

class PercentileResponse(BaseModel):
    company_id: UUID
    period_date: date
    percentile: int  # 0-100
    tier: str  # 'elite', 'strong', 'average', 'needs_improvement'
    sector_company_count: int
    is_demo_data: bool
    trend: Optional[int]  # Change from previous period (-100 to +100)

class BenchmarkingOptInRequest(BaseModel):
    opt_in_benchmarking: bool

class BenchmarkingOptInResponse(BaseModel):
    company_id: UUID
    opt_in_benchmarking: bool
    updated_at: datetime
```

### APIs and Interfaces

#### GET /api/v1/analytics/sector-averages

**Purpose**: Retrieve sector averages for benchmarking display

**Request**:
```
GET /api/v1/analytics/sector-averages?industry=retail&period_type=monthly&period_date=2025-12
Authorization: Bearer <token>
```

**Response** (200 OK):
```json
{
  "industry": "retail",
  "country": "CL",
  "period_type": "monthly",
  "period_date": "2025-12-01",
  "avg_revenue": 12500000.00,
  "median_revenue": 10800000.00,
  "p25_revenue": 6500000.00,
  "p50_revenue": 10800000.00,
  "p75_revenue": 15200000.00,
  "p90_revenue": 22000000.00,
  "company_count": 47,
  "is_demo_data": false
}
```

**Error Responses**:
- 404: Sector not found or below k-anonymity threshold (no demo fallback)
- 403: User not authorized for this company

#### GET /api/v1/analytics/percentile

**Purpose**: Get company's percentile ranking in sector

**Request**:
```
GET /api/v1/analytics/percentile?company_id={uuid}&period_date=2025-12
Authorization: Bearer <token>
```

**Response** (200 OK):
```json
{
  "company_id": "uuid-here",
  "period_date": "2025-12-01",
  "percentile": 68,
  "tier": "strong",
  "sector_company_count": 47,
  "is_demo_data": false,
  "trend": 5
}
```

**Error Responses**:
- 403: Company not opted-in to benchmarking
- 404: No data for this period

#### PUT /api/v1/companies/{company_id}/benchmarking

**Purpose**: Update benchmarking opt-in status

**Request**:
```
PUT /api/v1/companies/{company_id}/benchmarking
Authorization: Bearer <token>
Content-Type: application/json

{
  "opt_in_benchmarking": true
}
```

**Response** (200 OK):
```json
{
  "company_id": "uuid-here",
  "opt_in_benchmarking": true,
  "updated_at": "2025-12-29T10:30:00Z"
}
```

**Error Responses**:
- 403: User not owner/manager of company
- 404: Company not found

#### GET /api/v1/analytics/percentile-history

**Purpose**: Get historical percentile rankings for trends

**Request**:
```
GET /api/v1/analytics/percentile-history?company_id={uuid}&months=12
Authorization: Bearer <token>
```

**Response** (200 OK):
```json
{
  "company_id": "uuid-here",
  "history": [
    {"period_date": "2025-12-01", "percentile": 68, "tier": "strong"},
    {"period_date": "2025-11-01", "percentile": 63, "tier": "strong"},
    {"period_date": "2025-10-01", "percentile": 58, "tier": "average"}
  ]
}
```

### Workflows and Sequencing

#### Workflow 1: Nightly Sector Aggregation

```
┌─────────────────────────────────────────────────────────────┐
│                  2 AM UTC Daily Trigger                      │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│  For each (industry, country) combination:                   │
│  1. Query opt-in companies with data for period              │
│  2. Calculate: AVG, MEDIAN, P25, P50, P75, P90              │
│  3. Count companies                                          │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│              K-Anonymity Check: count >= 5?                  │
└─────────────────────────────────────────────────────────────┘
        │ YES                                    │ NO
        ▼                                        ▼
┌───────────────────────┐          ┌──────────────────────────┐
│ Save to sector_averages│          │ Log: "Sector {x} skipped │
│ is_demo_data = FALSE  │          │ - only {n} companies"    │
└───────────────────────┘          └──────────────────────────┘
        │                                        │
        ▼                                        ▼
┌─────────────────────────────────────────────────────────────┐
│         Update Redis cache (24h TTL)                         │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│     Calculate percentiles for all opt-in companies           │
│     Store in percentile_history table                        │
└─────────────────────────────────────────────────────────────┘
```

#### Workflow 2: User Opt-In During Onboarding

```
┌─────────────────────────────────────────────────────────────┐
│               User reaches Step 3: Benchmarking              │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│  Display: Value proposition + Toggle (default ON)            │
│  "See how you compare to 500+ similar businesses"            │
│  [?] "How we protect your data" modal link                   │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                User clicks Continue                          │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│  PUT /companies/{id}/benchmarking                            │
│  {opt_in_benchmarking: toggle_value}                         │
└─────────────────────────────────────────────────────────────┘
                              │
        ┌─────────────────────┴─────────────────────┐
        │ OPT-IN                                     │ OPT-OUT
        ▼                                            ▼
┌───────────────────────┐              ┌──────────────────────────┐
│ Full benchmarking     │              │ Limited experience:       │
│ features unlocked     │              │ - Basic sector averages   │
│                       │              │ - No percentile rankings  │
│                       │              │ - "Opt-in to unlock" CTAs │
└───────────────────────┘              └──────────────────────────┘
```

#### Workflow 3: Dashboard Percentile Display

```
┌─────────────────────────────────────────────────────────────┐
│              User loads Dashboard                            │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│  Check: company.opt_in_benchmarking?                         │
└─────────────────────────────────────────────────────────────┘
        │ TRUE                                   │ FALSE
        ▼                                        ▼
┌───────────────────────┐          ┌──────────────────────────┐
│ GET /percentile       │          │ Show PerformanceIndexCard │
│                       │          │ with "Opt-in to compare"  │
│                       │          │ greyed-out percentile     │
└───────────────────────┘          └──────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────────────────────┐
│  Check: is_demo_data?                                        │
└─────────────────────────────────────────────────────────────┘
        │ TRUE                                   │ FALSE
        ▼                                        ▼
┌───────────────────────┐          ┌──────────────────────────┐
│ Show "Demo Preview"   │          │ Show real percentile      │
│ badge on card         │          │ ranking with tier badge   │
└───────────────────────┘          └──────────────────────────┘
```

---

## Non-Functional Requirements

### Performance

| Metric | Target | Measurement |
|--------|--------|-------------|
| Nightly aggregation duration | <10 seconds | Celery task timing logs |
| Percentile API response | <200ms (p95) | Application metrics |
| Sector averages cache hit rate | >95% | Redis metrics |
| Dashboard with percentile load | <2 seconds | Lighthouse/RUM |

**Implementation**:
- Redis caching for sector averages (24h TTL)
- Database indexes on lookup patterns
- React Query caching (5min stale, 30min cache)
- Precomputed percentile_history table

### Security

| Requirement | Implementation |
|-------------|----------------|
| Data isolation | RLS policies on percentile_history |
| Opt-in consent | Explicit user action required |
| K-anonymity | Database constraint: company_count >= 5 |
| Authorization | RBAC: owner/manager for opt-in changes |
| Privacy compliance | Chilean Law 19.628: aggregates only |

**Threat Model**:
- Individual company data never exposed in sector averages
- Percentile history only visible to company members
- Demo data clearly marked to prevent confusion

### Reliability/Availability

| Scenario | Behavior |
|----------|----------|
| Aggregation task fails | Retry 3x with exponential backoff, alert on final failure |
| Redis unavailable | Fallback to direct DB query (slower but functional) |
| Sector below k-threshold | Return demo data with is_demo_data=true |
| No percentile for period | Return null with explanation message |

### Observability

| Signal | Purpose |
|--------|---------|
| `sector_aggregation_duration_seconds` | Prometheus histogram for task timing |
| `sector_aggregation_companies_count` | Gauge: companies included per sector |
| `percentile_calculation_count` | Counter: percentiles calculated |
| `benchmarking_opt_in_rate` | Gauge: % of companies opted in |
| `cold_start_sectors_count` | Gauge: sectors using demo data |

**Structured Logging**:
```python
logger.info(
    "sector_aggregation_complete",
    sector=sector,
    company_count=count,
    duration_ms=duration,
    k_anonymity_met=count >= 5
)
```

---

## Dependencies and Integrations

### Python Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| celery | ^5.3.0 | Nightly aggregation task |
| redis | ^4.5.0 | Caching layer |
| sqlalchemy | ^2.0 | ORM for new tables |
| pydantic | ^2.0 | Schema validation |

### Frontend Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| @tanstack/react-query | ^5.0 | Percentile data fetching |
| zustand | ^4.5 | Benchmarking state |
| framer-motion | ^11.0 | Percentile reveal animations (Epic 6) |
| recharts | ^2.10 | Sector comparison charts |

### Internal Dependencies

| Dependency | Required For |
|------------|--------------|
| Epic 6 PerformanceIndexCard | Integrate percentile display |
| Epic 6 TierBadge | Reuse tier color system |
| Epic 6 AnimatedNumber | Percentile reveal |
| Epic 4 aggregates_monthly | Source data for sector averages |
| Epic 3 companies.industry | Sector assignment |

### External Integrations

None for Epic 7. All data sources are internal.

---

## Acceptance Criteria (Authoritative)

### Story 7-1: K-Anonymity Aggregation Engine

| AC# | Acceptance Criteria |
|-----|---------------------|
| AC1 | Nightly Celery task runs at 2 AM UTC |
| AC2 | Sector averages calculated for sectors with ≥5 opt-in companies |
| AC3 | Sectors with <5 companies are skipped and logged |
| AC4 | Aggregates include: avg, median, p25, p50, p75, p90, company_count |
| AC5 | sector_averages table populated with calculated values |
| AC6 | Redis cache updated with 24h TTL |
| AC7 | Database constraint enforces k-anonymity (company_count >= 5) |
| AC8 | Task completes in <10 seconds |

### Story 7-2: Opt-In/Opt-Out Onboarding Flow

| AC# | Acceptance Criteria |
|-----|---------------------|
| AC9 | Onboarding includes benchmarking opt-in step |
| AC10 | Toggle defaults to ON with clear value proposition |
| AC11 | Privacy modal accessible via "How we protect your data" link |
| AC12 | opt_in_benchmarking persisted to companies table |
| AC13 | PUT /companies/{id}/benchmarking endpoint works |
| AC14 | Only owner/manager can change opt-in status |

### Story 7-3: Percentile Ranking Calculation & Display

| AC# | Acceptance Criteria |
|-----|---------------------|
| AC15 | GET /analytics/percentile returns company percentile |
| AC16 | Percentile formula: (companies below / total) × 100 |
| AC17 | percentile_history table stores historical values |
| AC18 | Integration with PerformanceIndexCard component |
| AC19 | Tier badge displays based on percentile range |
| AC20 | Trend arrow shows change from previous period |

### Story 7-4: Opt-Out User Experience & Conversion Funnel

| AC# | Acceptance Criteria |
|-----|---------------------|
| AC21 | Opt-out users see greyed-out comparison indicators |
| AC22 | "Opt-in to unlock" tooltips on disabled features |
| AC23 | Basic sector averages visible to all users |
| AC24 | Percentile rankings hidden for opt-out users |
| AC25 | Settings page allows opt-in toggle change |

### Story 7-5: Sector Consolidation Strategy (3 Initial Sectors)

| AC# | Acceptance Criteria |
|-----|---------------------|
| AC26 | 3 sectors available: Retail, Food Service, Other |
| AC27 | Sector dropdown in company creation form |
| AC28 | companies.sector column stores selection |
| AC29 | Aggregation groups by sector |
| AC30 | Sector displayed on company settings page |

### Story 7-6: Cold Start with Demo Data

| AC# | Acceptance Criteria |
|-----|---------------------|
| AC31 | Demo dataset with 12 months synthetic data |
| AC32 | Demo data returned when sector company_count < 5 |
| AC33 | "Demo Preview" badge displayed on demo data |
| AC34 | is_demo_data flag set to true for demo records |
| AC35 | Seamless transition when sector reaches k=5 |
| AC36 | Demo data stored in seed file (not production DB) |

---

## Traceability Mapping

| AC# | Spec Section | Component/API | Test Idea |
|-----|--------------|---------------|-----------|
| AC1 | Workflows 1 | sector_aggregation_task | Verify task scheduled at 2 AM |
| AC2 | Data Models | SectorAggregationService | Unit test with 5+ companies |
| AC3 | Workflows 1 | SectorAggregationService | Unit test with 4 companies |
| AC4 | Data Models | sector_averages table | Schema validation |
| AC5 | APIs | sector_averages insert | Integration test |
| AC6 | APIs | Redis cache | Verify cache populated |
| AC7 | Data Models | Database constraint | Attempt insert with count=4 |
| AC8 | Performance | Celery task | Timing test with mock data |
| AC9 | Workflows 2 | BenchmarkingOptInStep | E2E onboarding test |
| AC10 | Workflows 2 | Toggle component | Component test |
| AC11 | Workflows 2 | PrivacyModal | Component test |
| AC12 | APIs | PUT /benchmarking | Integration test |
| AC13 | APIs | PUT /benchmarking | API test |
| AC14 | APIs | RBAC middleware | 403 for viewer role |
| AC15 | APIs | GET /percentile | API test |
| AC16 | Data Models | PercentileCalculationService | Unit test |
| AC17 | Data Models | percentile_history | Schema + insert test |
| AC18 | Workflows 3 | PerformanceIndexCard | Component test |
| AC19 | Workflows 3 | TierBadge | Visual regression |
| AC20 | Workflows 3 | TrendIndicator | Component test |
| AC21 | Workflows 3 | Dashboard (opt-out) | E2E test |
| AC22 | Workflows 3 | Tooltip component | Component test |
| AC23 | APIs | GET /sector-averages | API test (no auth) |
| AC24 | Workflows 3 | PercentileDisplay | Conditional render test |
| AC25 | APIs | Settings page | E2E opt-in toggle |
| AC26 | Data Models | Sector enum | Schema test |
| AC27 | Workflows 2 | SectorDropdown | Component test |
| AC28 | Data Models | companies.sector | Migration test |
| AC29 | Workflows 1 | GROUP BY sector | Query test |
| AC30 | APIs | Settings page | E2E display test |
| AC31 | Cold Start | Demo seed data | File existence test |
| AC32 | APIs | ColdStartDataProvider | Unit test |
| AC33 | Workflows 3 | DemoPreviewBadge | Component test |
| AC34 | Data Models | is_demo_data flag | Schema test |
| AC35 | Workflows 1 | Aggregation transition | Integration test |
| AC36 | Cold Start | Demo data location | No production DB records |

---

## Risks, Assumptions, Open Questions

### Risks

| ID | Risk | Likelihood | Impact | Mitigation |
|----|------|------------|--------|------------|
| R1 | Slow sector adoption delays real benchmarking | Medium | High | Demo data provides immediate value |
| R2 | K-anonymity threshold too high (k=5) | Low | Medium | Monitor sector populations, adjust if needed |
| R3 | Users confused by demo vs real data | Medium | Medium | Clear "Demo Preview" badge styling |
| R4 | Nightly task performance degrades with scale | Low | Medium | Batch processing, query optimization |
| R5 | Opt-out rate higher than expected | Medium | High | A/B test value propositions, track funnel |

### Assumptions

| ID | Assumption | Validation |
|----|------------|------------|
| A1 | Epic 6 PerformanceIndexCard available for integration | Verify component exports |
| A2 | Industry field exists on companies table | Check migration history |
| A3 | aggregates_monthly has company revenue data | Verify Epic 4 implementation |
| A4 | Users understand percentile concept | User testing in Epic 6 validated |
| A5 | 3 sectors sufficient for MVP | Product decision documented in PRD |

### Open Questions

| ID | Question | Owner | Due Date | Status |
|----|----------|-------|----------|--------|
| Q1 | Should opt-out users see any sector data? | PM | Pre-implementation | Resolved: Yes, basic averages |
| Q2 | Demo data refresh frequency? | Backend | Sprint planning | Resolved: Static, updated quarterly |
| Q3 | Future sector expansion roadmap? | PM | Post-MVP | Deferred |

---

## Test Strategy Summary

### Test Levels

| Level | Coverage | Framework |
|-------|----------|-----------|
| Unit Tests | 80%+ for services | pytest |
| Integration Tests | API endpoints, DB operations | pytest + httpx |
| Component Tests | React components | Vitest + RTL |
| E2E Tests | Critical paths | Playwright |

### Critical Test Scenarios

1. **K-Anonymity Enforcement**
   - Verify aggregation skips sectors with <5 companies
   - Verify database constraint prevents invalid inserts
   - Verify demo data fallback works

2. **Percentile Calculation**
   - Verify formula: (below / total) × 100
   - Verify historical tracking
   - Verify trend calculation

3. **Opt-In/Opt-Out Flow**
   - Verify onboarding toggle persists
   - Verify RBAC on opt-in changes
   - Verify UI differences for opt-out users

4. **Privacy Compliance**
   - Verify RLS on percentile_history
   - Verify no individual data in sector_averages
   - Verify k-anonymity constraint

### Testing Priority Matrix

| Priority | Tests |
|----------|-------|
| CRITICAL | K-anonymity enforcement, RLS isolation, percentile calculation |
| HIGH | Nightly task execution, opt-in persistence, API responses |
| MEDIUM | Demo data display, trend arrows, component styling |
| LOW | Edge cases (empty sectors, null values) |
