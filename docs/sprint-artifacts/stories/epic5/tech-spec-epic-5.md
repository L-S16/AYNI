# Epic Technical Specification: Dashboard Analytics & Visualizations

Date: 2025-12-07
Author: Gabe
Epic ID: 5
Status: Draft

---

## Overview

Epic 5 delivers the comprehensive analytics dashboard experience that transforms processed transaction data into actionable business intelligence. This is the visualization layer that makes all the data pipeline work from Epic 4 visible and useful to end users—non-technical Chilean small business owners who need clear, opinionated insights without complexity.

This epic implements FR4.1-4.42 from the PRD, covering:
- **Annual Dashboard** with 12 monthly performance cards (FR4.1-4.4)
- **Monthly Dashboard** with daily breakdown and product performance (FR4.5-4.12)
- **Multi-Location Dashboard** with location comparison and drill-down (FR4.13-4.26)
- **Hybrid Time Navigation** for flexible annual/monthly/daily/hourly views (FR4.27-4.31)
- **Opinionated Analytics** with contextual help for non-technical users (FR4.32-4.42)
- **Performance Index** calculation and display with color-coded tiers
- **Interactive Charts** with Chilean number formatting ($1.234.567)
- **Dashboard Export** (PDF, Excel, CSV, Image) and sharing (WhatsApp, Email)
- **Real-Time Updates** with notifications when new data is processed

### Key Philosophy

MasMeCrece dashboards are intentionally **opinionated**—10-15 fixed views with curated metrics, NO custom dashboard builders, NO SQL interfaces, NO "analyst mode." This design serves non-technical business owners who want **answers, not configuration options**.

### Target User Profile (Empathy-Driven Design)

The Chilean small business owner:
- **Thinks:** "Is my business actually growing or does it just feel busy?"
- **Feels:** Overwhelmed by spreadsheets, skeptical of complicated tools
- **Says:** "Just tell me if I'm doing well or not" / "Can you explain this like I'm not an accountant?"
- **Does:** Checks business status on phone during commute, shares screenshots via WhatsApp
- **Needs:** Traffic light indicators (green/yellow/red), one number that summarizes performance, professional reports for investors/banks

### Design Principles (from First Principles Analysis)

1. **Summary metrics FIRST, charts SECOND** - Color and icons communicate before numbers
2. **Every metric answers:** "Is this good or bad for ME?"
3. **Progressive disclosure:** Overview → drill-down on demand (2-5 minute analysis window)
4. **Data transparency:** Users can trace numbers back to source uploads
5. **Spanish-native help:** Contextual tooltips written natively, not translated

## Objectives and Scope

### In Scope

**Core Dashboards:**
- Annual dashboard with 12 monthly cards showing revenue, growth %, and performance alerts
- Monthly dashboard with daily revenue chart, product performance table, location comparison
- Multi-location dashboard with location cards, comparison view, side-by-side analysis
- Location-specific drill-down with URL state preservation
- **Conditional UI:** Hide location panel for single-location companies (avoid confusion)

**Navigation & Views:**
- Hybrid time navigation (Annual/Monthly/Daily/Hourly tabs + quick actions)
- Breadcrumb navigation with non-hierarchical jumping
- Opinionated analytics: 10-15 fixed views (no custom dashboards)
- **"vs Same Period Last Year"** as default comparison in all views
- View personalization (favorites, hide unused views, reorder)
- **Industry-specific presets:** Retail mode (daily focus), Restaurant mode (hourly focus)

**Summary Card Pattern (Every View):**
- 3 key numbers with color-coded indicators at top of every dashboard view
- "What this means" tooltip on every metric
- Data freshness indicator ("Last updated 2 hours ago, from Nov 15 upload")

**Performance Index:**
- Calculation: (Current Month Revenue / Average Monthly Revenue) × 100
- Color-coded tiers: Elite (90-100 Green), Strong (75-89 Blue), Average (50-74 Purple), Needs Improvement (0-49 Grey)
- 12-month trend sparkline

**Visualization:**
- Interactive charts with Recharts, Chilean formatting ($1.234.567), 60fps animations
- Responsive design: desktop (full-width), tablet (2-column), mobile (single column)
- **Mobile-first testing** in every story's Definition of Done

**Export & Sharing:**
- Dashboard export: PDF report, Excel data, CSV raw, PNG screenshot
- **WhatsApp sharing as first-class feature** (card + pre-formatted message)
- Email with PDF attachment
- Shareable URLs that preserve exact view state

**Real-Time Updates:**
- Notifications when new data processed
- Auto-refresh option (5/15/30 min intervals)
- "Last updated" timestamp display
- React Query cache invalidation on data updates

**Data & Caching:**
- Redis caching (1h TTL) for dashboard data
- Pre-calculated aggregates from Epic 4.5/4.6 aggregation pipeline
- **"View raw transactions" link** for data transparency (read-only list)

**Empty States & Onboarding:**
- Pre-populated demo dashboard for new users (no empty state confusion)
- Clear CTAs when data is missing

### Out of Scope

- Custom dashboard builder or drag-drop layouts
- Custom date ranges beyond presets (Today, This Week, This Month, This Quarter, This Year, Last 30/60/90 Days)
- SQL interface or raw query access
- Real-time WebSocket streaming (polling/notification-based only for MVP)
- Cross-tenant benchmarking (Epic 6)
- Sector comparisons (Epic 6)
- Percentile rankings (Epic 6)
- AI-generated insight sentences (post-MVP enhancement)
- Anomaly detection alerts (post-MVP enhancement)

## System Architecture Alignment

This epic consumes the multi-temporal aggregation data produced by Epic 4.5/4.6 and presents it through a React frontend with FastAPI backend APIs.

### Architecture Components

| Component | Technology | Responsibility |
|-----------|------------|----------------|
| **Backend API** | FastAPI | `/api/v1/analytics/` endpoints for dashboard, performance index, export |
| **Data Source** | PostgreSQL | `aggregates_daily`, `aggregates_monthly`, `aggregates_yearly` tables with RLS |
| **Cache Layer** | Redis | 1h TTL for dashboard queries, invalidated on new data processing |
| **Frontend** | React + Recharts | Visualization components with React Query for server state |
| **Export - PDF** | WeasyPrint or reportlab | Server-side PDF generation with branding |
| **Export - Excel** | openpyxl | Server-side Excel generation |
| **Export - Image** | html2canvas | Client-side screenshot generation |
| **Timezone** | pytz | America/Santiago for all date calculations |

### Data Flow

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐     ┌────────────────┐
│ User Action │────▶│ React Query  │────▶│ FastAPI     │────▶│ Redis Cache    │
│ (Dashboard) │     │ (SWR)        │     │ /analytics/ │     │ (1h TTL)       │
└─────────────┘     └──────────────┘     └─────────────┘     └────────────────┘
                                                │                    │
                                                │ cache miss         │ cache hit
                                                ▼                    │
                                         ┌─────────────┐            │
                                         │ PostgreSQL  │            │
                                         │ aggregates_*│            │
                                         │ (with RLS)  │            │
                                         └─────────────┘            │
                                                │                    │
                                                ▼                    ▼
                                         ┌──────────────────────────────┐
                                         │     Dashboard Response       │
                                         │  (summary + chart data)      │
                                         └──────────────────────────────┘
                                                │
                                                ▼
                                         ┌──────────────────────────────┐
                                         │     Recharts Render          │
                                         │  (60fps, Chilean formatting) │
                                         └──────────────────────────────┘
```

### Cache Invalidation Strategy

```
CSV Upload Complete → Celery Task → Aggregation Pipeline → Redis INVALIDATE
                                                              │
                                         ┌────────────────────┴────────────────────┐
                                         │ Keys invalidated:                       │
                                         │ - dashboard:{company_id}:annual:{year}  │
                                         │ - dashboard:{company_id}:monthly:*      │
                                         │ - performance_index:{company_id}        │
                                         └─────────────────────────────────────────┘
```

### Constraints

| Constraint | Requirement | Source |
|------------|-------------|--------|
| Dashboard load time | <2 seconds | NFR1.1 |
| API response time | <500ms p95 | NFR1.8 |
| Chart frame rate | 60fps smooth animations | UX requirement |
| RLS enforcement | Context MUST be set before any aggregate query | Security |
| Demo company access | Read-only dashboard with demo data | Business rule |
| Export rate limit | 10 exports/hour per user | Abuse prevention |
| Performance index minimum | Requires 3+ months of data | Statistical validity |
| Timezone | America/Santiago for all date calculations | Chilean market |
| Mobile responsiveness | Test on real devices in DoD | UX requirement |

### User Journey Map

| Stage | Touchpoint | User Action | Expected Emotion | Design Response |
|-------|------------|-------------|------------------|-----------------|
| Login | Dashboard redirect | Lands on dashboard | Anticipation | Strong empty state OR pre-populated demo |
| Annual Overview | 12-month grid | Scans monthly cards | Curiosity → Understanding | Color-coded alerts draw eye to issues |
| Drill Down | Monthly card click | Clicks underperforming month | Concern | Contextual tooltips explain "why" |
| Location Compare | Location panel | Compares locations | Analytical | Highlight deltas with % difference |
| Export/Share | Export button | Generates PDF for investor | Pride | Professional branded template |
| Return Visit | Favorites | Jumps to favorite view | Efficiency | Persist last view, smart defaults |

## Detailed Design

### Services and Modules

| Service/Module | Responsibility | Inputs | Outputs | Owner |
|----------------|----------------|--------|---------|-------|
| **AnalyticsService** | Core dashboard data retrieval, aggregation queries | company_id, location_id, date_range, view_type | Dashboard data with metrics | Backend |
| **PerformanceIndexService** | Calculate and store performance index scores | company_id, period | Score, tier, trend data | Backend |
| **DashboardCacheService** | Redis caching layer for dashboard queries | cache_key, data | Cached/retrieved data | Backend |
| **ExportService** | Generate PDF, Excel, CSV exports | dashboard_data, format, filters | File bytes, download URL | Backend |
| **ShareService** | Generate shareable links, WhatsApp cards | dashboard_view, filters | Share URL, WhatsApp deep link | Backend |
| **UserPreferencesService** | Store/retrieve view favorites, personalization | user_id, preferences | User settings | Backend |
| **AnnualDashboard.tsx** | 12-month grid with monthly cards | year, company_id | Annual view UI | Frontend |
| **MonthlyDashboard.tsx** | Daily chart, product table, location bars | year, month, company_id | Monthly view UI | Frontend |
| **LocationBreakdownPanel.tsx** | Location cards with comparison | company_id, locations[] | Location comparison UI | Frontend |
| **PerformanceIndexCard.tsx** | Score display with tier badge and trend | score, tier, history | Performance index UI | Frontend |
| **DashboardSummaryCard.tsx** | 3-metric summary at top of every view | metrics[], tooltips[] | Summary card UI | Frontend |
| **TimeNavigationTabs.tsx** | Annual/Monthly/Daily/Hourly tabs | current_view | Navigation UI | Frontend |
| **ChileanChart.tsx** | Recharts wrapper with Chilean formatting | data, chart_type | Formatted chart | Frontend |
| **ExportButton.tsx** | Export dropdown (PDF/Excel/CSV/Image) | dashboard_data | Export actions | Frontend |
| **ShareModal.tsx** | WhatsApp, Email, Link sharing | share_url, view_state | Share UI | Frontend |
| **InfoTooltip.tsx** | Contextual help tooltips | metric_key | Spanish help text | Frontend |

### Data Models and Contracts

**Existing Tables Used (from Epic 4):**

```sql
-- Daily aggregates (primary data source for dashboards)
aggregates_daily (
    id, company_id, location_id, date,
    total_sales, total_transactions, avg_ticket,
    total_quantity, unique_products, unique_customers,
    growth_pct, created_at
)

-- Monthly aggregates (annual dashboard source)
aggregates_monthly (
    id, company_id, location_id, year, month,
    total_sales, total_transactions, avg_ticket,
    total_quantity, unique_products, unique_customers,
    growth_pct, yoy_growth_pct, created_at
)

-- Yearly aggregates (summary metrics)
aggregates_yearly (
    id, company_id, location_id, year,
    total_sales, total_transactions, avg_ticket,
    total_quantity, unique_products, unique_customers,
    created_at
)
```

**New Tables for Epic 5:**

```sql
-- Performance scores (calculated nightly)
CREATE TABLE performance_scores (
    id SERIAL PRIMARY KEY,
    company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    location_id INTEGER REFERENCES locations(id) ON DELETE CASCADE, -- NULL = company-wide
    period_date DATE NOT NULL,
    score DECIMAL(5, 2) NOT NULL, -- 0-100+
    tier VARCHAR(20) NOT NULL CHECK (tier IN ('elite', 'strong', 'average', 'needs_improvement')),
    baseline_avg DECIMAL(15, 2) NOT NULL, -- Average used for calculation
    current_revenue DECIMAL(15, 2) NOT NULL,
    created_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(company_id, location_id, period_date)
);

-- RLS policy
ALTER TABLE performance_scores ENABLE ROW LEVEL SECURITY;
CREATE POLICY tenant_isolation_policy ON performance_scores
    USING (company_id = current_setting('app.current_tenant', TRUE)::INTEGER);

-- Index for performance
CREATE INDEX idx_performance_scores_company_date
    ON performance_scores(company_id, period_date DESC);

-- User dashboard preferences
CREATE TABLE user_dashboard_preferences (
    id SERIAL PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    favorite_views JSONB DEFAULT '[]'::jsonb, -- ["annual", "monthly", "locations"]
    hidden_views JSONB DEFAULT '[]'::jsonb,
    view_order JSONB DEFAULT '[]'::jsonb,
    default_view VARCHAR(50) DEFAULT 'annual',
    auto_refresh_interval INTEGER DEFAULT 0, -- 0 = disabled, else minutes
    last_viewed_company_id INTEGER,
    last_viewed_location_id INTEGER,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(user_id)
);

-- Dashboard export history (for rate limiting)
CREATE TABLE dashboard_exports (
    id SERIAL PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    export_type VARCHAR(20) NOT NULL CHECK (export_type IN ('pdf', 'excel', 'csv', 'image')),
    view_type VARCHAR(50) NOT NULL,
    filters JSONB, -- {year, month, location_id, etc.}
    file_size_bytes INTEGER,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Index for rate limiting check
CREATE INDEX idx_dashboard_exports_user_time
    ON dashboard_exports(user_id, created_at DESC);
```

**Pydantic Schemas:**

```python
# Dashboard Response Schemas
class DashboardSummaryMetric(BaseModel):
    key: str  # "total_revenue", "growth_pct", "avg_ticket"
    value: Decimal
    formatted: str  # "$1.234.567"
    change_pct: Optional[Decimal]
    change_direction: Optional[str]  # "up", "down", "flat"
    alert_level: str  # "success", "warning", "critical", "neutral"
    tooltip_key: str  # For i18n lookup

class MonthlyCardData(BaseModel):
    month: int  # 1-12
    month_name: str  # "Enero", "Febrero"
    revenue: Decimal
    revenue_formatted: str
    growth_pct: Decimal
    growth_direction: str
    alert_level: str
    has_data: bool

class AnnualDashboardResponse(BaseModel):
    company_id: int
    company_name: str
    year: int
    summary: List[DashboardSummaryMetric]  # 3 key metrics
    months: List[MonthlyCardData]  # 12 months
    locations: Optional[List[LocationSummary]]  # Only if multi-location
    performance_index: Optional[PerformanceIndexData]
    last_updated: datetime
    data_source: str  # "Upload from Nov 15, 2025"

class DailyDataPoint(BaseModel):
    date: date
    revenue: Decimal
    transactions: int
    avg_ticket: Decimal
    vs_prev_day_pct: Decimal

class ProductPerformance(BaseModel):
    product_id: str
    product_name: str
    quantity_sold: int
    revenue: Decimal
    revenue_pct: Decimal  # % of total
    rank: int

class MonthlyDashboardResponse(BaseModel):
    company_id: int
    year: int
    month: int
    month_name: str
    summary: List[DashboardSummaryMetric]
    daily_data: List[DailyDataPoint]  # 28-31 days
    top_products: List[ProductPerformance]  # Top 10
    location_comparison: Optional[List[LocationMonthlyData]]
    vs_last_year: Optional[MonthlyComparison]
    last_updated: datetime

class PerformanceIndexData(BaseModel):
    score: Decimal
    tier: str  # "elite", "strong", "average", "needs_improvement"
    tier_color: str  # "#22c55e", "#3b82f6", "#a855f7", "#6b7280"
    trend: str  # "up", "down", "flat"
    change_vs_last_month: Decimal
    history: List[PerformanceIndexPoint]  # 12 months
    baseline_months: int  # How many months in baseline
    sufficient_data: bool  # False if < 3 months

class LocationSummary(BaseModel):
    location_id: int
    name: str
    revenue: Decimal
    revenue_formatted: str
    growth_pct: Decimal
    rank: int
    is_primary: bool
```

### APIs and Interfaces

**Analytics Endpoints:**

```
GET /api/v1/analytics/dashboard
    Query: company_id, year, view (annual|monthly|daily), month?, location_id?
    Response: AnnualDashboardResponse | MonthlyDashboardResponse | DailyDashboardResponse
    Cache: Redis 1h TTL, key: dashboard:{company_id}:{view}:{year}:{month}:{location_id}
    RLS: Required
    Rate Limit: 100/min per user

GET /api/v1/analytics/performance-index
    Query: company_id, location_id?
    Response: PerformanceIndexData
    Cache: Redis 1h TTL
    RLS: Required

GET /api/v1/analytics/locations/{company_id}/comparison
    Query: year, month?, location_ids[]
    Response: LocationComparisonResponse
    RLS: Required

GET /api/v1/analytics/products/{company_id}/top
    Query: year, month?, location_id?, limit (default 10)
    Response: List[ProductPerformance]
    RLS: Required

POST /api/v1/analytics/export
    Body: {company_id, format: "pdf"|"excel"|"csv"|"image", view, filters}
    Response: {task_id, status} or {download_url} (small exports)
    Rate Limit: 10/hour per user
    RLS: Required
    RBAC: Analyst, Manager, Owner (not Viewer)

GET /api/v1/analytics/export/{task_id}/status
    Response: {status, progress, download_url?}

GET /api/v1/analytics/export/{task_id}/download
    Response: File stream (PDF/Excel/CSV)
    Expiry: 1 hour after generation

POST /api/v1/analytics/share
    Body: {company_id, view, filters, channel: "whatsapp"|"email"|"link"}
    Response: {share_url, whatsapp_deeplink?, email_body?}
    RLS: Required
```

**User Preferences Endpoints:**

```
GET /api/v1/users/preferences/dashboard
    Response: UserDashboardPreferences

PUT /api/v1/users/preferences/dashboard
    Body: {favorite_views?, hidden_views?, view_order?, default_view?, auto_refresh_interval?}
    Response: Updated preferences

POST /api/v1/users/preferences/dashboard/favorite
    Body: {view: "annual"|"monthly"|...}
    Response: Updated favorite_views[]

DELETE /api/v1/users/preferences/dashboard/favorite/{view}
    Response: Updated favorite_views[]
```

### Workflows and Sequencing

**Dashboard Load Sequence:**

```
1. User navigates to /dashboard
2. Frontend checks user preferences for default_view
3. React Query fetches GET /api/v1/analytics/dashboard?view={default}
4. Backend:
   a. Check Redis cache for key
   b. If miss: Query aggregates_* tables with RLS
   c. Calculate summary metrics, alert levels
   d. Store in Redis (1h TTL)
   e. Return response
5. Frontend renders:
   a. Summary card (3 metrics) - immediate
   b. Monthly cards grid - with skeleton loading
   c. Location panel (if multi-location)
   d. Performance index card
6. Charts render with Recharts (60fps target)
```

**Performance Index Calculation (Nightly Celery Task):**

```
1. Celery Beat triggers at 3 AM Chile time (America/Santiago)
2. For each company with 3+ months of data:
   a. Calculate baseline: AVG(last 12 months revenue) or all available
   b. Get current month revenue from aggregates_monthly
   c. Score = (current_revenue / baseline_avg) * 100
   d. Tier assignment:
      - score >= 90: "elite"
      - score >= 75: "strong"
      - score >= 50: "average"
      - score < 50: "needs_improvement"
   e. Insert/update performance_scores table
3. Invalidate Redis cache for performance_index:{company_id}
4. Log completion with company count
```

**Export Flow (PDF Example):**

```
1. User clicks Export → PDF
2. Frontend: POST /api/v1/analytics/export {format: "pdf", view: "annual", ...}
3. Backend:
   a. Check rate limit (10/hour)
   b. If small dataset: generate inline, return download_url
   c. If large: queue Celery task, return task_id
4. Celery task (if async):
   a. Fetch dashboard data
   b. Generate PDF with WeasyPrint/reportlab
   c. Apply MasMeCrece branding (logo, colors, footer)
   d. Store in temp location (1h expiry)
   e. Update task status
5. Frontend polls status or receives download_url
6. User downloads file
7. Log export in dashboard_exports table
```

**WhatsApp Share Flow:**

```
1. User clicks Share → WhatsApp
2. Frontend: POST /api/v1/analytics/share {channel: "whatsapp", view, filters}
3. Backend:
   a. Generate shareable URL with encoded state
   b. Create WhatsApp deep link:
      whatsapp://send?text={encoded_message}
   c. Message template (Spanish):
      "📊 Resumen {month} {year} - {company_name}
       💰 Ventas: $1.234.567
       📈 Crecimiento: +12.5%
       🔗 Ver más: {share_url}"
4. Frontend opens WhatsApp deep link
5. User sends to contact/group
```

### Service Blueprint

```
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                              SERVICE BLUEPRINT: DASHBOARD                            │
├─────────────────────────────────────────────────────────────────────────────────────┤
│ CUSTOMER ACTIONS (User sees/does)                                                   │
│ Login → View Dashboard → Click Month → Compare Locations → Export PDF → Share       │
├─────────────────────────────────────────────────────────────────────────────────────┤
│ LINE OF VISIBILITY ════════════════════════════════════════════════════════════════ │
├─────────────────────────────────────────────────────────────────────────────────────┤
│ FRONTSTAGE (User-visible responses)                                                 │
│ • Summary Card renders (3 metrics)     │ • PDF download starts                      │
│ • Monthly cards animate in             │ • WhatsApp opens with pre-filled message   │
│ • Charts draw with smooth transitions  │ • "Last updated" timestamp shows           │
│ • Skeleton loaders during fetch        │ • Toast: "New data available"              │
├─────────────────────────────────────────────────────────────────────────────────────┤
│ LINE OF INTERNAL INTERACTION ═══════════════════════════════════════════════════════│
├─────────────────────────────────────────────────────────────────────────────────────┤
│ BACKSTAGE (API/Services - not visible)                                              │
│ • AnalyticsService.get_dashboard()     │ • ExportService.generate_pdf()             │
│ • DashboardCacheService.get/set()      │ • ShareService.create_whatsapp_link()      │
│ • PerformanceIndexService.calculate()  │ • Rate limit check (10/hour)               │
│ • RLS context injection                │ • Celery task queue for large exports      │
├─────────────────────────────────────────────────────────────────────────────────────┤
│ LINE OF INTERNAL SUPPORT ═══════════════════════════════════════════════════════════│
├─────────────────────────────────────────────────────────────────────────────────────┤
│ SUPPORT PROCESSES (Infrastructure)                                                  │
│ • Redis cache (1h TTL)                 │ • Celery Beat (nightly tasks)              │
│ • PostgreSQL aggregates_* tables       │ • S3/temp file storage                     │
│ • RLS policies enforced at DB level    │ • Prometheus metrics                       │
└─────────────────────────────────────────────────────────────────────────────────────┘
```

### Security Requirements (from Red Team Analysis)

**CRITICAL: All analytics endpoints MUST verify company membership:**

```python
# MANDATORY pattern for ALL analytics endpoints
async def verify_company_access(user_id: UUID, company_id: int, db: AsyncSession):
    """Verify user has ANY role in company before returning data."""
    user_company = await db.execute(
        select(UserCompany)
        .where(UserCompany.user_id == user_id)
        .where(UserCompany.company_id == company_id)
    )
    if not user_company.scalar_one_or_none():
        raise HTTPException(403, "No access to this company")

# Cache key pattern MUST include company_id (tenant isolation)
CACHE_KEY = "dashboard:{company_id}:{view}:{year}:{month}:{location_id}"
# NEVER: "dashboard:{view}:{year}" (missing company isolation!)
```

**Security Checklist:**
- [ ] IDOR protection: Verify user→company membership on ALL endpoints
- [ ] Cache isolation: Include `company_id` in ALL cache keys
- [ ] Rate limiting: Per-user AND per-IP for export endpoints
- [ ] Share tokens: UUID v4 (not sequential) to prevent enumeration
- [ ] XSS protection: Sanitize all user-provided data (product names from CSV)

### Performance Optimization Patterns

**Cache Warmup on Login:**
```python
# After successful login, warm cache for user's companies
async def warm_dashboard_cache(user_id: UUID):
    companies = await get_user_companies(user_id)
    for company in companies:
        # Async task to pre-populate cache
        warm_company_dashboard.delay(company.id, current_year())
```

**Prefetch Pattern (React Query):**
```typescript
// Prefetch likely next view when annual loads
const { data: annualData } = useQuery(['dashboard', 'annual', year]);

useEffect(() => {
  if (annualData) {
    const currentMonth = new Date().getMonth() + 1;
    queryClient.prefetchQuery(['dashboard', 'monthly', year, currentMonth]);
  }
}, [annualData]);
```

**Above-the-Fold Priority:**
- Render summary card + first 4 monthly cards immediately
- Lazy load remaining 8 cards and location panel
- Charts load after cards are visible

### Technical Risk Matrix

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Slow dashboard (>2s) | HIGH | HIGH | Pre-calculated aggregates, Redis caching, performance budget in CI |
| Cache miss on first load | HIGH | MEDIUM | Cache warmup on login for user's companies |
| N+1 queries | HIGH | MEDIUM | Eager loading with `joinedload()`, batch queries |
| Chart >1000 points | MEDIUM | MEDIUM | Limit to 500 points max, downsample algorithm |
| Redis failure | LOW | MEDIUM | Graceful fallback to DB (cache-aside pattern) |
| Timezone bugs | HIGH | MEDIUM | America/Santiago everywhere, comprehensive TZ tests |
| Mobile layout broken | MEDIUM | HIGH | Mobile-first CSS, real device testing in DoD |
| Nightly task fails | MEDIUM | MEDIUM | Alerting on failure, retry logic, dead letter queue |

---

## UI Mockups

### Mockup 1: Annual Dashboard (Desktop)

```
┌──────────────────────────────────────────────────────────────────────────────────────┐
│  🏠 MasMeCrece    Mi Panadería Central    [▼ 2025]    [Exportar ▼]  [Compartir]  👤  │
├──────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                      │
│  ┌─────────────────────────────────────────────────────────────────────────────────┐ │
│  │  📊 RESUMEN ANUAL 2025                          Actualizado hace 2 horas ⟳     │ │
│  │  ─────────────────────────────────────────────────────────────────────────────  │ │
│  │                                                                                 │ │
│  │   💰 Ventas Totales        📈 Crecimiento           🎫 Ticket Promedio         │ │
│  │   $45.678.900              +12,5% ↑                 $18.450                     │ │
│  │   ✅ vs año anterior       ✅ sobre objetivo         ⚠️ -3% vs mes anterior     │ │
│  │       ℹ️                       ℹ️                        ℹ️                      │ │
│  └─────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                      │
│  ┌─────────────────────────────────────────────────────────────────────────────────┐ │
│  │  📅 RENDIMIENTO MENSUAL                                                        │ │
│  │  ─────────────────────────────────────────────────────────────────────────────  │ │
│  │                                                                                 │ │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐                        │ │
│  │  │  ENERO   │  │ FEBRERO  │  │  MARZO   │  │  ABRIL   │                        │ │
│  │  │          │  │          │  │          │  │          │                        │ │
│  │  │$3.456.789│  │$3.789.012│  │$4.012.345│  │$3.890.123│                        │ │
│  │  │  +8,2% ↑ │  │  +9,6% ↑ │  │  +5,9% ↑ │  │  -3,0% ↓ │                        │ │
│  │  │    ✅    │  │    ✅    │  │    ✅    │  │    ⚠️    │                        │ │
│  │  └──────────┘  └──────────┘  └──────────┘  └──────────┘                        │ │
│  │                                                                                 │ │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐                        │ │
│  │  │   MAYO   │  │  JUNIO   │  │  JULIO   │  │  AGOSTO  │                        │ │
│  │  │          │  │          │  │          │  │          │                        │ │
│  │  │$4.234.567│  │$4.567.890│  │$4.890.123│  │$4.123.456│                        │ │
│  │  │  +8,8% ↑ │  │  +7,9% ↑ │  │  +7,1% ↑ │  │ -15,7% ↓ │                        │ │
│  │  │    ✅    │  │    ✅    │  │    ✅    │  │    ❌    │                        │ │
│  │  └──────────┘  └──────────┘  └──────────┘  └──────────┘                        │ │
│  │                                                                                 │ │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────────┐                │ │
│  │  │SEPTIEMBRE│  │ OCTUBRE  │  │ NOVIEMBRE│  │    DICIEMBRE     │                │ │
│  │  │          │  │          │  │          │  │   ══════════     │                │ │
│  │  │$4.345.678│  │$4.678.901│  │$4.890.234│  │   $5.123.456     │                │ │
│  │  │  +5,4% ↑ │  │  +7,7% ↑ │  │  +4,5% ↑ │  │    +4,8% ↑       │                │ │
│  │  │    ✅    │  │    ✅    │  │    ✅    │  │      ✅          │                │ │
│  │  └──────────┘  └──────────┘  └──────────┘  └──────────────────┘                │ │
│  │                                              ↑ Mes actual                       │ │
│  └─────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                      │
│  ┌────────────────────────────┐  ┌────────────────────────────────────────────────┐ │
│  │  🎯 ÍNDICE DE RENDIMIENTO  │  │  📍 MIS LOCALES (2)                            │ │
│  │  ────────────────────────  │  │  ───────────────────────────────────────────── │ │
│  │                            │  │                                                │ │
│  │        ╔═══════╗           │  │  ┌─────────────────┐  ┌─────────────────┐     │ │
│  │        ║  85   ║           │  │  │ 🏪 Casa Matriz  │  │ 🏪 Sucursal     │     │ │
│  │        ║ FUERTE║           │  │  │    #1           │  │    Las Condes   │     │ │
│  │        ╚═══════╝           │  │  │                 │  │    #2           │     │ │
│  │     ↑ +5 vs mes anterior   │  │  │ $28.456.789     │  │ $17.222.111     │     │ │
│  │                            │  │  │ +14,2% ↑  ✅    │  │ +9,8% ↑   ✅    │     │ │
│  │  ▁▂▃▄▅▆▇█▇▆▅▄ (12 meses)   │  │  └─────────────────┘  └─────────────────┘     │ │
│  │                            │  │                                                │ │
│  │  Elite(90+) Fuerte(75-89)  │  │  [Comparar Locales]                           │ │
│  │  Promedio(50-74) Mejorar   │  │                                                │ │
│  └────────────────────────────┘  └────────────────────────────────────────────────┘ │
│                                                                                      │
│  Datos de: Carga del 15 Nov, 2025  •  [Ver transacciones →]                         │
└──────────────────────────────────────────────────────────────────────────────────────┘
```

### Mockup 2: Monthly Dashboard (Desktop)

```
┌──────────────────────────────────────────────────────────────────────────────────────┐
│  🏠 MasMeCrece    Mi Panadería > 2025 > Diciembre    [◀ Nov] [Ene ▶]  [Exportar ▼]  │
├──────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                      │
│  ┌─────────────────────────────────────────────────────────────────────────────────┐ │
│  │  📊 RESUMEN DICIEMBRE 2025                      Actualizado hace 30 min ⟳      │ │
│  │  ─────────────────────────────────────────────────────────────────────────────  │ │
│  │                                                                                 │ │
│  │   💰 Ventas del Mes        📈 vs Dic 2024          🎫 Ticket Promedio          │ │
│  │   $5.123.456               +18,2% ↑                $19.200                      │ │
│  │   ✅ récord del año        ✅ mejor que 2024        ✅ +4% vs Nov               │ │
│  └─────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                      │
│  ┌─────────────────────────────────────────────────────────────────────────────────┐ │
│  │  📈 VENTAS DIARIAS                                                             │ │
│  │  ─────────────────────────────────────────────────────────────────────────────  │ │
│  │                                                                                 │ │
│  │   $250K ┤                                                          ╭──╮        │ │
│  │         │                                              ╭──╮       ╱    ╲       │ │
│  │   $200K ┤                              ╭──╮    ╭──╮   ╱    ╲     ╱      ●      │ │
│  │         │              ╭──╮    ╭──╮   ╱    ╲  ╱    ╲ ╱                         │ │
│  │   $150K ┤     ╭──╮    ╱    ╲  ╱    ╲ ╱      ╲╱                                 │ │
│  │         │    ╱    ╲  ╱      ╲╱                                                 │ │
│  │   $100K ┤   ╱      ╲╱                                                          │ │
│  │         │  ╱                                                                   │ │
│  │    $50K ┤ ╱                                                                    │ │
│  │         └──────────────────────────────────────────────────────────────────    │ │
│  │           1   3   5   7   9  11  13  15  17  19  21  23  25  27  29  31        │ │
│  │                                                                                 │ │
│  │   📍 Mejor día: Sábado 21 ($248.500)   📍 Peor día: Lunes 2 ($89.200)          │ │
│  └─────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                      │
│  ┌──────────────────────────────────────┐  ┌──────────────────────────────────────┐ │
│  │  🏆 TOP 10 PRODUCTOS                 │  │  📍 COMPARACIÓN LOCALES              │ │
│  │  ──────────────────────────────────  │  │  ────────────────────────────────── │ │
│  │                                      │  │                                      │ │
│  │  #  Producto         Cantidad Venta  │  │  Casa Matriz      ████████████ 62%  │ │
│  │  ─────────────────────────────────   │  │  $3.176.543       +16,4% ↑           │ │
│  │  1  Pan francés      12.456  $1.2M   │  │                                      │ │
│  │  2  Empanadas         8.234  $890K   │  │  Sucursal LC      ████████     38%   │ │
│  │  3  Torta chocolate   1.234  $567K   │  │  $1.946.913       +21,3% ↑           │ │
│  │  4  Croissants        3.456  $345K   │  │                                      │ │
│  │  5  Pan integral      5.678  $289K   │  │  Delta: $1.229.630 (63% más)        │ │
│  │  ... [Ver todos →]                   │  │                                      │ │
│  └──────────────────────────────────────┘  └──────────────────────────────────────┘ │
│                                                                                      │
│  [← Volver a Vista Anual]    [Ver desglose por hora →]                              │
└──────────────────────────────────────────────────────────────────────────────────────┘
```

### Mockup 3: Mobile Dashboard (Annual View)

```
┌────────────────────────────┐
│  ☰  MasMeCrece      👤     │
├────────────────────────────┤
│                            │
│  Mi Panadería Central      │
│  ▼ 2025                    │
│                            │
│ ┌────────────────────────┐ │
│ │ 📊 RESUMEN ANUAL       │ │
│ │ ──────────────────────  │ │
│ │                        │ │
│ │  💰 Ventas Totales     │ │
│ │  $45.678.900           │ │
│ │  +12,5% ↑ ✅            │ │
│ │                        │ │
│ │  🎫 Ticket Promedio    │ │
│ │  $18.450               │ │
│ │  -3% ↓ ⚠️              │ │
│ │                        │ │
│ │  🎯 Índice: 85 FUERTE  │ │
│ └────────────────────────┘ │
│                            │
│  📅 POR MES               │
│ ┌──────────┬──────────┐   │
│ │  ENERO   │ FEBRERO  │   │
│ │ $3.456K  │ $3.789K  │   │
│ │ +8,2% ✅ │ +9,6% ✅ │   │
│ ├──────────┼──────────┤   │
│ │  MARZO   │  ABRIL   │   │
│ │ $4.012K  │ $3.890K  │   │
│ │ +5,9% ✅ │ -3,0% ⚠️ │   │
│ ├──────────┼──────────┤   │
│ │   MAYO   │  JUNIO   │   │
│ │ $4.234K  │ $4.567K  │   │
│ │ +8,8% ✅ │ +7,9% ✅ │   │
│ ├──────────┼──────────┤   │
│ │  JULIO   │ AGOSTO   │   │
│ │ $4.890K  │ $4.123K  │   │
│ │ +7,1% ✅ │-15,7% ❌ │   │
│ └──────────┴──────────┘   │
│         ↓ Ver más         │
│                            │
│ ┌────────────────────────┐ │
│ │ 📍 LOCALES             │ │
│ │ ──────────────────────  │ │
│ │ Casa Matriz    #1      │ │
│ │ $28.4M  +14,2% ✅      │ │
│ │                        │ │
│ │ Sucursal LC    #2      │ │
│ │ $17.2M   +9,8% ✅      │ │
│ └────────────────────────┘ │
│                            │
│ ┌────────────────────────┐ │
│ │  [📤 Exportar PDF]     │ │
│ │  [📱 Compartir]        │ │
│ └────────────────────────┘ │
│                            │
│ Actualizado: hace 2 horas  │
└────────────────────────────┘
```

### Mockup 4: Performance Index Card (Detail)

```
┌────────────────────────────────────────────────────────────┐
│  🎯 ÍNDICE DE RENDIMIENTO                                  │
│  ──────────────────────────────────────────────────────── │
│                                                            │
│                    ╔═══════════════════╗                   │
│                    ║                   ║                   │
│                    ║        85         ║                   │
│                    ║                   ║                   │
│                    ║      FUERTE       ║                   │
│                    ║    ████████████   ║                   │
│                    ╚═══════════════════╝                   │
│                                                            │
│              ↑ +5 puntos vs mes anterior                   │
│                                                            │
│  ┌────────────────────────────────────────────────────┐   │
│  │  Tendencia 12 meses:                               │   │
│  │                                                    │   │
│  │  100 ┤                                             │   │
│  │   90 ┤              ████                           │   │
│  │   80 ┤         ████      ████████████████████      │   │
│  │   70 ┤    ████                                     │   │
│  │   60 ┤████                                         │   │
│  │      └────────────────────────────────────────     │   │
│  │       E  F  M  A  M  J  J  A  S  O  N  D           │   │
│  └────────────────────────────────────────────────────┘   │
│                                                            │
│  ┌────────────────────────────────────────────────────┐   │
│  │  ℹ️ ¿Qué significa este número?                    │   │
│  │                                                    │   │
│  │  Tu índice compara tus ventas actuales con tu     │   │
│  │  promedio histórico. Un 85 significa que estás    │   │
│  │  vendiendo un 85% de tu capacidad típica.         │   │
│  │                                                    │   │
│  │  🟢 Elite (90-100): Rendimiento excepcional       │   │
│  │  🔵 Fuerte (75-89): Por encima del promedio       │   │
│  │  🟣 Promedio (50-74): Rendimiento normal          │   │
│  │  ⚫ Mejorar (0-49): Por debajo del promedio       │   │
│  └────────────────────────────────────────────────────┘   │
│                                                            │
│  Basado en: 12 meses de datos                              │
└────────────────────────────────────────────────────────────┘
```

### Mockup 5: Export/Share Modal

```
┌────────────────────────────────────────────────────────────┐
│                                                      [✕]   │
│  📤 EXPORTAR DASHBOARD                                     │
│  ──────────────────────────────────────────────────────── │
│                                                            │
│  Selecciona el formato:                                    │
│                                                            │
│  ┌────────────────────────────────────────────────────┐   │
│  │  📄 PDF                                            │   │
│  │  Reporte profesional con gráficos y métricas      │   │
│  │  Ideal para: Inversionistas, banco, socios        │   │
│  └────────────────────────────────────────────────────┘   │
│                                                            │
│  ┌────────────────────────────────────────────────────┐   │
│  │  📊 Excel (.xlsx)                                  │   │
│  │  Datos en hojas de cálculo editables              │   │
│  │  Ideal para: Análisis adicional, contador         │   │
│  └────────────────────────────────────────────────────┘   │
│                                                            │
│  ┌────────────────────────────────────────────────────┐   │
│  │  📝 CSV                                            │   │
│  │  Datos crudos separados por coma                  │   │
│  │  Ideal para: Importar a otros sistemas            │   │
│  └────────────────────────────────────────────────────┘   │
│                                                            │
│  ┌────────────────────────────────────────────────────┐   │
│  │  🖼️ Imagen (PNG)                                   │   │
│  │  Captura de pantalla del dashboard                │   │
│  │  Ideal para: Presentaciones, redes sociales       │   │
│  └────────────────────────────────────────────────────┘   │
│                                                            │
│  ─────────────────────────────────────────────────────────│
│                                                            │
│  📱 COMPARTIR                                              │
│                                                            │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐                 │
│  │    📱    │  │    ✉️    │  │    🔗    │                 │
│  │ WhatsApp │  │  Email   │  │  Copiar  │                 │
│  │          │  │          │  │  Enlace  │                 │
│  └──────────┘  └──────────┘  └──────────┘                 │
│                                                            │
│  Vista a compartir: Anual 2025 - Mi Panadería Central     │
│                                                            │
└────────────────────────────────────────────────────────────┘
```

### Mockup 6: Empty State (No Data)

```
┌──────────────────────────────────────────────────────────────────────────────────────┐
│  🏠 MasMeCrece    Mi Panadería Central    [▼ 2025]                              👤  │
├──────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                      │
│                                                                                      │
│                                                                                      │
│                          ┌────────────────────────────┐                              │
│                          │                            │                              │
│                          │         📊                 │                              │
│                          │                            │                              │
│                          │   ¡Bienvenido a tu         │                              │
│                          │   Dashboard!               │                              │
│                          │                            │                              │
│                          │   Aún no tienes datos      │                              │
│                          │   para mostrar.            │                              │
│                          │                            │                              │
│                          │   ─────────────────────    │                              │
│                          │                            │                              │
│                          │   Para comenzar:           │                              │
│                          │                            │                              │
│                          │   1️⃣ Exporta tus ventas    │                              │
│                          │      desde tu sistema POS  │                              │
│                          │                            │                              │
│                          │   2️⃣ Sube el archivo CSV   │                              │
│                          │                            │                              │
│                          │   3️⃣ ¡Listo! Verás tus     │                              │
│                          │      métricas aquí         │                              │
│                          │                            │                              │
│                          │   ┌────────────────────┐   │                              │
│                          │   │  📤 Subir Datos    │   │                              │
│                          │   └────────────────────┘   │                              │
│                          │                            │                              │
│                          │   ─────────────────────    │                              │
│                          │                            │                              │
│                          │   💡 ¿Quieres ver un       │                              │
│                          │   ejemplo primero?         │                              │
│                          │                            │                              │
│                          │   [Ver Dashboard Demo →]   │                              │
│                          │                            │                              │
│                          └────────────────────────────┘                              │
│                                                                                      │
│                                                                                      │
└──────────────────────────────────────────────────────────────────────────────────────┘
```

### Mockup 7: WhatsApp Share Preview

```
┌─────────────────────────────────────────┐
│                                         │
│  WhatsApp Message Preview:              │
│                                         │
│  ┌───────────────────────────────────┐  │
│  │                                   │  │
│  │  📊 Resumen Diciembre 2025        │  │
│  │  Mi Panadería Central             │  │
│  │                                   │  │
│  │  ─────────────────────────────    │  │
│  │                                   │  │
│  │  💰 Ventas: $5.123.456            │  │
│  │  📈 Crecimiento: +18,2%           │  │
│  │  🎫 Ticket Promedio: $19.200      │  │
│  │  🎯 Índice: 85 (Fuerte)           │  │
│  │                                   │  │
│  │  🔗 Ver más detalles:             │  │
│  │  masmecrece.cl/d/abc123           │  │
│  │                                   │  │
│  │  ─────────────────────────────    │  │
│  │  Generado con MasMeCrece          │  │
│  │                                   │  │
│  └───────────────────────────────────┘  │
│                                         │
│  [Enviar por WhatsApp]  [Cancelar]      │
│                                         │
└─────────────────────────────────────────┘
```

---

## 5. Non-Functional Requirements

### 5.1 Performance Requirements

| ID | Requirement | Target | Measurement Method |
|----|----|----|----|
| NFR5.1 | Dashboard initial load | <2 seconds | Lighthouse Performance Score ≥90 |
| NFR5.2 | Chart render (60fps) | <16ms frame time | Chrome DevTools Performance |
| NFR5.3 | API response (p95) | <500ms | Prometheus histogram |
| NFR5.4 | Cache hit ratio | >80% | Redis INFO stats |
| NFR5.5 | Time to Interactive | <3 seconds | Lighthouse TTI |
| NFR5.6 | First Contentful Paint | <1.5 seconds | Lighthouse FCP |
| NFR5.7 | Data fetch (annual) | <800ms | API response time |
| NFR5.8 | Data fetch (monthly) | <600ms | API response time |

**Implementation Strategies:**
- **Above-the-fold priority**: Render summary cards before charts complete
- **Skeleton screens**: Show loading state with proper dimensions
- **Prefetch on hover**: Load monthly data when user hovers month card
- **Cache warmup**: Pre-populate cache on login for user's companies

### 5.2 Scalability Requirements

| Scenario | Target Capacity | Strategy |
|----------|-----------------|----------|
| Concurrent dashboard users | 500 | Redis caching, read replicas |
| Companies per instance | 10,000 | Sharded by company_id |
| Data points per chart | 365 (daily for year) | Client-side virtualization |
| Export file size | Up to 50MB | Streaming response, chunked download |

### 5.3 Security Requirements

| ID | Requirement | Implementation |
|----|-------------|----------------|
| SEC5.1 | IDOR Protection | Verify company membership on every request |
| SEC5.2 | Rate limiting | 100 requests/minute per user for analytics |
| SEC5.3 | Data isolation | PostgreSQL RLS policies |
| SEC5.4 | Export audit | Log all export operations |
| SEC5.5 | Share link security | Signed URLs with 24h expiration |
| SEC5.6 | Input validation | Sanitize year/month parameters |

**Critical Security Pattern:**
```python
# MUST be applied to ALL analytics endpoints
@router.get("/analytics/{company_id}/dashboard")
async def get_dashboard(
    company_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # SECURITY: Always verify access before returning data
    await verify_company_access(user.id, company_id, db)
    # ... rest of endpoint
```

### 5.4 Usability Requirements

| ID | Requirement | Acceptance Criteria |
|----|-------------|---------------------|
| USA5.1 | Mobile responsiveness | Usable on 320px width |
| USA5.2 | Touch targets | Minimum 44x44px |
| USA5.3 | Color accessibility | WCAG 2.1 AA contrast |
| USA5.4 | Screen reader support | Proper ARIA labels |
| USA5.5 | Spanish-only | All UI text in Chilean Spanish |
| USA5.6 | Number formatting | Chilean format ($1.234.567) |
| USA5.7 | Date formatting | DD/MM/YYYY |
| USA5.8 | Offline indicator | Show when cached data displayed |

### 5.5 Reliability Requirements

| ID | Requirement | Target | Strategy |
|----|-------------|--------|----------|
| REL5.1 | Dashboard availability | 99.5% | Graceful degradation |
| REL5.2 | Data freshness indicator | Always visible | Show "Actualizado hace X" |
| REL5.3 | Error recovery | Auto-retry 3x | React Query retry config |
| REL5.4 | Stale data handling | Show cached with warning | Cache-then-network |

---

## 6. Dependencies and Integrations

### 6.1 Internal Dependencies

| Dependency | Type | Required From | Status |
|------------|------|---------------|--------|
| Epic 4 - Data Upload | Data | Transactions in `in_data` | ✅ Complete |
| Epic 4.5 - Aggregation | Data | `aggregates_*` tables populated | ✅ Complete |
| Authentication | Service | JWT tokens, user context | ✅ Complete |
| Company/Location | Data | Company hierarchy established | ✅ Complete |
| gabeda_core | Library | Performance index calculation | ✅ Available |

### 6.2 External Dependencies

| Dependency | Version | Purpose | Fallback |
|------------|---------|---------|----------|
| Recharts | ^2.x | Chart rendering | None (core feature) |
| React Query | ^5.x | Data fetching/caching | SWR as alternative |
| date-fns | ^3.x | Date formatting/manipulation | Native Intl API |
| html2canvas | ^1.x | Screenshot for sharing | Server-side rendering |
| jsPDF | ^2.x | PDF export | Server-side PDF generation |
| xlsx | ^0.18.x | Excel export | CSV fallback |

### 6.3 Integration Points

```
┌─────────────────────────────────────────────────────────────────┐
│                    Integration Architecture                      │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│   Frontend (React)                                               │
│   ┌─────────────────────────────────────────────────────────┐   │
│   │  Dashboard Pages                                         │   │
│   │  ├── useAnnualDashboard() ──────┐                       │   │
│   │  ├── useMonthlyDashboard() ─────┤                       │   │
│   │  └── usePerformanceIndex() ─────┤                       │   │
│   └─────────────────────────────────│───────────────────────┘   │
│                                     │                            │
│                                     ▼                            │
│   ┌─────────────────────────────────────────────────────────┐   │
│   │  React Query Cache Layer                                 │   │
│   │  - Stale time: 5 minutes                                │   │
│   │  - Cache time: 30 minutes                               │   │
│   │  - Refetch on window focus                              │   │
│   └─────────────────────────────────│───────────────────────┘   │
│                                     │                            │
│                                     ▼                            │
│   Backend (FastAPI)                                              │
│   ┌─────────────────────────────────────────────────────────┐   │
│   │  Analytics Service                                       │   │
│   │  ├── /dashboard/annual ─────────┐                       │   │
│   │  ├── /dashboard/monthly ────────┤                       │   │
│   │  └── /performance/index ────────┤                       │   │
│   └─────────────────────────────────│───────────────────────┘   │
│                                     │                            │
│                                     ▼                            │
│   ┌─────────────────────────────────────────────────────────┐   │
│   │  Redis Cache                    │  PostgreSQL            │   │
│   │  ├── dashboard:{company}:{year} │  ├── aggregates_*     │   │
│   │  ├── performance:{company}      │  ├── performance_scores│   │
│   │  └── TTL: 1 hour               │  └── export_audit_logs │   │
│   └─────────────────────────────────────────────────────────┘   │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### 6.4 Data Flow

```
User Request → React Query Check Cache
                    │
         ┌──────────┴──────────┐
         │                     │
    Cache Hit              Cache Miss
         │                     │
         ▼                     ▼
  Return Cached         API Request
  (background refetch)        │
                              ▼
                    Redis Cache Check
                              │
                   ┌──────────┴──────────┐
                   │                     │
              Cache Hit             Cache Miss
                   │                     │
                   ▼                     ▼
             Return Cached      Query PostgreSQL
             Set header:        (aggregates_* tables)
             X-Cache: HIT              │
                                       ▼
                              Calculate Performance
                              Index (gabeda_core)
                                       │
                                       ▼
                              Store in Redis
                              (TTL: 1 hour)
                                       │
                                       ▼
                              Return Response
                              Set header:
                              X-Cache: MISS
```

---

## 7. Acceptance Criteria and Traceability

### 7.1 Story-Level Acceptance Criteria

#### Story 5.1: Annual Dashboard View
| AC | Criteria | Test Method |
|----|----------|-------------|
| AC5.1.1 | Display 12 month cards with revenue and growth % | E2E test |
| AC5.1.2 | Click month card navigates to monthly view | E2E test |
| AC5.1.3 | Summary cards show YTD totals | Unit test |
| AC5.1.4 | Performance index displays with correct tier color | Visual regression |
| AC5.1.5 | Location filter updates all data | E2E test |
| AC5.1.6 | Year selector allows previous years | E2E test |

#### Story 5.2: Monthly Dashboard View
| AC | Criteria | Test Method |
|----|----------|-------------|
| AC5.2.1 | Daily revenue chart with 30/31 data points | Unit test |
| AC5.2.2 | Top 10 products table with revenue and quantity | Unit test |
| AC5.2.3 | Comparison vs previous month shown | Unit test |
| AC5.2.4 | Breadcrumb navigation back to annual | E2E test |
| AC5.2.5 | Location comparison chart (if multiple) | Unit test |

#### Story 5.3: Performance Index
| AC | Criteria | Test Method |
|----|----------|-------------|
| AC5.3.1 | Index calculated: (Current / Avg) × 100 | Unit test |
| AC5.3.2 | Correct tier assignment (Elite/Strong/Average/Needs Improvement) | Unit test |
| AC5.3.3 | Trend arrow shows direction vs previous period | Unit test |
| AC5.3.4 | Tooltip explains calculation | Manual test |

#### Story 5.4: Export Functionality
| AC | Criteria | Test Method |
|----|----------|-------------|
| AC5.4.1 | PDF export contains all visible data | Manual test |
| AC5.4.2 | Excel export with proper Chilean formatting | Unit test |
| AC5.4.3 | Export audit logged to database | Integration test |
| AC5.4.4 | Large exports show progress indicator | E2E test |

#### Story 5.5: Share Functionality
| AC | Criteria | Test Method |
|----|----------|-------------|
| AC5.5.1 | WhatsApp share opens with pre-formatted message | Manual test (mobile) |
| AC5.5.2 | Share link expires after 24 hours | Integration test |
| AC5.5.3 | Shared view is read-only | Security test |
| AC5.5.4 | Copy link shows confirmation toast | E2E test |

### 7.2 Traceability Matrix

| PRD Requirement | Epic 5 Story | Acceptance Criteria | Test Coverage |
|-----------------|--------------|---------------------|---------------|
| FR-DASH-01 | 5.1 | AC5.1.1-AC5.1.6 | E2E + Unit |
| FR-DASH-02 | 5.2 | AC5.2.1-AC5.2.5 | E2E + Unit |
| FR-DASH-03 | 5.3 | AC5.3.1-AC5.3.4 | Unit + Manual |
| FR-EXPORT-01 | 5.4 | AC5.4.1-AC5.4.4 | Integration + Manual |
| FR-SHARE-01 | 5.5 | AC5.5.1-AC5.5.4 | Manual + Security |
| NFR-PERF-01 | All | NFR5.1-NFR5.8 | Performance test |
| NFR-SEC-01 | All | SEC5.1-SEC5.6 | Security test |

---

## 8. Risks and Mitigation

### 8.1 Technical Risks

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Chart performance on mobile | Medium | High | Use canvas-based charts, limit data points |
| Cache invalidation complexity | Medium | Medium | Event-driven invalidation on data upload |
| Large export memory usage | Low | High | Streaming exports, server-side generation |
| Third-party library changes | Low | Medium | Pin versions, have fallback options |

### 8.2 Business Risks

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Users misinterpret Performance Index | Medium | High | Clear tooltips, educational onboarding |
| WhatsApp API changes | Low | Medium | Use deep links, not API integration |
| Data accuracy concerns | Low | High | Show "Basado en datos subidos" disclaimer |

### 8.3 Security Risks

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| IDOR on dashboard endpoints | Medium | Critical | Mandatory company access check |
| Share link enumeration | Low | Medium | Signed URLs, rate limiting |
| Export data leakage | Low | High | Audit logging, access verification |

---

## 9. Test Strategy

### 9.1 Unit Tests (Frontend)

```typescript
// Example: Performance Index calculation
describe('PerformanceIndex', () => {
  it('calculates correct index from revenue and baseline', () => {
    const result = calculatePerformanceIndex(850000, 1000000);
    expect(result.score).toBe(85);
    expect(result.tier).toBe('strong');
  });

  it('assigns elite tier for scores >= 90', () => {
    const result = calculatePerformanceIndex(950000, 1000000);
    expect(result.tier).toBe('elite');
  });

  it('handles zero baseline gracefully', () => {
    const result = calculatePerformanceIndex(100000, 0);
    expect(result.score).toBe(0);
    expect(result.tier).toBe('needs_improvement');
  });
});
```

### 9.2 Unit Tests (Backend)

```python
# Example: Dashboard service
class TestDashboardService:
    async def test_get_annual_dashboard_returns_12_months(self):
        result = await dashboard_service.get_annual(company_id=1, year=2025)
        assert len(result.months) == 12
        assert all(m.month in range(1, 13) for m in result.months)

    async def test_performance_index_calculation(self):
        result = await dashboard_service.calculate_performance_index(
            current_revenue=850000,
            baseline_avg=1000000
        )
        assert result.score == 85
        assert result.tier == "strong"

    async def test_unauthorized_company_access_raises_403(self):
        with pytest.raises(HTTPException) as exc:
            await dashboard_service.get_annual(company_id=999, user_id=user.id)
        assert exc.value.status_code == 403
```

### 9.3 Integration Tests

```python
class TestDashboardAPI:
    async def test_annual_dashboard_endpoint(self, client, auth_headers):
        response = await client.get(
            "/api/v1/analytics/1/dashboard/annual?year=2025",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()["data"]
        assert "months" in data
        assert "summary" in data
        assert "performance_index" in data

    async def test_export_creates_audit_log(self, client, auth_headers, db):
        response = await client.post(
            "/api/v1/analytics/1/export",
            json={"format": "pdf", "view": "annual", "year": 2025},
            headers=auth_headers
        )
        assert response.status_code == 200

        # Verify audit log created
        audit = await db.execute(
            select(ExportAuditLog).where(ExportAuditLog.company_id == 1)
        )
        assert audit.scalar_one() is not None
```

### 9.4 E2E Tests (Playwright)

```typescript
test.describe('Dashboard', () => {
  test('annual view displays 12 month cards', async ({ page }) => {
    await page.goto('/dashboard');
    await page.waitForSelector('[data-testid="month-card"]');

    const monthCards = await page.locator('[data-testid="month-card"]').count();
    expect(monthCards).toBe(12);
  });

  test('clicking month navigates to monthly view', async ({ page }) => {
    await page.goto('/dashboard');
    await page.click('[data-testid="month-card-11"]'); // November

    await expect(page).toHaveURL(/\/dashboard\/2025\/11/);
    await expect(page.locator('h1')).toContainText('Noviembre 2025');
  });

  test('export modal opens and generates PDF', async ({ page }) => {
    await page.goto('/dashboard');
    await page.click('[data-testid="export-button"]');

    await expect(page.locator('[data-testid="export-modal"]')).toBeVisible();
    await page.click('[data-testid="export-pdf"]');

    // Wait for download
    const [download] = await Promise.all([
      page.waitForEvent('download'),
      page.click('[data-testid="confirm-export"]')
    ]);

    expect(download.suggestedFilename()).toContain('.pdf');
  });
});
```

### 9.5 Performance Tests

```typescript
// Lighthouse CI configuration
module.exports = {
  ci: {
    collect: {
      url: ['http://localhost:3000/dashboard'],
      numberOfRuns: 3,
    },
    assert: {
      assertions: {
        'categories:performance': ['error', { minScore: 0.9 }],
        'first-contentful-paint': ['error', { maxNumericValue: 1500 }],
        'interactive': ['error', { maxNumericValue: 3000 }],
      },
    },
  },
};
```

---

## 10. Implementation Checklist

### 10.1 Backend Tasks
- [ ] Create `analytics` router in FastAPI
- [ ] Implement `DashboardService` with caching
- [ ] Add `performance_scores` table migration
- [ ] Implement `ExportService` for PDF/Excel/CSV
- [ ] Add `export_audit_logs` table migration
- [ ] Create share link generation with signed URLs
- [ ] Add cache invalidation on data upload
- [ ] Implement rate limiting for analytics endpoints

### 10.2 Frontend Tasks
- [ ] Create `DashboardLayout` component
- [ ] Implement `AnnualDashboard` page
- [ ] Implement `MonthlyDashboard` page
- [ ] Create `PerformanceIndexCard` component
- [ ] Create `RevenueChart` with Recharts
- [ ] Create `TopProductsTable` component
- [ ] Implement `ExportModal` with format options
- [ ] Implement `ShareModal` with WhatsApp integration
- [ ] Add skeleton loading states
- [ ] Implement empty state for no data
- [ ] Add responsive styles for mobile

### 10.3 Testing Tasks
- [ ] Unit tests for Performance Index calculation
- [ ] Unit tests for Chilean number formatting
- [ ] Integration tests for dashboard endpoints
- [ ] E2E tests for navigation flow
- [ ] E2E tests for export functionality
- [ ] Performance tests with Lighthouse CI
- [ ] Security tests for IDOR vulnerabilities

### 10.4 Documentation Tasks
- [ ] API documentation for new endpoints
- [ ] Component storybook stories
- [ ] User guide for dashboard features

---
