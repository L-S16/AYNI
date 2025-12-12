# Epic Technical Specification: Performance Index & Gamification

Date: 2025-12-11
Author: Gabe
Epic ID: 6
Status: Draft

---

## Overview

Epic 6 implements the Performance Index and Gamification system that transforms raw dashboard metrics into actionable competitive insights. This epic delivers the **visual ranking system** and **animated tier reveals** that make MasMeCrece uniquely engaging for Chilean SMB owners.

This epic implements **FR5.1-FR5.6** from the PRD:
- **FR5.1**: Performance Index calculation: (Company Revenue / Sector Average) × 100
- **FR5.2**: Nightly score updates after aggregation pipeline completes
- **FR5.3**: Historical score storage for trend analysis
- **FR5.4**: Color-coded tiers: Green (90-100), Blue (75-89), Purple (50-74), Grey (0-49)
- **FR5.5**: Animated rank reveal on dashboard load
- **FR5.6**: Smooth color transitions on tier changes

### Key Distinction from Epic 5

Epic 5 implemented a **basic Performance Index** that compared company revenue to its own historical average (self-comparison). Epic 6 **enhances** this to include:
1. **Sector-based benchmarking** (comparing to anonymous industry peers)
2. **Gamification elements** (animated reveals, tier badges, trend sparklines)
3. **Historical tracking** of scores for trend visualization

### Target User Profile

The Chilean SMB owner who:
- **Thinks:** "Am I doing better or worse than other businesses like mine?"
- **Feels:** Curious about industry benchmarks, motivated by visual progress
- **Says:** "Just show me where I stand" / "Am I in the top tier?"
- **Does:** Checks performance score daily, shares achievements on WhatsApp
- **Needs:** Clear visual ranking, animated feedback, simple tier system

### Design Principles

1. **Gamification without complexity** - One number, one tier, one color
2. **Instant gratification** - Animated reveal creates anticipation
3. **Social proof** - "You rank above X% of businesses in your sector"
4. **Privacy-first** - Individual company data is NEVER exposed (k-anonymity k=10)
5. **Cold-start graceful** - Demo data until sector has 10+ companies

---

## Objectives and Scope

### In Scope

**Performance Index Calculation:**
- Score formula: (Company Monthly Revenue / Sector Average Revenue) × 100
- Nightly calculation via Celery task (3 AM Chile time)
- Historical score storage in `performance_scores` table
- Trend data for 12-month sparkline visualization

**Visual Ranking System (FR5.4):**
- Four color-coded tiers:
  - **Elite (90-100)**: Green (#22c55e) - "Rendimiento Excepcional"
  - **Strong (75-89)**: Blue (#3b82f6) - "Por Encima del Promedio"
  - **Average (50-74)**: Purple (#a855f7) - "Rendimiento Normal"
  - **Needs Improvement (0-49)**: Grey (#6b7280) - "Por Debajo del Promedio"
- Tier badge component with icon and label
- Score display with large number

**Animated Rank Reveal (FR5.5):**
- Number counter animation (0 → final score in 1.5s)
- Tier badge fade-in after score settles
- Color transition animation (500ms ease-in-out)
- Optional: confetti effect for Elite tier

**Smooth Color Transitions (FR5.6):**
- CSS transitions for tier color changes
- Framer Motion for complex animations
- Respect reduced-motion preferences

**Performance Index Card Component:**
- Score display with animated counter
- Tier badge with color and label
- 12-month trend sparkline
- "What this means" tooltip
- Data freshness indicator

**Sector Benchmarking Foundation:**
- Anonymous sector averages calculation (nightly)
- k-anonymity enforcement (minimum 10 companies per sector)
- Demo mode with pre-seeded sector data
- Graceful degradation when sector data unavailable

### Out of Scope (Deferred to Future Epics)

- Cross-tenant comparison UI (Epic 7 - Benchmarking Dashboard)
- Percentile ranking display (Epic 7)
- Opt-in/opt-out flow for benchmark contribution (Epic 7)
- Leaderboards or competitive features (post-MVP)
- AI-generated insights based on performance (post-MVP)
- Push notifications for tier changes (post-MVP)

---

## System Architecture Alignment

### Architecture Components

| Component | Technology | Responsibility |
|-----------|------------|----------------|
| **Backend API** | FastAPI | `/api/v1/analytics/performance-index` endpoint |
| **Data Source** | PostgreSQL | `performance_scores` table, `sector_averages` table |
| **Calculation** | Celery Beat | Nightly task at 3 AM Chile time |
| **Cache Layer** | Redis | 1h TTL for performance index data |
| **Frontend** | React + Framer Motion | Animated PerformanceIndexCard component |
| **Charts** | Recharts | 12-month sparkline trend |
| **Timezone** | pytz | America/Santiago for all calculations |

### Data Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    NIGHTLY CALCULATION FLOW (3 AM Chile)                     │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  Celery Beat                                                                 │
│      │                                                                       │
│      ▼                                                                       │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │ calculate_sector_averages()                                           │  │
│  │   - Query aggregates_monthly grouped by sector                        │  │
│  │   - Apply k-anonymity filter (skip sectors with < 10 companies)       │  │
│  │   - Store in sector_averages table                                    │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│      │                                                                       │
│      ▼                                                                       │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │ calculate_performance_scores()                                        │  │
│  │   FOR each company with 3+ months data:                               │  │
│  │     - Get company's sector_id                                         │  │
│  │     - Get sector_average from sector_averages                         │  │
│  │     - Score = (company_revenue / sector_average) × 100                │  │
│  │     - Assign tier based on score                                      │  │
│  │     - Insert/update performance_scores                                │  │
│  │     - Invalidate Redis cache                                          │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│                         USER REQUEST FLOW                                    │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  User loads Dashboard                                                        │
│      │                                                                       │
│      ▼                                                                       │
│  React Query → GET /api/v1/analytics/performance-index                      │
│      │                                                                       │
│      ▼                                                                       │
│  ┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐       │
│  │   Redis Cache   │ ──▶ │   Cache Hit?    │ ──▶ │  Return Cached  │       │
│  │ (1h TTL)        │     │                 │     │                 │       │
│  └─────────────────┘     └────────┬────────┘     └─────────────────┘       │
│                                   │ Cache Miss                              │
│                                   ▼                                         │
│                          ┌─────────────────┐                                │
│                          │   PostgreSQL    │                                │
│                          │ performance_    │                                │
│                          │ scores          │                                │
│                          └────────┬────────┘                                │
│                                   │                                         │
│                                   ▼                                         │
│                          ┌─────────────────┐                                │
│                          │ Build Response  │                                │
│                          │ - Current score │                                │
│                          │ - Tier + color  │                                │
│                          │ - 12mo history  │                                │
│                          │ - Trend arrow   │                                │
│                          └────────┬────────┘                                │
│                                   │                                         │
│                                   ▼                                         │
│                          Store in Redis → Return to Frontend                │
│                                   │                                         │
│                                   ▼                                         │
│                          ┌─────────────────────────────────────────┐       │
│                          │  PerformanceIndexCard.tsx                │       │
│                          │  - Animate score (0 → 85 in 1.5s)       │       │
│                          │  - Fade in tier badge                    │       │
│                          │  - Render sparkline                      │       │
│                          └─────────────────────────────────────────┘       │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Constraints

| Constraint | Requirement | Source |
|------------|-------------|--------|
| Minimum data | 3+ months of transactions for score calculation | Statistical validity |
| k-anonymity | Minimum 10 companies per sector for benchmarking | FR6.5, NFR2.24 |
| Cache TTL | 1 hour for performance index data | Performance |
| Timezone | America/Santiago for all date calculations | Chilean market |
| Animation | Respect prefers-reduced-motion | WCAG 2.1 |
| Nightly job | Complete by 6 AM Chile time | Operational |
| Score range | 0-150 (can exceed 100 if outperforming sector) | Business rule |

---

## Detailed Design

### Database Schema

```sql
-- Sector averages (calculated nightly, used for benchmarking)
CREATE TABLE sector_averages (
    id SERIAL PRIMARY KEY,
    sector_id INTEGER NOT NULL REFERENCES sectors(id),
    period_date DATE NOT NULL,  -- First of month
    avg_monthly_revenue DECIMAL(15, 2) NOT NULL,
    company_count INTEGER NOT NULL,  -- For k-anonymity validation
    percentile_25 DECIMAL(15, 2),
    percentile_50 DECIMAL(15, 2),  -- Median
    percentile_75 DECIMAL(15, 2),
    created_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(sector_id, period_date)
);

-- Index for fast lookup
CREATE INDEX idx_sector_averages_lookup
    ON sector_averages(sector_id, period_date DESC);

-- Performance scores (calculated nightly per company)
CREATE TABLE performance_scores (
    id SERIAL PRIMARY KEY,
    company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
    location_id INTEGER REFERENCES locations(id) ON DELETE CASCADE,  -- NULL = company-wide
    period_date DATE NOT NULL,  -- First of month
    score DECIMAL(5, 2) NOT NULL,  -- 0-150+ (can exceed 100)
    tier VARCHAR(20) NOT NULL CHECK (tier IN ('elite', 'strong', 'average', 'needs_improvement')),
    company_revenue DECIMAL(15, 2) NOT NULL,
    sector_average DECIMAL(15, 2) NOT NULL,
    sector_company_count INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(company_id, location_id, period_date)
);

-- RLS policy for tenant isolation
ALTER TABLE performance_scores ENABLE ROW LEVEL SECURITY;
CREATE POLICY tenant_isolation_policy ON performance_scores
    USING (company_id = current_setting('app.current_tenant', TRUE)::INTEGER);

-- Index for performance
CREATE INDEX idx_performance_scores_company_date
    ON performance_scores(company_id, period_date DESC);

-- Sectors table (if not exists from Epic 2)
CREATE TABLE IF NOT EXISTS sectors (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    name_es VARCHAR(100) NOT NULL,  -- Spanish name
    icon VARCHAR(50),  -- Icon identifier
    created_at TIMESTAMP DEFAULT NOW()
);

-- Seed initial sectors (FR6.41 - start with 5 broad sectors)
INSERT INTO sectors (name, name_es, icon) VALUES
    ('retail', 'Retail / Comercio', 'shopping-bag'),
    ('food_service', 'Servicio de Comida', 'utensils'),
    ('distribution', 'Distribución', 'truck'),
    ('professional_services', 'Servicios Profesionales', 'briefcase'),
    ('other', 'Otros', 'grid');
```

### Pydantic Schemas

```python
# backend/app/schemas/performance.py

from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


class PerformanceTier(str, Enum):
    """Performance tier classification."""
    ELITE = "elite"
    STRONG = "strong"
    AVERAGE = "average"
    NEEDS_IMPROVEMENT = "needs_improvement"


class TierInfo(BaseModel):
    """Tier metadata for display."""
    tier: PerformanceTier
    label: str  # "Rendimiento Excepcional"
    label_short: str  # "Elite"
    color: str  # "#22c55e"
    icon: str  # "trophy" or "star"
    min_score: int
    max_score: int


class PerformanceHistoryPoint(BaseModel):
    """Single point in 12-month history."""
    period_date: date
    score: Decimal
    tier: PerformanceTier


class PerformanceIndexData(BaseModel):
    """
    Performance index response for dashboard display.

    Includes current score, tier, trend, and 12-month history.
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "score": 85.5,
                "tier": "strong",
                "tier_info": {
                    "tier": "strong",
                    "label": "Por Encima del Promedio",
                    "label_short": "Fuerte",
                    "color": "#3b82f6",
                    "icon": "trending-up",
                    "min_score": 75,
                    "max_score": 89
                },
                "trend": "up",
                "change_vs_last_month": 5.2,
                "history": [
                    {"period_date": "2025-01-01", "score": 80.3, "tier": "strong"}
                ],
                "sector_name": "Retail / Comercio",
                "sector_company_count": 45,
                "sufficient_data": True,
                "data_months": 12,
                "last_calculated": "2025-12-11T03:15:00Z"
            }
        }
    )

    score: Decimal = Field(..., description="Current performance score (0-150+)")
    tier: PerformanceTier = Field(..., description="Current tier classification")
    tier_info: TierInfo = Field(..., description="Tier display metadata")
    trend: Literal["up", "down", "flat"] = Field(..., description="Trend direction vs last month")
    change_vs_last_month: Decimal | None = Field(
        default=None,
        description="Score change vs previous month (null if no previous)"
    )
    history: list[PerformanceHistoryPoint] = Field(
        ...,
        max_length=12,
        description="12-month score history for sparkline"
    )
    sector_name: str = Field(..., description="Sector name in Spanish")
    sector_company_count: int = Field(..., description="Number of companies in sector")
    sufficient_data: bool = Field(
        ...,
        description="Whether company has 3+ months of data"
    )
    data_months: int = Field(..., description="Number of months of data available")
    last_calculated: datetime = Field(..., description="When score was last calculated")


class PerformanceIndexResponse(BaseModel):
    """Wrapped API response for performance index."""
    status: str = "success"
    data: PerformanceIndexData
    message: str | None = None
```

### API Endpoints

```
GET /api/v1/analytics/performance-index
    Query: company_id, location_id? (optional, null for company-wide)
    Response: PerformanceIndexResponse
    Cache: Redis 1h TTL, key: performance_index:{company_id}:{location_id}
    RLS: Required
    Rate Limit: 100/min per user

GET /api/v1/analytics/performance-index/history
    Query: company_id, location_id?, months (default 12)
    Response: List[PerformanceHistoryPoint]
    Cache: Redis 1h TTL
    RLS: Required
```

### Frontend Components

**PerformanceIndexCard.tsx** - Main component

```tsx
interface PerformanceIndexCardProps {
  companyId: number;
  locationId?: number;
  animate?: boolean;  // Default true
}

const PerformanceIndexCard: React.FC<PerformanceIndexCardProps> = ({
  companyId,
  locationId,
  animate = true
}) => {
  const { data, isLoading } = usePerformanceIndex(companyId, locationId);
  const prefersReducedMotion = usePrefersReducedMotion();
  const shouldAnimate = animate && !prefersReducedMotion;

  // Animation states
  const [displayScore, setDisplayScore] = useState(0);
  const [showTier, setShowTier] = useState(false);

  // Animate score counter on load
  useEffect(() => {
    if (data && shouldAnimate) {
      animateValue(0, data.score, 1500, setDisplayScore);
      setTimeout(() => setShowTier(true), 1600);
    } else if (data) {
      setDisplayScore(data.score);
      setShowTier(true);
    }
  }, [data, shouldAnimate]);

  return (
    <Card className="performance-index-card">
      <CardHeader>
        <h3>Índice de Rendimiento</h3>
        <InfoTooltip tooltipKey="performance_index_explanation" />
      </CardHeader>

      <CardBody>
        {/* Score Display with Animation */}
        <div className="score-display">
          <AnimatedNumber
            value={displayScore}
            duration={shouldAnimate ? 1500 : 0}
            decimals={1}
          />
        </div>

        {/* Tier Badge with Fade-in */}
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: showTier ? 1 : 0, y: showTier ? 0 : 10 }}
          transition={{ duration: 0.5 }}
        >
          <TierBadge tier={data?.tier_info} />
        </motion.div>

        {/* Trend Indicator */}
        <TrendIndicator
          direction={data?.trend}
          change={data?.change_vs_last_month}
        />

        {/* 12-month Sparkline */}
        <Sparkline
          data={data?.history}
          tierThresholds={[50, 75, 90]}
        />

        {/* Sector Context */}
        <div className="sector-context">
          Comparado con {data?.sector_company_count} empresas de {data?.sector_name}
        </div>
      </CardBody>

      <CardFooter>
        <DataFreshness lastCalculated={data?.last_calculated} />
      </CardFooter>
    </Card>
  );
};
```

**TierBadge.tsx** - Tier display component

```tsx
interface TierBadgeProps {
  tier: TierInfo;
  size?: 'sm' | 'md' | 'lg';
}

const TierBadge: React.FC<TierBadgeProps> = ({ tier, size = 'md' }) => {
  const iconMap = {
    elite: Trophy,
    strong: TrendingUp,
    average: Minus,
    needs_improvement: TrendingDown
  };

  const Icon = iconMap[tier.tier];

  return (
    <div
      className={`tier-badge tier-badge--${size}`}
      style={{
        backgroundColor: tier.color,
        transition: 'background-color 500ms ease-in-out'
      }}
    >
      <Icon className="tier-icon" />
      <span className="tier-label">{tier.label_short}</span>
    </div>
  );
};
```

**AnimatedNumber.tsx** - Counter animation

```tsx
interface AnimatedNumberProps {
  value: number;
  duration: number;
  decimals?: number;
}

const AnimatedNumber: React.FC<AnimatedNumberProps> = ({
  value,
  duration,
  decimals = 1
}) => {
  const [displayValue, setDisplayValue] = useState(0);

  useEffect(() => {
    const startTime = performance.now();
    const startValue = 0;

    const animate = (currentTime: number) => {
      const elapsed = currentTime - startTime;
      const progress = Math.min(elapsed / duration, 1);

      // Ease-out cubic for natural deceleration
      const easeOut = 1 - Math.pow(1 - progress, 3);
      const current = startValue + (value - startValue) * easeOut;

      setDisplayValue(current);

      if (progress < 1) {
        requestAnimationFrame(animate);
      }
    };

    requestAnimationFrame(animate);
  }, [value, duration]);

  return (
    <span className="animated-number">
      {displayValue.toFixed(decimals)}
    </span>
  );
};
```

### Celery Tasks

```python
# backend/app/tasks/performance.py

from celery import shared_task
from datetime import date
from decimal import Decimal

from app.core.database import get_db_session
from app.models import Company, AggregatesMonthly, PerformanceScore, SectorAverage
from app.core.cache import invalidate_performance_cache


@shared_task(name="calculate_sector_averages")
def calculate_sector_averages():
    """
    Calculate sector averages for benchmarking (runs nightly at 3 AM Chile).

    Implements k-anonymity by only calculating for sectors with 10+ companies.
    """
    async with get_db_session() as db:
        current_month = date.today().replace(day=1)

        # Get sector aggregates with company count
        query = """
            SELECT
                c.sector_id,
                AVG(am.total_sales) as avg_revenue,
                COUNT(DISTINCT c.id) as company_count,
                PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY am.total_sales) as p25,
                PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY am.total_sales) as p50,
                PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY am.total_sales) as p75
            FROM aggregates_monthly am
            JOIN companies c ON am.company_id = c.id
            WHERE am.year = :year AND am.month = :month
            GROUP BY c.sector_id
            HAVING COUNT(DISTINCT c.id) >= 10  -- k-anonymity enforcement
        """

        results = await db.execute(query, {
            "year": current_month.year,
            "month": current_month.month
        })

        for row in results:
            sector_avg = SectorAverage(
                sector_id=row.sector_id,
                period_date=current_month,
                avg_monthly_revenue=row.avg_revenue,
                company_count=row.company_count,
                percentile_25=row.p25,
                percentile_50=row.p50,
                percentile_75=row.p75
            )
            await db.merge(sector_avg)

        await db.commit()
        return f"Calculated averages for {len(results)} sectors"


@shared_task(name="calculate_performance_scores")
def calculate_performance_scores():
    """
    Calculate performance scores for all eligible companies (runs after sector averages).

    Requires:
    - Company has 3+ months of data
    - Company's sector has 10+ companies (sector average exists)
    """
    async with get_db_session() as db:
        current_month = date.today().replace(day=1)

        # Get companies with sufficient data and valid sector averages
        query = """
            SELECT
                c.id as company_id,
                c.sector_id,
                am.total_sales as company_revenue,
                sa.avg_monthly_revenue as sector_average,
                sa.company_count as sector_company_count,
                (am.total_sales / NULLIF(sa.avg_monthly_revenue, 0)) * 100 as score
            FROM companies c
            JOIN aggregates_monthly am ON c.id = am.company_id
            JOIN sector_averages sa ON c.sector_id = sa.sector_id
                AND sa.period_date = :period_date
            WHERE am.year = :year AND am.month = :month
            -- Require 3+ months of data
            AND (
                SELECT COUNT(DISTINCT (year, month))
                FROM aggregates_monthly
                WHERE company_id = c.id
            ) >= 3
        """

        results = await db.execute(query, {
            "period_date": current_month,
            "year": current_month.year,
            "month": current_month.month
        })

        scores_updated = 0
        for row in results:
            tier = calculate_tier(row.score)

            score = PerformanceScore(
                company_id=row.company_id,
                location_id=None,  # Company-wide score
                period_date=current_month,
                score=row.score,
                tier=tier,
                company_revenue=row.company_revenue,
                sector_average=row.sector_average,
                sector_company_count=row.sector_company_count
            )
            await db.merge(score)

            # Invalidate cache
            await invalidate_performance_cache(row.company_id)
            scores_updated += 1

        await db.commit()
        return f"Updated scores for {scores_updated} companies"


def calculate_tier(score: Decimal) -> str:
    """Assign tier based on score (FR5.4)."""
    if score >= 90:
        return "elite"
    elif score >= 75:
        return "strong"
    elif score >= 50:
        return "average"
    else:
        return "needs_improvement"
```

### Service Layer

```python
# backend/app/services/performance.py

from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import PerformanceScore, Sector
from app.schemas.performance import (
    PerformanceIndexData,
    PerformanceHistoryPoint,
    TierInfo,
    PerformanceTier
)
from app.core.cache import redis_cache


TIER_CONFIG = {
    "elite": TierInfo(
        tier=PerformanceTier.ELITE,
        label="Rendimiento Excepcional",
        label_short="Elite",
        color="#22c55e",
        icon="trophy",
        min_score=90,
        max_score=150
    ),
    "strong": TierInfo(
        tier=PerformanceTier.STRONG,
        label="Por Encima del Promedio",
        label_short="Fuerte",
        color="#3b82f6",
        icon="trending-up",
        min_score=75,
        max_score=89
    ),
    "average": TierInfo(
        tier=PerformanceTier.AVERAGE,
        label="Rendimiento Normal",
        label_short="Promedio",
        color="#a855f7",
        icon="minus",
        min_score=50,
        max_score=74
    ),
    "needs_improvement": TierInfo(
        tier=PerformanceTier.NEEDS_IMPROVEMENT,
        label="Por Debajo del Promedio",
        label_short="A Mejorar",
        color="#6b7280",
        icon="trending-down",
        min_score=0,
        max_score=49
    )
}


class PerformanceService:
    """Service for performance index operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    @redis_cache(ttl=3600, key_prefix="performance_index")
    async def get_performance_index(
        self,
        company_id: int,
        location_id: Optional[int] = None
    ) -> PerformanceIndexData:
        """
        Get performance index data for dashboard display.

        Returns current score, tier, trend, and 12-month history.
        """
        # Get latest score
        query = (
            select(PerformanceScore)
            .where(PerformanceScore.company_id == company_id)
            .where(PerformanceScore.location_id == location_id)
            .order_by(desc(PerformanceScore.period_date))
            .limit(1)
        )
        result = await self.db.execute(query)
        current_score = result.scalar_one_or_none()

        if not current_score:
            return self._get_insufficient_data_response(company_id)

        # Get 12-month history
        history_query = (
            select(PerformanceScore)
            .where(PerformanceScore.company_id == company_id)
            .where(PerformanceScore.location_id == location_id)
            .order_by(desc(PerformanceScore.period_date))
            .limit(12)
        )
        history_result = await self.db.execute(history_query)
        history = history_result.scalars().all()

        # Calculate trend
        trend = "flat"
        change_vs_last = None
        if len(history) >= 2:
            change_vs_last = current_score.score - history[1].score
            if change_vs_last > 2:
                trend = "up"
            elif change_vs_last < -2:
                trend = "down"

        # Get sector info
        sector = await self._get_sector(current_score.sector_id)

        return PerformanceIndexData(
            score=current_score.score,
            tier=PerformanceTier(current_score.tier),
            tier_info=TIER_CONFIG[current_score.tier],
            trend=trend,
            change_vs_last_month=change_vs_last,
            history=[
                PerformanceHistoryPoint(
                    period_date=h.period_date,
                    score=h.score,
                    tier=PerformanceTier(h.tier)
                )
                for h in reversed(history)
            ],
            sector_name=sector.name_es,
            sector_company_count=current_score.sector_company_count,
            sufficient_data=True,
            data_months=len(history),
            last_calculated=current_score.created_at
        )

    def _get_insufficient_data_response(self, company_id: int) -> PerformanceIndexData:
        """Return response when company has insufficient data."""
        return PerformanceIndexData(
            score=Decimal(0),
            tier=PerformanceTier.NEEDS_IMPROVEMENT,
            tier_info=TIER_CONFIG["needs_improvement"],
            trend="flat",
            change_vs_last_month=None,
            history=[],
            sector_name="Sin Datos",
            sector_company_count=0,
            sufficient_data=False,
            data_months=0,
            last_calculated=datetime.utcnow()
        )
```

---

## Non-Functional Requirements

### Performance Requirements

| ID | Requirement | Target | Measurement |
|----|-------------|--------|-------------|
| NFR6.1 | Performance index API response | <300ms | Prometheus histogram |
| NFR6.2 | Score animation frame rate | 60fps | Chrome DevTools |
| NFR6.3 | Cache hit ratio | >90% | Redis INFO |
| NFR6.4 | Nightly job completion | <30 minutes | Celery monitoring |
| NFR6.5 | Database query (score lookup) | <50ms | Query EXPLAIN |

### Security Requirements

| ID | Requirement | Implementation |
|----|-------------|----------------|
| SEC6.1 | RLS enforcement | All performance_scores queries filtered by company_id |
| SEC6.2 | k-anonymity | Sector averages only when 10+ companies |
| SEC6.3 | No individual exposure | Never return other companies' scores |
| SEC6.4 | Cache isolation | Include company_id in all cache keys |

### Accessibility Requirements

| ID | Requirement | Implementation |
|----|-------------|----------------|
| ACC6.1 | Reduced motion | Honor prefers-reduced-motion |
| ACC6.2 | Color contrast | WCAG 2.1 AA for tier colors |
| ACC6.3 | Screen reader | ARIA labels for score and tier |
| ACC6.4 | Keyboard nav | Full keyboard accessibility |

---

## Dependencies and Integrations

### Internal Dependencies

| Dependency | Type | Required From | Status |
|------------|------|---------------|--------|
| Epic 4 - Aggregation Pipeline | Data | aggregates_monthly populated | ✅ Complete |
| Epic 5 - Dashboard | UI | Dashboard layout and cards | ✅ Complete |
| Company sector_id | Data | Companies have assigned sector | ⚠️ Verify |
| Celery Beat | Infrastructure | Scheduled tasks | ✅ Available |

### External Dependencies

| Dependency | Version | Purpose |
|------------|---------|---------|
| Framer Motion | ^11.x | Animations |
| Recharts | ^2.x | Sparkline chart |

---

## Acceptance Criteria and Traceability

### Story Breakdown

**Story 6-1: Performance Index Calculation Engine (Backend)**
| AC | Criteria | Test Method |
|----|----------|-------------|
| AC6.1.1 | Sector averages calculated nightly with k-anonymity | Integration test |
| AC6.1.2 | Company scores calculated using (revenue / sector_avg) × 100 | Unit test |
| AC6.1.3 | Tier assigned correctly (Elite ≥90, Strong ≥75, Average ≥50, Needs <50) | Unit test |
| AC6.1.4 | Scores only calculated for companies with 3+ months data | Integration test |
| AC6.1.5 | Cache invalidated after score calculation | Integration test |

**Story 6-2: Color-Coded Ranking Tiers (Frontend)**
| AC | Criteria | Test Method |
|----|----------|-------------|
| AC6.2.1 | TierBadge displays correct color per tier | Visual regression |
| AC6.2.2 | Elite tier is green (#22c55e) | Unit test |
| AC6.2.3 | Strong tier is blue (#3b82f6) | Unit test |
| AC6.2.4 | Average tier is purple (#a855f7) | Unit test |
| AC6.2.5 | Needs Improvement tier is grey (#6b7280) | Unit test |

**Story 6-3: Animated Rank Reveal (Frontend)**
| AC | Criteria | Test Method |
|----|----------|-------------|
| AC6.3.1 | Score animates from 0 to final value in 1.5s | E2E test |
| AC6.3.2 | Tier badge fades in after score animation | E2E test |
| AC6.3.3 | Animation disabled when prefers-reduced-motion | Unit test |
| AC6.3.4 | Animation skipped on cache hit (no re-animate) | E2E test |

**Story 6-4: Performance Index Historical Trends (Backend + Frontend)**
| AC | Criteria | Test Method |
|----|----------|-------------|
| AC6.4.1 | 12-month history returned in API response | Integration test |
| AC6.4.2 | Sparkline renders with correct data points | Visual regression |
| AC6.4.3 | Trend direction calculated (up/down/flat) | Unit test |
| AC6.4.4 | Change vs last month displayed correctly | Unit test |

### Traceability Matrix

| PRD Requirement | Story | ACs | Implementation |
|-----------------|-------|-----|----------------|
| FR5.1 | 6-1 | AC6.1.1, AC6.1.2 | Celery task, formula |
| FR5.2 | 6-1 | AC6.1.1 | Celery Beat schedule |
| FR5.3 | 6-4 | AC6.4.1, AC6.4.2 | performance_scores table, history API |
| FR5.4 | 6-2 | AC6.2.1-AC6.2.5 | TierBadge component |
| FR5.5 | 6-3 | AC6.3.1-AC6.3.4 | AnimatedNumber, motion |
| FR5.6 | 6-2, 6-3 | AC6.2.1, AC6.3.2 | CSS transitions |

---

## Risks and Mitigation

### Technical Risks

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Insufficient sector data (< 10 companies) | HIGH | HIGH | Demo mode with pre-seeded data |
| Animation jank on low-end devices | MEDIUM | MEDIUM | requestAnimationFrame, prefers-reduced-motion |
| Nightly job timeout | LOW | MEDIUM | Batch processing, chunked queries |
| Score calculation edge cases | MEDIUM | LOW | Comprehensive unit tests |

### Business Risks

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Users confused by score meaning | MEDIUM | HIGH | Clear tooltips, onboarding |
| Low engagement with feature | MEDIUM | MEDIUM | A/B test animation styles |

---

## Test Strategy

### Unit Tests

```python
class TestPerformanceCalculation:
    def test_tier_assignment_elite(self):
        assert calculate_tier(Decimal(95)) == "elite"
        assert calculate_tier(Decimal(90)) == "elite"

    def test_tier_assignment_strong(self):
        assert calculate_tier(Decimal(89)) == "strong"
        assert calculate_tier(Decimal(75)) == "strong"

    def test_tier_assignment_average(self):
        assert calculate_tier(Decimal(74)) == "average"
        assert calculate_tier(Decimal(50)) == "average"

    def test_tier_assignment_needs_improvement(self):
        assert calculate_tier(Decimal(49)) == "needs_improvement"
        assert calculate_tier(Decimal(0)) == "needs_improvement"

    def test_score_calculation(self):
        # Company revenue 850k, sector avg 1M
        score = (Decimal(850000) / Decimal(1000000)) * 100
        assert score == Decimal(85)

    def test_score_can_exceed_100(self):
        # Company revenue 1.2M, sector avg 1M
        score = (Decimal(1200000) / Decimal(1000000)) * 100
        assert score == Decimal(120)
```

### Integration Tests

```python
class TestPerformanceAPI:
    async def test_get_performance_index_success(self, client, auth_headers):
        response = await client.get(
            "/api/v1/analytics/performance-index?company_id=1",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()["data"]
        assert "score" in data
        assert "tier" in data
        assert "tier_info" in data
        assert "history" in data

    async def test_insufficient_data_response(self, client, auth_headers, new_company):
        response = await client.get(
            f"/api/v1/analytics/performance-index?company_id={new_company.id}",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()["data"]
        assert data["sufficient_data"] == False
```

### E2E Tests

```typescript
test.describe('Performance Index Animation', () => {
  test('score animates from 0 to final value', async ({ page }) => {
    await page.goto('/dashboard');

    // Initial state should be 0
    const scoreEl = page.locator('[data-testid="performance-score"]');
    const initialValue = await scoreEl.textContent();
    expect(parseFloat(initialValue)).toBe(0);

    // Wait for animation to complete
    await page.waitForTimeout(2000);

    // Final value should be non-zero
    const finalValue = await scoreEl.textContent();
    expect(parseFloat(finalValue)).toBeGreaterThan(0);
  });

  test('respects prefers-reduced-motion', async ({ page }) => {
    await page.emulateMedia({ reducedMotion: 'reduce' });
    await page.goto('/dashboard');

    // Score should immediately show final value
    const scoreEl = page.locator('[data-testid="performance-score"]');
    await page.waitForTimeout(100); // Short wait

    const value = await scoreEl.textContent();
    expect(parseFloat(value)).toBeGreaterThan(0); // Immediately populated
  });
});
```

---

## Implementation Checklist

### Backend Tasks
- [ ] Create migration for `sector_averages` table
- [ ] Create migration for `performance_scores` table
- [ ] Seed initial sectors data
- [ ] Add `sector_id` column to companies (if not exists)
- [ ] Implement `calculate_sector_averages` Celery task
- [ ] Implement `calculate_performance_scores` Celery task
- [ ] Add Celery Beat schedule for 3 AM Chile time
- [ ] Create `PerformanceService` class
- [ ] Add `/performance-index` API endpoint
- [ ] Implement Redis caching for performance data
- [ ] Add k-anonymity enforcement logic

### Frontend Tasks
- [ ] Create `PerformanceIndexCard` component
- [ ] Create `TierBadge` component
- [ ] Create `AnimatedNumber` component
- [ ] Create `Sparkline` component using Recharts
- [ ] Implement `usePerformanceIndex` hook
- [ ] Add tier color CSS variables
- [ ] Implement prefers-reduced-motion handling
- [ ] Integrate card into Annual/Monthly dashboards

### Testing Tasks
- [ ] Unit tests for tier assignment
- [ ] Unit tests for score calculation
- [ ] Integration tests for Celery tasks
- [ ] Integration tests for API endpoint
- [ ] E2E tests for animation
- [ ] Visual regression tests for tier colors

---

## Story Dependencies

```
┌─────────────────────────────────────────────────────────────────┐
│                     STORY DEPENDENCY GRAPH                       │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│   6-1: Calculation Engine                                        │
│     │                                                            │
│     │ (provides data for)                                        │
│     ▼                                                            │
│   ┌───────────────┐     ┌───────────────┐                       │
│   │  6-2: Tiers   │     │ 6-4: History  │                       │
│   │  (colors)     │     │ (sparkline)   │                       │
│   └───────┬───────┘     └───────┬───────┘                       │
│           │                     │                                │
│           │ (used by)          │                                │
│           ▼                     │                                │
│   ┌───────────────┐            │                                │
│   │ 6-3: Animated │◀───────────┘                                │
│   │ Rank Reveal   │                                             │
│   └───────────────┘                                             │
│                                                                  │
│   Recommended order: 6-1 → 6-2 → 6-4 → 6-3                      │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## Change Log

| Date | Author | Change |
|------|--------|--------|
| 2025-12-11 | Gabe (SM Agent via Claude Opus 4.5) | Initial draft |
