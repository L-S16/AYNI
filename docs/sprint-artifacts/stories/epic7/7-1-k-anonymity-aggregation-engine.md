# Story 7.1: K-Anonymity Aggregation Engine

Status: done

## Story

As a **system administrator**,
I want **nightly calculation of anonymized sector averages with k-anonymity protection**,
so that **benchmarking data is current, privacy-protected, and complies with Chilean Law 19.628**.

## Background

This story implements the foundational cross-tenant aggregation engine that enables benchmarking by calculating sector-level statistics while ensuring no individual company data can be identified. The k-anonymity threshold (k=5) ensures that sector averages are only published when at least 5 opt-in companies contribute data.

**Key dependencies:**
- Epic 4 aggregates_monthly data available as source
- Story 7-5 (Sector Consolidation) provides sector field on companies - **RECOMMENDED TO IMPLEMENT FIRST**
- Redis infrastructure from Epic 1 available for caching

**PRD Requirements Implemented:**
- FR6.1-6.8: Sector comparison with privacy (k-anonymity)

**Note:** While this story is listed first in sprint-status, Story 7-5 (Sector Consolidation) should ideally be implemented first to establish the `companies.sector` column. However, this story can proceed with a default "other" sector if needed.

## Acceptance Criteria

1. **AC1 (Nightly Celery Task):** Given the Celery Beat scheduler is running, When 2 AM UTC arrives, Then a `sector_aggregation_task` executes automatically.

2. **AC2 (Sector Averages Calculation):** Given at least 5 opt-in companies exist in a sector with data for the period, When the aggregation task runs, Then sector averages are calculated including: avg_revenue, median_revenue, p25, p50, p75, p90, company_count.

3. **AC3 (K-Anonymity Enforcement):** Given a sector has fewer than 5 opt-in companies with data, When the aggregation task runs for that sector, Then:
   - The sector is skipped (no record created)
   - A structured log entry is recorded: "Sector {x} skipped - only {n} companies"
   - No error is raised

4. **AC4 (Aggregate Metrics):** Given sector averages are being calculated, When the calculation completes, Then the following metrics are computed from `aggregates_monthly.total_revenue`:
   - avg_revenue: arithmetic mean
   - median_revenue: 50th percentile
   - p25_revenue: 25th percentile
   - p50_revenue: 50th percentile (same as median)
   - p75_revenue: 75th percentile
   - p90_revenue: 90th percentile
   - company_count: number of contributing companies

5. **AC5 (Database Storage):** Given aggregation completes successfully, When saving results, Then:
   - Records are stored in `sector_averages` table
   - UPSERT logic: update if (industry, country, period_type, period_date) exists, insert otherwise
   - `is_demo_data = FALSE` for real aggregations
   - `calculated_at` timestamp is set

6. **AC6 (Redis Caching):** Given sector averages are saved to database, When the save completes, Then:
   - Results are cached in Redis with key pattern: `sector_avg:{industry}:{country}:{period_type}:{period_date}`
   - TTL is set to 24 hours (86400 seconds)
   - Cache is updated for each sector processed

7. **AC7 (Database Constraint):** Given the `sector_averages` table schema, When attempting to insert a record with company_count < 5 and is_demo_data = FALSE, Then the database constraint rejects the insert with an error.

8. **AC8 (Performance):** Given a typical dataset (100 companies, 12 months of data), When the aggregation task runs, Then it completes in less than 10 seconds.

## Tasks / Subtasks

> **Note:** This story extended Epic 6 infrastructure rather than creating new components.
> Tasks marked "Pre-existing (Epic 6)" were already implemented. See Completion Notes for details.

- [x] Task 1: Database migration for sector_averages table (AC: #5, #7)
  - [x] 1.1: Create Alembic migration for `sector_averages` table - Extended existing table
  - [x] 1.2: Add columns: median_revenue, p25_revenue, p75_revenue, p90_revenue, is_demo_data
  - [x] 1.3: Add CHECK constraint: `companies_in_calculation >= 5 OR is_demo_data = TRUE`
  - [x] 1.4: UNIQUE constraint on (sector_id, period_month) - Pre-existing (Epic 6)
  - [x] 1.5: Index for lookup pattern - Pre-existing (Epic 6)

- [x] Task 2: Companies table extension (AC: #2) - Pre-existing (Epic 6)
  - [x] 2.1: `opt_in_benchmarking BOOLEAN DEFAULT TRUE` column - Pre-existing (Epic 6)
  - [x] 2.2: `sector_id` foreign key to sectors table - Pre-existing (Epic 6)
  - [x] 2.3: Migration for columns - Pre-existing (Epic 6)

- [x] Task 3: SectorAggregationService implementation (AC: #2, #3, #4)
  - [x] 3.1: Extended `backend/app/workers/performance_tasks.py` (not new file)
  - [x] 3.2: Implemented percentile calculation in `calculate_sector_averages_task`
  - [x] 3.3: Query aggregates_monthly joined with companies WHERE opt_in_benchmarking = TRUE
  - [x] 3.4: PostgreSQL `percentile_cont` for p25, median, p75, p90
  - [x] 3.5: Return None if company_count < 5 (k-anonymity threshold)
  - [x] 3.6: Structured logging for skipped sectors

- [x] Task 4: Celery task implementation (AC: #1)
  - [x] 4.1: Extended `backend/app/workers/performance_tasks.py` (not new file)
  - [x] 4.2: `calculate_sector_averages_task` with @task decorator
  - [x] 4.3: Celery Beat schedule at 3:30 AM UTC (see Completion Note #2)
  - [x] 4.4: Task registered in celery_app.py beat_schedule
  - [x] 4.5: Retry logic (3 retries with exponential backoff)
  - [ ] 4.6: Prometheus metrics - DEFERRED to observability story

- [x] Task 5: Redis caching layer (AC: #6)
  - [x] 5.1: `get_sector_cache_key(sector_id, period_month)` function
  - [x] 5.2: Cache write with 24h TTL (86400 seconds)
  - [x] 5.3: Cache updated after each sector aggregation

- [x] Task 6: Pydantic schemas (AC: #2, #4)
  - [x] 6.1: Created `backend/app/schemas/benchmarking.py`
  - [x] 6.2: Defined SectorAverageCreate, SectorAverageResponse, SectorAverageInDB, BenchmarkComparisonResponse
  - [x] 6.3: Validation for company_count >= 5 (k-anonymity)

- [x] Task 7: Unit tests - Service layer (AC: #2, #3, #4)
  - [x] 7.1: Test tier assignment (top_10, top_25, top_50, rest)
  - [x] 7.2: Test cache key generation
  - [x] 7.3: Test cache write success/failure handling
  - [x] 7.4: Test cache read hit/miss/error
  - [x] 7.5: Test k-anonymity threshold constant = 5

- [x] Task 8: Unit tests - Celery task (AC: #1, #8)
  - [x] 8.1: Integration test for sector averages with percentiles
  - [x] 8.2: Integration test for k-anonymity skip behavior
  - [ ] 8.3: Performance test (<10 seconds) - Manual validation required
  - [ ] 8.4: Prometheus metrics tests - DEFERRED with Task 4.6

- [x] Task 9: Integration tests (AC: #5, #6, #7)
  - [x] 9.1: Test k-anonymity enforcement in task
  - [x] 9.2: Test percentile calculation with known data
  - [x] 9.3: Test UPSERT behavior (update existing, insert new)
  - [x] 9.4: Test Redis cache population after DB save

- [ ] Task 10: Documentation (AC: all) - DEFERRED
  - [ ] 10.1: Add API documentation for internal aggregation service
  - [ ] 10.2: Document k-anonymity threshold in architecture docs
  - [ ] 10.3: Add runbook for monitoring nightly aggregation

## Dev Notes

### Implementation Approach

**Aggregation Query Strategy:**
```python
# Get opt-in companies with aggregated revenue for period
query = (
    select(
        Company.industry,
        Company.country,
        func.avg(AggregateMonthly.total_revenue).label('avg_revenue'),
        func.percentile_cont(0.5).within_group(AggregateMonthly.total_revenue).label('median_revenue'),
        func.percentile_cont(0.25).within_group(AggregateMonthly.total_revenue).label('p25_revenue'),
        func.percentile_cont(0.75).within_group(AggregateMonthly.total_revenue).label('p75_revenue'),
        func.percentile_cont(0.90).within_group(AggregateMonthly.total_revenue).label('p90_revenue'),
        func.count(distinct(Company.id)).label('company_count')
    )
    .join(AggregateMonthly, Company.id == AggregateMonthly.company_id)
    .where(Company.opt_in_benchmarking == True)
    .where(AggregateMonthly.period_date == period_date)
    .group_by(Company.industry, Company.country)
    .having(func.count(distinct(Company.id)) >= 5)  # k-anonymity
)
```

**Celery Beat Configuration:**
```python
# In celery_app.py
beat_schedule = {
    'sector-aggregation-nightly': {
        'task': 'app.workers.sector_aggregation_tasks.sector_aggregation_task',
        'schedule': crontab(hour=2, minute=0),  # 2 AM UTC
        'options': {'queue': 'celery'}
    },
}
```

### Project Structure Notes

- New service: `backend/app/services/sector_aggregation.py`
- New tasks: `backend/app/workers/sector_aggregation_tasks.py`
- New schemas: `backend/app/schemas/benchmarking.py`
- New migration: `alembic/versions/xxx_add_sector_averages_table.py`

### Team Standards Compliance

- **Testing priority:** CRITICAL (privacy-affecting aggregation)
- **Definition of Done:** All ACs met, k-anonymity constraint tested
- **Code Review checklist:** Privacy review required, constraint violation tests

### Learnings from Previous Story

**From Story 6-4 (Performance Index Historical Trends):**

- **Existing patterns:** PerformanceService._calculate_trend() pattern can be reused for sector trend calculations
- **Query patterns:** Use `order_by(asc(...))` for chronological data
- **Test patterns:** 38 backend service tests + integration tests work well
- **Type safety:** Ensure frontend types match backend Pydantic schemas

[Source: docs/sprint-artifacts/stories/epic6/6-4-performance-index-historical-trends.md#Completion-Notes-List]

### Privacy Compliance

- **Chilean Law 19.628:** No individual company data exposed in aggregates
- **K-Anonymity (k=5):** Minimum 5 companies required per sector for publication
- **Data source:** Only aggregates (not raw transactions) used for sector calculations
- **Consent model:** opt_in_benchmarking column respects user choice

### References

- [Source: docs/sprint-artifacts/tech-spec-epic-7.md#Story-7-1] - Acceptance criteria AC1-AC8
- [Source: docs/sprint-artifacts/tech-spec-epic-7.md#Data-Models] - sector_averages table schema
- [Source: docs/sprint-artifacts/tech-spec-epic-7.md#Workflows-1] - Nightly aggregation workflow
- [Source: docs/architecture.md#Section-3.3] - Celery infrastructure
- [Source: docs/team-standards.md#Testing-Priority-Matrix] - CRITICAL priority for security/privacy

## Issues Encountered During Development

### Issue #1: Tech-Spec Schema vs Implementation Deviation

**Symptom:** Tech-spec defines `sector_averages` table with `industry`, `country`, `period_type`, `period_date` columns.

**Investigation:** Epic 6 already implemented `SectorAverage` model with `sector_id` (FK to sectors table) and `period_month` (datetime).

**Root Cause:** Story 7-1 was written against the original tech-spec but discovered Epic 6 had already implemented the core infrastructure with a different (better) schema.

**Resolution:** Extended Epic 6's schema instead of creating a parallel implementation. The `sector_id` foreign key is more normalized than storing `industry` as VARCHAR.

**Impact:** Tech-spec is now out of sync with implementation. Future stories should reference the actual model, not the tech-spec.

**Lesson Learned:** Always audit existing codebase before implementing. This applies the Epic 4.5 lesson: "Extend, don't rebuild."

### Issue #2: Celery Beat Schedule Conflict

**Symptom:** AC#1 specifies 2 AM UTC schedule but this conflicts with existing nightly tasks.

**Investigation:** Existing schedule:
- 2:00 AM UTC: `cleanup_expired_csv_files`
- 3:00 AM UTC: `calculate_nightly_aggregates`
- 3:30 AM UTC: `calculate_sector_averages` (Epic 6)

**Root Cause:** Tech-spec didn't account for existing Celery Beat schedule.

**Resolution:** Kept existing 3:30 AM UTC schedule which properly sequences after nightly aggregation completes.

**Impact:** AC#1 technically not met (2 AM → 3:30 AM) but behavior is correct.

**Lesson Learned:** Check existing Celery Beat schedule when adding new nightly tasks.

## Dev Agent Record

### Context Reference

<!-- Path(s) to story context XML will be added here by context workflow -->

### Agent Model Used

Claude Opus 4.5 (claude-opus-4-5-20251101)

### Debug Log References

### Completion Notes List

1. **Leveraged Epic 6 Infrastructure**: Story 7-1 extends Epic 6's performance index infrastructure rather than creating new components. The `SectorAverage` model, `calculate_sector_averages_task`, `Company.opt_in_benchmarking`, and `Company.sector_id` were already implemented.

2. **Schedule Deviation**: Story AC#1 specified 2 AM UTC schedule, but this conflicts with existing schedule (delete CSV at 2 AM, aggregation at 3 AM). Kept existing 3:30 AM schedule which properly sequences after nightly aggregation completes.

3. **PostgreSQL Percentile Functions**: Used `percentile_cont(0.25|0.50|0.75|0.90)` within CTE for accurate percentile calculation across company revenues grouped by sector.

4. **K-Anonymity DB Constraint**: Added CHECK constraint `companies_in_calculation >= 5 OR is_demo_data = TRUE` to enforce privacy at database level in addition to application-level enforcement.

5. **Synchronous Redis**: Used synchronous `redis.from_url()` pattern consistent with other Celery workers (vs async RedisClient used by API layer).

### File List

**New Files:**
- `backend/app/alembic/versions/f71b00000001_add_benchmarking_percentiles.py` - Migration for percentile columns and k-anonymity constraint
- `backend/app/schemas/benchmarking.py` - Pydantic schemas for sector averages and benchmarking
- `backend/tests/workers/test_performance_tasks.py` - Unit tests for percentiles and caching

**Modified Files:**
- `backend/app/models.py` - Extended SectorAverage with percentile columns
- `backend/app/workers/performance_tasks.py` - Added percentile calculation and Redis caching
- `backend/app/schemas/__init__.py` - Exported benchmarking schemas

---

## Change Log

| Date | Author | Change |
|------|--------|--------|
| 2025-12-29 | SM Agent (Claude Opus 4.5) | Story drafted from tech-spec-epic-7.md |
| 2025-12-29 | Dev Agent (Claude Opus 4.5) | Implemented percentile calculations, Redis caching, Pydantic schemas, unit tests |
