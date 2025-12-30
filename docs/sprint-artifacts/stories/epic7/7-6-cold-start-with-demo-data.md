# Story 7.6: Cold Start with Demo Data

Status: drafted

## Story

As a **user in an early-stage sector**,
I want **to see benchmarking features with demo data when my sector lacks critical mass**,
so that **I understand the value of benchmarking before my sector reaches the k-anonymity threshold**.

## Background

This story implements the cold start strategy that provides demo benchmarking data for sectors with fewer than k=5 opt-in companies. Users see realistic (but clearly labeled) demo data so they understand the feature's value, with seamless transition to real data when their sector reaches critical mass.

**Key dependencies:**
- Story 7-1 (K-Anonymity Aggregation) determines when demo data is needed
- Story 7-3 (Percentile Ranking) displays the benchmarking UI
- Story 7-5 (Sector Consolidation) provides sector classification

**PRD Requirements Implemented:**
- FR6.20-6.25: Benchmarking cold start with demo data

## Acceptance Criteria

1. **AC1 (Demo Dataset):** Given demo data is needed, When the system loads demo benchmarking data, Then:
   - 12 months of synthetic sector data is available
   - Data includes realistic Chilean business revenue patterns
   - Seasonal variations (December spike, January dip) included

2. **AC2 (Demo Data Trigger):** Given a sector has fewer than 5 opt-in companies, When a user requests benchmarking data, Then:
   - ColdStartDataProvider returns demo data instead of real aggregates
   - Demo data matches the user's sector
   - is_demo_data flag set to TRUE

3. **AC3 (Demo Preview Badge):** Given demo data is being displayed, When the benchmarking UI renders, Then:
   - "Demo Preview 👁️" badge is prominently displayed
   - Badge color: orange/amber for visibility
   - Tooltip explains: "Your sector has X companies (need 5 for real data)"

4. **AC4 (is_demo_data Flag):** Given any benchmarking API response, When returning data, Then:
   - is_demo_data field is included in response
   - TRUE for demo data, FALSE for real aggregates
   - Frontend uses this flag for badge display

5. **AC5 (Seamless Transition):** Given a sector grows to 5+ companies, When the next aggregation runs, Then:
   - Real data automatically replaces demo data
   - No UI change required (badge simply disappears)
   - is_demo_data changes from TRUE to FALSE

6. **AC6 (Demo Data Location):** Given demo data is defined, When the system accesses it, Then:
   - Demo data stored in seed file (not production database)
   - File location: `backend/app/data/demo_sector_averages.json`
   - Data loaded into memory at startup

## Tasks / Subtasks

- [ ] Task 1: Create demo dataset (AC: #1)
  - [ ] 1.1: Create `backend/app/data/demo_sector_averages.json`
  - [ ] 1.2: Generate 12 months of data per sector (retail, food_service, other)
  - [ ] 1.3: Include Chilean business patterns (December high, January low)
  - [ ] 1.4: Include realistic percentile distributions (p25, p50, p75, p90)

- [ ] Task 2: ColdStartDataProvider service (AC: #2, #6)
  - [ ] 2.1: Create `backend/app/services/cold_start.py`
  - [ ] 2.2: Implement load_demo_data() to read JSON file
  - [ ] 2.3: Implement get_demo_sector_averages(sector, period_date) method
  - [ ] 2.4: Cache demo data in memory after first load

- [ ] Task 3: Integrate cold start into aggregation service (AC: #2, #5)
  - [ ] 3.1: Update get_sector_averages() to check company_count first
  - [ ] 3.2: Fall back to ColdStartDataProvider if count < 5
  - [ ] 3.3: Set is_demo_data = TRUE for demo responses
  - [ ] 3.4: Log when demo data is served

- [ ] Task 4: Demo Preview badge component (AC: #3)
  - [ ] 4.1: Create DemoPreviewBadge.tsx component
  - [ ] 4.2: Style with orange/amber background
  - [ ] 4.3: Add 👁️ icon and "Demo Preview" text
  - [ ] 4.4: Add tooltip with sector count message

- [ ] Task 5: Frontend integration (AC: #3, #4)
  - [ ] 5.1: Check is_demo_data in API response
  - [ ] 5.2: Conditionally render DemoPreviewBadge
  - [ ] 5.3: Add badge to PerformanceIndexCard
  - [ ] 5.4: Add badge to any sector comparison UI

- [ ] Task 6: API response updates (AC: #4)
  - [ ] 6.1: Ensure is_demo_data in SectorAveragesResponse
  - [ ] 6.2: Ensure is_demo_data in PercentileResponse
  - [ ] 6.3: Frontend types include is_demo_data field

- [ ] Task 7: Unit tests - Backend (AC: #1, #2, #6)
  - [ ] 7.1: Test demo data file exists and is valid JSON
  - [ ] 7.2: Test ColdStartDataProvider returns correct sector data
  - [ ] 7.3: Test demo data has 12 months
  - [ ] 7.4: Test is_demo_data = TRUE for demo responses

- [ ] Task 8: Unit tests - Frontend (AC: #3, #4)
  - [ ] 8.1: Test DemoPreviewBadge renders correctly
  - [ ] 8.2: Test badge shown when is_demo_data = TRUE
  - [ ] 8.3: Test badge hidden when is_demo_data = FALSE
  - [ ] 8.4: Test tooltip content

- [ ] Task 9: Integration tests (AC: #5)
  - [ ] 9.1: Test transition from demo to real data
  - [ ] 9.2: Test badge disappears after transition

## Dev Notes

### Implementation Approach

**Demo Data Structure:**
```json
{
  "retail": {
    "CL": [
      {
        "period_date": "2025-01-01",
        "avg_revenue": 8500000,
        "median_revenue": 7200000,
        "p25_revenue": 4500000,
        "p75_revenue": 11000000,
        "p90_revenue": 16000000,
        "company_count": 50
      },
      // ... 11 more months
    ]
  },
  "food_service": { /* ... */ },
  "other": { /* ... */ }
}
```

**Chilean Seasonal Patterns:**
- December: +30% (Christmas/New Year)
- January: -20% (vacation month)
- March: +10% (back to school)
- September: +15% (Fiestas Patrias)

**ColdStartDataProvider:**
```python
class ColdStartDataProvider:
    _demo_data: dict = None

    @classmethod
    def load_demo_data(cls):
        if cls._demo_data is None:
            with open('app/data/demo_sector_averages.json') as f:
                cls._demo_data = json.load(f)
        return cls._demo_data

    @classmethod
    def get_demo_sector_averages(cls, sector: str, period_date: date) -> SectorAverages:
        data = cls.load_demo_data()
        sector_data = data.get(sector, data['other'])
        # Find matching month or closest
        ...
        return SectorAverages(**match, is_demo_data=True)
```

### Project Structure Notes

**Files to create:**
- `backend/app/data/demo_sector_averages.json` - Demo dataset
- `backend/app/services/cold_start.py` - Demo data provider
- `frontend/src/components/dashboard/DemoPreviewBadge.tsx` - Badge component

**Files to modify:**
- `backend/app/services/sector_aggregation.py` - Cold start integration
- `frontend/src/components/dashboard/PerformanceIndexCard.tsx` - Badge display

### Team Standards Compliance

- **Testing priority:** MEDIUM (UX enhancement for early adopters)
- **Definition of Done:** Demo data realistic, badge clearly visible
- **Code Review checklist:** No production DB records for demo data

### References

- [Source: docs/sprint-artifacts/tech-spec-epic-7.md#Story-7-6] - Acceptance criteria AC31-AC36
- [Source: docs/sprint-artifacts/tech-spec-epic-7.md#Cold-Start] - Cold start strategy
- [Source: docs/team-standards.md#Chilean-Localization] - Chilean business patterns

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
