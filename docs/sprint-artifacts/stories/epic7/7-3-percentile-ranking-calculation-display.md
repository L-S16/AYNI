# Story 7.3: Percentile Ranking Calculation & Display

Status: drafted

## Story

As an **opt-in user viewing my dashboard**,
I want **to see my percentile ranking in my sector**,
so that **I know exactly where I stand competitively compared to similar businesses**.

## Background

This story implements the percentile ranking calculation and display, transforming sector averages into personalized competitive positioning. The percentile shows "You're better than X% of similar businesses" and integrates with the Epic 6 PerformanceIndexCard component.

**Key dependencies:**
- Story 7-1 (K-Anonymity Aggregation) provides sector_averages data
- Story 7-2 (Opt-In/Opt-Out) provides opt_in_benchmarking flag
- Epic 6 PerformanceIndexCard component available for integration
- Epic 6 TierBadge component available for tier display

**PRD Requirements Implemented:**
- FR6.26-6.29: Percentile educational context

## Acceptance Criteria

1. **AC1 (Percentile API):** Given a company is opted-in to benchmarking, When GET /api/v1/analytics/percentile is called with company_id and period_date, Then:
   - Response includes percentile (0-100), tier, sector_company_count, is_demo_data, trend
   - HTTP 200 returned on success

2. **AC2 (Percentile Formula):** Given sector averages exist, When calculating percentile, Then:
   - Formula: (companies with lower revenue / total companies in sector) × 100
   - Result rounded to nearest integer
   - 0 = lowest performer, 100 = top performer

3. **AC3 (Historical Tracking):** Given percentile is calculated, When storing results, Then:
   - Record saved to percentile_history table
   - Includes company_id, period_date, percentile, tier, sector_company_count
   - Historical records available for trend analysis

4. **AC4 (PerformanceIndexCard Integration):** Given percentile data is available, When PerformanceIndexCard renders, Then:
   - Percentile value displayed prominently
   - Tier badge shows based on percentile range (Elite 90+, Strong 75-89, Average 50-74, Needs Improvement <50)
   - Existing Epic 6 components reused (TierBadge, AnimatedNumber)

5. **AC5 (Tier Display):** Given percentile is calculated, When displaying tier, Then:
   - 90-100: "Elite" (green)
   - 75-89: "Strong" (blue)
   - 50-74: "Average" (purple)
   - 0-49: "Needs Improvement" (grey)

6. **AC6 (Trend Arrow):** Given current and previous month percentiles exist, When displaying trend, Then:
   - Shows change from previous period (+5, -3, etc.)
   - Arrow direction: ↑ for increase, ↓ for decrease, → for unchanged (±2)
   - Reuses TrendIndicator component from Epic 6

## Tasks / Subtasks

- [ ] Task 1: Database migration for percentile_history (AC: #3)
  - [ ] 1.1: Create percentile_history table migration
  - [ ] 1.2: Add RLS policy for tenant isolation
  - [ ] 1.3: Add unique constraint on (company_id, period_date, period_type)
  - [ ] 1.4: Create index on company_id, period_date DESC

- [ ] Task 2: PercentileCalculationService (AC: #2, #3)
  - [ ] 2.1: Create `backend/app/services/percentile.py`
  - [ ] 2.2: Implement calculate_percentile(company_id, period_date) method
  - [ ] 2.3: Query company revenue from aggregates_monthly
  - [ ] 2.4: Compare against sector_averages to determine position
  - [ ] 2.5: Store result in percentile_history table
  - [ ] 2.6: Calculate tier based on percentile value

- [ ] Task 3: Percentile API endpoint (AC: #1)
  - [ ] 3.1: Create GET /api/v1/analytics/percentile endpoint
  - [ ] 3.2: Implement PercentileResponse schema
  - [ ] 3.3: Check opt_in_benchmarking before returning data
  - [ ] 3.4: Return 403 if company not opted-in
  - [ ] 3.5: Include trend calculation (vs previous period)

- [ ] Task 4: Percentile history API (AC: #3, #6)
  - [ ] 4.1: Create GET /api/v1/analytics/percentile-history endpoint
  - [ ] 4.2: Return up to 12 months of historical percentiles
  - [ ] 4.3: Calculate trend from history data

- [ ] Task 5: Frontend PercentileDisplay component (AC: #4, #5)
  - [ ] 5.1: Create PercentileDisplay.tsx component
  - [ ] 5.2: Display percentile value with AnimatedNumber (Epic 6)
  - [ ] 5.3: Display tier badge using TierBadge (Epic 6)
  - [ ] 5.4: Display trend using TrendIndicator (Epic 6)
  - [ ] 5.5: Handle loading and error states

- [ ] Task 6: PerformanceIndexCard integration (AC: #4)
  - [ ] 6.1: Add percentile section to PerformanceIndexCard
  - [ ] 6.2: Fetch percentile data via usePercentile hook
  - [ ] 6.3: Show "Opt-in to compare" for non-opted-in users
  - [ ] 6.4: Conditional rendering based on opt-in status

- [ ] Task 7: API client and hooks (AC: #1)
  - [ ] 7.1: Add getPercentile() to API client
  - [ ] 7.2: Add getPercentileHistory() to API client
  - [ ] 7.3: Create usePercentile() React Query hook
  - [ ] 7.4: Add TypeScript types for percentile data

- [ ] Task 8: Unit tests - Backend (AC: #1, #2, #3)
  - [ ] 8.1: Test percentile calculation formula
  - [ ] 8.2: Test tier assignment boundaries (49/50, 74/75, 89/90)
  - [ ] 8.3: Test percentile_history storage
  - [ ] 8.4: Test 403 for non-opted-in company
  - [ ] 8.5: Test trend calculation

- [ ] Task 9: Unit tests - Frontend (AC: #4, #5, #6)
  - [ ] 9.1: Test PercentileDisplay renders percentile value
  - [ ] 9.2: Test tier badge colors at boundaries
  - [ ] 9.3: Test trend arrow directions
  - [ ] 9.4: Test loading state
  - [ ] 9.5: Test opt-out user sees "Opt-in to compare"

## Dev Notes

### Implementation Approach

**Percentile Calculation:**
```python
def calculate_percentile(company_revenue: Decimal, sector_averages: SectorAverages) -> int:
    """
    Calculate percentile position within sector.

    Formula: (companies with lower revenue / total companies) * 100
    """
    # Use percentile positions from sector_averages
    if company_revenue >= sector_averages.p90_revenue:
        return 90 + int((company_revenue - sector_averages.p90_revenue) /
                        (sector_averages.p90_revenue * 0.1) * 10)  # Estimate 90-100
    elif company_revenue >= sector_averages.p75_revenue:
        return 75 + int((company_revenue - sector_averages.p75_revenue) /
                        (sector_averages.p90_revenue - sector_averages.p75_revenue) * 15)
    # ... continue for other tiers

    return max(0, min(100, percentile))  # Clamp to 0-100
```

**Tier Assignment:**
```python
def get_tier_from_percentile(percentile: int) -> str:
    if percentile >= 90:
        return "elite"
    elif percentile >= 75:
        return "strong"
    elif percentile >= 50:
        return "average"
    else:
        return "needs_improvement"
```

### Project Structure Notes

**Files to create:**
- `backend/app/services/percentile.py`
- `backend/app/api/v1/endpoints/percentile.py`
- `frontend/src/components/dashboard/PercentileDisplay.tsx`
- `frontend/src/hooks/usePercentile.ts`

**Files to modify:**
- `frontend/src/components/dashboard/PerformanceIndexCard.tsx` - Add percentile section
- `backend/app/api/v1/api.py` - Register percentile router

### Team Standards Compliance

- **Testing priority:** HIGH (core benchmarking feature)
- **Definition of Done:** Percentile formula tested at boundaries
- **Code Review checklist:** Component reuse verified, RLS on percentile_history

### Learnings from Previous Story

**From Story 7-1:**
- Reuse sector_averages data structure
- Follow k-anonymity patterns for data access
- Use existing Redis caching patterns

### References

- [Source: docs/sprint-artifacts/tech-spec-epic-7.md#Story-7-3] - Acceptance criteria AC15-AC20
- [Source: docs/sprint-artifacts/tech-spec-epic-7.md#Data-Models] - percentile_history schema
- [Source: docs/sprint-artifacts/stories/epic6/6-4-performance-index-historical-trends.md] - TrendIndicator patterns

## Dev Agent Record

### Context Reference

### Agent Model Used

{{agent_model_name_version}}

### Debug Log References

### Completion Notes List

### File List

---

## Change Log

| Date | Author | Change |
|------|--------|--------|
| 2025-12-29 | SM Agent (Claude Opus 4.5) | Story drafted from tech-spec-epic-7.md |
