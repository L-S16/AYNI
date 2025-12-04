# Story 4.5: Remaining Tasks for Next Dev Session

**Status**: Backend 100% complete (Tasks 1-13, 15 done)
**Completion**: ~72% complete (13/18 tasks done)
**Remaining**: Frontend component, tests (CRITICAL), observability

**Last Updated**: 2025-11-26 (Session 1)

## Completed Work (Session 1 - 2025-11-26)

### ✅ Tasks 12, 13, 15: Redis Progress, Aggregation, Completeness Score
**Completed and committed:** Commit `48f5a2f`

**Task 12: Redis Progress Tracking (AC#3)**
- ✅ Added Redis client initialization in tasks.py and data.py
- ✅ Real-time progress updates after each 1,000-row batch
- ✅ Progress data: progress_pct, rows_processed, rows_total, estimated_remaining_seconds
- ✅ Status endpoint reads from Redis cache for in-progress uploads
- ✅ Redis keys cleared on completion/failure (1h TTL)
- **Files:** `backend/app/workers/tasks.py`, `backend/app/api/routes/data.py`

**Task 15: Completeness Score Calculation (AC#4)**
- ✅ Replaced hardcoded 100.0% with actual calculation
- ✅ Samples up to 1,000 transactions for performance
- ✅ Checks 8 optional fields
- ✅ Returns percentage of optional fields populated
- **Files:** `backend/app/workers/tasks.py`

**Task 13: Aggregation Service Placeholder (AC#2)**
- ✅ Created aggregation_service.py placeholder for Story 4.6
- ✅ Integrated into Celery task with error handling
- ✅ Logs aggregation trigger without failing upload
- **Files:** `backend/app/services/aggregation_service.py` (NEW)

## Completed Work (Previous Session)

### ✅ Tasks 1-11: Backend Core Processing
All completed and committed in commits:
- `0451431` - Migration files and model updates
- `6a9f2e2` - CSV processing implementation with UPSERT/Skip

**Files Created/Modified:**
- [backend/app/alembic/versions/c1fabbc3e525_add_uploads_table.py](../../../backend/app/alembic/versions/c1fabbc3e525_add_uploads_table.py)
- [backend/app/alembic/versions/e7fd77515d5e_add_csv_upload_fields_to_transactions_.py](../../../backend/app/alembic/versions/e7fd77515d5e_add_csv_upload_fields_to_transactions_.py)
- [backend/app/models.py](../../../backend/app/models.py) - Added Upload model with JSON configs
- [backend/app/api/routes/data.py](../../../backend/app/api/routes/data.py) - Added /upload and /status endpoints
- [backend/app/schemas/data.py](../../../backend/app/schemas/data.py) - Added Upload/Status schemas
- [backend/app/workers/tasks.py](../../../backend/app/workers/tasks.py) - Implemented process_csv_task

**Key Features Implemented:**
- ✅ Uploads table with JSON mapping_config and format_config columns
- ✅ Transactions table with CSV upload fields and UNIQUE constraint
- ✅ Upload endpoint with company-level concurrency check
- ✅ Status polling endpoint
- ✅ CSV column mapping using mapping_config (reverse mapping)
- ✅ Format parsing with FormatDetector (Chilean vs US)
- ✅ PostgreSQL UPSERT for Replace mode (`ON CONFLICT DO UPDATE SET`)
- ✅ PostgreSQL Skip for Append mode (`ON CONFLICT DO NOTHING`)
- ✅ Batch processing (1,000 rows per batch)
- ✅ Quality score calculation (EXCELLENT/GOOD/FAIR/POOR)
- ✅ RLS policies on both tables

## Remaining Tasks (5 tasks = 28%)

### ~~Task 12: Implement Redis Progress Tracking (AC#3)~~ ✅ COMPLETE

See "Completed Work (Session 1)" above.

---

### Task 14: Build ProcessingStatus Frontend Component (AC#3, #4, #5)
**Priority**: HIGH (now top priority)
**Estimated Effort**: 4-6 hours
**Status**: NOT STARTED

This task was previously Task 14, now promoted to next priority after Task 12 completion.

**Location**: Create `frontend/src/components/upload/ProcessingStatus.tsx`

**Implementation**: See detailed implementation steps below in original Task 14 section.

---

### ~~Task 13: Implement gabeda_core Integration Placeholder (AC#2)~~ ✅ COMPLETE

See "Completed Work (Session 1)" above.

---

### ~~Task 15: Calculate Completeness Score (AC#4)~~ ✅ COMPLETE

See "Completed Work (Session 1)" above.

---

### Task 16 (CRITICAL): Write Backend Unit and Integration Tests (AC: all)
**Priority**: HIGH
**Estimated Effort**: 2-3 hours
**AC**: AC#3 (Real-time progress updates)

**Location**: [backend/app/workers/tasks.py:600-606](../../../backend/app/workers/tasks.py#L600-L606)

**Current State**: TODO comment at line 600-606:
```python
# TODO: Track progress in Redis for status polling (AC#3)
# redis_client.set(f"upload:{upload_id}:progress", json.dumps({
#     "progress_pct": progress_pct,
#     "rows_processed": rows_processed,
#     "rows_total": total_rows,
#     "estimated_remaining_seconds": estimated_remaining_seconds
# }), ex=3600)
```

**Implementation Steps:**
1. Initialize Redis client in tasks.py (import from app.core.redis_client)
2. After each batch (every 1,000 rows), update Redis with:
   - `progress_pct = (rows_processed / total_rows) * 100`
   - `rows_processed`, `rows_total`
   - `estimated_remaining_seconds = (total_rows - rows_processed) * avg_time_per_row`
3. Set key with 1 hour expiration: `ex=3600`
4. Update status endpoint to read from Redis cache before querying database
5. Clear Redis key when status changes to "completed" or "failed"

**Code Example:**
```python
# In tasks.py after batch insert
from app.core.redis_client import redis_client
import json

# Calculate progress
progress_pct = (rows_processed / total_rows) * 100 if total_rows > 0 else 0
elapsed_seconds = (datetime.utcnow() - start_time).total_seconds()
avg_time_per_row = elapsed_seconds / rows_processed if rows_processed > 0 else 0
estimated_remaining_seconds = int((total_rows - rows_processed) * avg_time_per_row)

# Store in Redis
redis_client.set(
    f"upload:{upload_id}:progress",
    json.dumps({
        "progress_pct": round(progress_pct, 1),
        "rows_processed": rows_processed,
        "rows_total": total_rows,
        "estimated_remaining_seconds": estimated_remaining_seconds
    }),
    ex=3600  # Expire in 1 hour
)
```

**In status endpoint (data.py):**
```python
# Check Redis cache first
cache_key = f"upload:{upload_id}:progress"
cached_progress = redis_client.get(cache_key)
if cached_progress and upload.status in [UploadStatus.PROCESSING, UploadStatus.VALIDATING]:
    progress_data = json.loads(cached_progress)
    response_data.progress_pct = progress_data.get("progress_pct")
    response_data.estimated_remaining_seconds = progress_data.get("estimated_remaining_seconds")
```

**Testing:**
- Unit test: Verify Redis key is set after batch insert
- Integration test: Poll status endpoint during processing, verify progress updates

---

### Task 13: Implement gabeda_core Integration (AC#2)
**Priority**: HIGH
**Estimated Effort**: 3-4 hours
**AC**: AC#2 (Trigger aggregation pipeline)

**Location**: [backend/app/workers/tasks.py:705-707](../../../backend/app/workers/tasks.py#L705-L707)

**Current State**: TODO comment at line 705-707:
```python
# TODO: Trigger aggregation pipeline (Story 4.6)
# from app.services.aggregation_service import trigger_aggregation
# trigger_aggregation(company_id, location_id)
```

**Implementation Steps:**
1. Check if `aggregation_service.py` exists in Story 4.6 work
2. If not, create placeholder service that logs the trigger
3. Update upload status to "aggregating" before triggering
4. Call aggregation service with company_id and location_id
5. Handle gabeda_core exceptions gracefully
6. Update aggregated_at timestamp after completion
7. Log aggregation duration

**Code Example:**
```python
# After successful transaction inserts
try:
    # Update status to aggregating
    upload.status = UploadStatus.AGGREGATING
    session.commit()

    # Trigger aggregation pipeline
    from app.services.aggregation_service import trigger_aggregation
    aggregation_start = datetime.utcnow()

    trigger_aggregation(company_id=upload.company_id, location_id=upload.location_id)

    aggregation_duration_ms = int((datetime.utcnow() - aggregation_start).total_seconds() * 1000)
    logger.info(f"Aggregation completed in {aggregation_duration_ms}ms for upload {upload_id}")

    upload.aggregated_at = datetime.utcnow()

except Exception as e:
    logger.error(f"Aggregation failed for upload {upload_id}: {str(e)}")
    # Continue to mark upload as completed even if aggregation fails
    # Aggregation can be re-run manually or via scheduled job
```

**Note**: If Story 4.6 is not yet implemented, create a minimal placeholder:
```python
# backend/app/services/aggregation_service.py
import logging

logger = logging.getLogger(__name__)

def trigger_aggregation(company_id: int, location_id: int) -> None:
    """
    Placeholder for aggregation pipeline (Story 4.6).
    Logs the trigger event for now.
    """
    logger.info(f"Aggregation triggered for company_id={company_id}, location_id={location_id}")
    # TODO: Implement actual aggregation logic in Story 4.6
    pass
```

**Testing:**
- Unit test: Verify aggregation service is called after successful insert
- Unit test: Verify aggregation failure doesn't fail entire upload
- Integration test: Check aggregated_at timestamp is set

---

### Task 14: Build ProcessingStatus Frontend Component (AC#3, #4, #5)
**Priority**: HIGH
**Estimated Effort**: 4-6 hours
**AC**: AC#3, AC#4, AC#5 (Progress UI, success state, error state)

**Location**: Create new file `frontend/src/components/upload/ProcessingStatus.tsx`

**Implementation Steps:**
1. Create ProcessingStatus.tsx component
2. Implement polling with useQuery (refetchInterval=2000ms)
3. Build progress bar UI (0-100%)
4. Show processing states: pending, validating, processing, aggregating, completed, failed
5. Display rows_processed / rows_total
6. Show estimated time remaining
7. Add "Cancel Upload" button (future: marks task for cancellation)
8. Show success animation on completion
9. Show error details on failure with "Download Error Report" button
10. Add "View Dashboard →" button on success
11. Show quality score badge on completion
12. Implement toast notification on completion

**Code Structure:**
```typescript
// frontend/src/components/upload/ProcessingStatus.tsx
import { useQuery } from '@tanstack/react-query';
import { getUploadStatus } from '@/api/data';
import { UploadStatus, ProcessingStatusData } from '@/types/upload';

interface ProcessingStatusProps {
  uploadId: number;
  onComplete?: () => void;
  onError?: (error: string) => void;
}

export const ProcessingStatus = ({ uploadId, onComplete, onError }: ProcessingStatusProps) => {
  // Poll status every 2 seconds while processing
  const { data, isLoading } = useQuery({
    queryKey: ['uploadStatus', uploadId],
    queryFn: () => getUploadStatus(uploadId),
    refetchInterval: (data) => {
      const status = data?.data?.status;
      return ['pending', 'validating', 'processing', 'aggregating'].includes(status)
        ? 2000
        : false;
    },
    onSuccess: (data) => {
      if (data.data.status === 'completed') {
        onComplete?.();
        // Show toast notification
      } else if (data.data.status === 'failed') {
        onError?.(data.data.error_log || 'Processing failed');
      }
    }
  });

  const status = data?.data?.status;
  const progressPct = data?.data?.progress_pct || 0;
  const rowsProcessed = data?.data?.rows_processed || 0;
  const rowsTotal = data?.data?.rows_total || 0;
  const qualityScore = data?.data?.quality_score;

  if (isLoading) return <div>Loading status...</div>;

  return (
    <div className="processing-status">
      {/* Progress Bar */}
      {status !== 'completed' && status !== 'failed' && (
        <div className="progress-container">
          <div className="progress-bar" style={{ width: `${progressPct}%` }} />
          <span>{progressPct.toFixed(1)}%</span>
        </div>
      )}

      {/* Status Message */}
      <div className="status-message">
        {getStatusMessage(status, rowsProcessed, rowsTotal)}
      </div>

      {/* Success State */}
      {status === 'completed' && (
        <div className="success-state">
          <CheckCircleIcon className="success-icon" />
          <p>✓ Data uploaded successfully!</p>
          <p>{rowsProcessed.toLocaleString()} transactions processed</p>
          {qualityScore && (
            <div className="quality-badge">
              Data Quality: {getQualityLabel(qualityScore)}
            </div>
          )}
          <button onClick={() => window.location.href = '/dashboard'}>
            View Dashboard →
          </button>
        </div>
      )}

      {/* Error State */}
      {status === 'failed' && (
        <div className="error-state">
          <XCircleIcon className="error-icon" />
          <p>Processing failed</p>
          <button onClick={() => downloadErrorReport(uploadId)}>
            Download Error Report
          </button>
          <button onClick={() => retryUpload()}>
            Retry Upload
          </button>
        </div>
      )}
    </div>
  );
};

function getStatusMessage(status: UploadStatus, processed: number, total: number): string {
  const messages = {
    pending: 'Esperando procesamiento...',
    validating: 'Validando datos...',
    processing: `Procesando ${processed.toLocaleString()} de ${total.toLocaleString()} transacciones...`,
    aggregating: 'Calculando métricas agregadas...',
    completed: '¡Datos subidos exitosamente!',
    failed: 'Procesamiento falló'
  };
  return messages[status] || 'Unknown status';
}

function getQualityLabel(score: string): string {
  const labels = {
    EXCELLENT: 'Excellent (>95%)',
    GOOD: 'Good (85-95%)',
    FAIR: 'Fair (70-85%)',
    POOR: 'Poor (<70%)'
  };
  return labels[score] || score;
}
```

**API Integration:**
```typescript
// frontend/src/api/data.ts
export async function getUploadStatus(uploadId: number): Promise<ProcessingStatusResponse> {
  const response = await fetch(`/api/v1/data/status/${uploadId}`, {
    headers: {
      Authorization: `Bearer ${getToken()}`
    }
  });
  return response.json();
}
```

**Testing:**
- Component test: ProcessingStatus renders progress bar
- Component test: ProcessingStatus shows success state
- Component test: ProcessingStatus shows error state
- Component test: Polling starts and stops correctly
- Component test: Quality score badge renders
- E2E test: Upload CSV → processing completes → dashboard shows data

---

### Task 15: Calculate Completeness Score (AC#4)
**Priority**: MEDIUM
**Estimated Effort**: 1 hour
**AC**: AC#4 (Quality metrics)

**Location**: [backend/app/workers/tasks.py:686-688](../../../backend/app/workers/tasks.py#L686-L688)

**Current State**: Hardcoded to 100.0:
```python
# TODO: Calculate based on optional fields
completeness_score = Decimal("100.0")
```

**Implementation:**
```python
# Calculate completeness score based on optional fields populated
optional_fields = ['trans_type', 'customer_id', 'description', 'category',
                   'unit_type', 'stock_level', 'cost_unit', 'cost_total']

total_optional_fields = len(optional_fields) * rows_processed
populated_optional_fields = 0

for transaction in transactions_to_insert:
    for field in optional_fields:
        if getattr(transaction, field, None) is not None:
            populated_optional_fields += 1

completeness_score = Decimal(str(
    (populated_optional_fields / total_optional_fields * 100) if total_optional_fields > 0 else 100.0
))
```

**Testing:**
- Unit test: Completeness score = 100% when all optional fields populated
- Unit test: Completeness score = 0% when no optional fields populated
- Unit test: Completeness score = 50% when half optional fields populated

---

### Task 16: Write Backend Unit and Integration Tests (AC: all)
**Priority**: CRITICAL
**Estimated Effort**: 6-8 hours
**AC**: All acceptance criteria

**Location**: Create new file `backend/tests/workers/test_csv_processing.py`

**Test Cases (12 tests):**

1. **test_process_csv_task_with_1000_rows** - Verify all rows inserted
2. **test_replace_mode_deletes_existing** - Verify UPSERT behavior
3. **test_append_mode_skips_duplicates** - Verify Skip behavior
4. **test_duplicate_constraint_prevents_duplicates** - Database constraint test
5. **test_calculate_inferable_fields** - Margin, unit prices calculated correctly
6. **test_task_retry_on_transient_error** - Retry 3 times with exponential backoff
7. **test_upload_endpoint_returns_task_id** - POST /upload integration test
8. **test_status_endpoint_returns_progress** - GET /status integration test
9. **test_demo_company_blocked** - Demo company check
10. **test_rls_isolation** - User cannot process data for other tenants
11. **test_performance_100k_rows** - 100K rows in <2 minutes
12. **test_celery_task_executes** - Task executes in worker

**Example Test Structure:**
```python
# backend/tests/workers/test_csv_processing.py
import pytest
from app.workers.tasks import process_csv_task
from app.models import Upload, Transaction, UploadStatus, UploadMode
from datetime import datetime

@pytest.fixture
def sample_csv_file(tmp_path):
    """Create a sample CSV file with 1000 rows."""
    csv_path = tmp_path / "sample.csv"
    with open(csv_path, 'w') as f:
        f.write("Fecha,ID Transacción,Producto,Cantidad,Precio Total\n")
        for i in range(1000):
            f.write(f"01/01/2025,TX{i:05d},PROD{i%100:03d},10,25000\n")
    return csv_path

def test_process_csv_task_with_1000_rows(session, sample_csv_file):
    """Test CSV processing with 1000 rows - all should be inserted."""
    # Create upload record
    upload = Upload(
        company_id=1,
        location_id=1,
        user_id="test-user-id",
        file_name="sample.csv",
        file_path=str(sample_csv_file),
        mode=UploadMode.REPLACE,
        status=UploadStatus.PENDING,
        mapping_config={
            "Fecha": "transaction_dt",
            "ID Transacción": "transaction_id",
            "Producto": "product_id",
            "Cantidad": "quantity",
            "Precio Total": "price_total"
        },
        format_config={
            "number_format": "chilean",
            "date_format": "DD/MM/YYYY"
        }
    )
    session.add(upload)
    session.commit()

    # Execute task
    result = process_csv_task(upload.id)

    # Verify results
    assert result["status"] == "completed"
    assert result["rows_processed"] == 1000
    assert result["rows_rejected"] == 0

    # Verify database
    session.refresh(upload)
    assert upload.status == UploadStatus.COMPLETED
    assert upload.rows_processed == 1000

    # Verify transactions inserted
    transactions = session.query(Transaction).filter(
        Transaction.company_id == 1,
        Transaction.upload_id == upload.id
    ).all()
    assert len(transactions) == 1000
```

**Testing Priority (from TESTING_PRIORITY_MATRIX.md):**
- **CRITICAL**: RLS isolation, demo company block, Replace mode atomicity, duplicate prevention
- **HIGH**: CSV processing task, batch inserts, status polling, error handling
- **MEDIUM**: Progress tracking, quality metrics, retry logic

---

### Task 17: Write Frontend Component and E2E Tests (AC#3, #4, #5)
**Priority**: HIGH
**Estimated Effort**: 4-5 hours
**AC**: AC#3, AC#4, AC#5

**Location**: Create new files:
- `frontend/src/components/upload/__tests__/ProcessingStatus.test.tsx`
- `frontend/e2e/upload-processing.spec.ts`

**Component Tests (7 tests):**

1. **test_renders_progress_bar** - Progress bar displays correct percentage
2. **test_shows_success_state** - Success animation and message shown
3. **test_shows_error_state** - Error message and retry button shown
4. **test_polling_starts_and_stops** - Polling starts when processing, stops when complete
5. **test_cancel_button_triggers_cancellation** - Cancel button calls cancel API
6. **test_quality_score_badge_renders** - Quality badge shows correct score
7. **test_view_dashboard_button_redirects** - Dashboard button navigates to /dashboard

**E2E Tests (2 tests):**

1. **test_upload_csv_processing_completes** - Full flow: upload → processing → dashboard
2. **test_upload_fails_retry_works** - Error handling: upload fails → retry → success

**Example E2E Test:**
```typescript
// frontend/e2e/upload-processing.spec.ts
import { test, expect } from '@playwright/test';

test('upload CSV → processing completes → dashboard shows data', async ({ page }) => {
  // Login
  await page.goto('/login');
  await page.fill('input[name="email"]', 'test@example.com');
  await page.fill('input[name="password"]', 'password123');
  await page.click('button[type="submit"]');

  // Navigate to upload page
  await page.goto('/upload');

  // Upload CSV file
  const fileInput = page.locator('input[type="file"]');
  await fileInput.setInputFiles('tests/fixtures/sample-1000-rows.csv');

  // Configure mapping (assuming already configured in previous steps)
  await page.click('button:has-text("Continue to Processing")');

  // Verify processing status component appears
  await expect(page.locator('.processing-status')).toBeVisible();
  await expect(page.locator('.progress-bar')).toBeVisible();

  // Wait for processing to complete (max 30 seconds)
  await expect(page.locator('.success-state')).toBeVisible({ timeout: 30000 });

  // Verify success message
  await expect(page.locator('text=Data uploaded successfully')).toBeVisible();

  // Click "View Dashboard" button
  await page.click('button:has-text("View Dashboard")');

  // Verify redirected to dashboard
  await expect(page).toHaveURL('/dashboard');

  // Verify data is visible in dashboard
  await expect(page.locator('text=1,000 transactions')).toBeVisible();
});
```

---

### Task 18: Add Observability and Monitoring (AC#10)
**Priority**: MEDIUM
**Estimated Effort**: 3-4 hours
**AC**: AC#10 (Logging, metrics, alerts)

**Implementation Steps:**

1. **Structured Logging** - Add logging at key processing events:
```python
# In tasks.py
import logging
import structlog

logger = structlog.get_logger(__name__)

# Log upload started
logger.info("upload_started",
    upload_id=upload_id,
    company_id=upload.company_id,
    user_id=str(upload.user_id),
    file_name=upload.file_name,
    rows_total=total_rows,
    mode=upload.mode.value
)

# Log batch completed
logger.info("batch_completed",
    upload_id=upload_id,
    rows_processed=rows_processed,
    rows_total=total_rows,
    progress_pct=progress_pct
)

# Log upload completed
logger.info("upload_completed",
    upload_id=upload_id,
    rows_processed=rows_processed,
    rows_rejected=rows_rejected,
    processing_time_ms=processing_time_ms,
    quality_score=quality_score.value
)
```

2. **Prometheus Metrics** - Add counters and histograms:
```python
# In tasks.py
from prometheus_client import Counter, Histogram

uploads_total = Counter('uploads_total', 'Total uploads processed', ['status', 'mode'])
rows_processed_total = Counter('rows_processed_total', 'Total rows processed')
upload_processing_duration = Histogram('upload_processing_duration_seconds',
                                       'Upload processing duration in seconds')

# Track metrics
with upload_processing_duration.time():
    # Process upload
    pass

uploads_total.labels(status='completed', mode='replace').inc()
rows_processed_total.inc(rows_processed)
```

3. **Alerts Configuration** - Document alert rules:
```yaml
# docs/devops/monitoring/alert-rules.yaml
groups:
  - name: csv_processing_alerts
    rules:
      - alert: UploadQueueBacklog
        expr: celery_queue_length{queue="celery"} > 50
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "CSV upload queue has backlog of {{ $value }} tasks"

      - alert: UploadFailureRateHigh
        expr: rate(uploads_total{status="failed"}[5m]) > 0.1
        for: 10m
        labels:
          severity: critical
        annotations:
          summary: "Upload failure rate above 10%"
```

**Testing:**
- Verify logs are structured JSON
- Verify metrics are exposed on /metrics endpoint
- Simulate failure scenarios to test alerts

---

## Implementation Order Recommendation

Based on dependencies and priorities:

1. **Task 12: Redis Progress Tracking** (2-3 hours)
   - Required for Task 14 (frontend polling)
   - Relatively isolated, no dependencies

2. **Task 15: Completeness Score** (1 hour)
   - Quick win, improves quality metrics
   - No dependencies

3. **Task 16: Backend Unit/Integration Tests** (6-8 hours)
   - CRITICAL priority
   - Validates all existing backend work
   - Should be done before frontend work

4. **Task 14: ProcessingStatus Frontend Component** (4-6 hours)
   - Depends on Task 12 (Redis progress)
   - Main user-facing feature

5. **Task 17: Frontend E2E Tests** (4-5 hours)
   - Depends on Task 14 (frontend component)
   - Validates end-to-end flow

6. **Task 13: gabeda_core Integration** (3-4 hours)
   - May depend on Story 4.6 work
   - Can be stubbed with placeholder for now

7. **Task 18: Observability** (3-4 hours)
   - Nice-to-have, can be done last
   - Production readiness requirement

**Total Estimated Effort**: 24-31 hours (~3-4 days of focused work)

---

## Key Reminders from Story 4-2 Code Review

**Must Avoid:**
- ❌ Do NOT leave files untracked in git
- ❌ Do NOT skip E2E tests
- ❌ Do NOT implement UI-only features without backend logic
- ❌ Do NOT skip DoD checklist items

**Must Do:**
- ✅ Commit all files as you create them
- ✅ Write E2E tests alongside implementation
- ✅ Verify all ACs are fully implemented (backend + frontend)
- ✅ Complete DoD checklist before marking review-ready
- ✅ Run all tests and verify passage before review

---

## Definition of Done Checklist

- [ ] All acceptance criteria fully implemented (backend + frontend)
- [ ] Backend unit tests written and passing (70%+ coverage)
- [ ] Frontend component tests written and passing (70%+ coverage)
- [ ] E2E tests written and passing (minimum 2 tests)
- [ ] All files committed to git (no untracked files)
- [ ] Pre-commit hooks pass (ruff, mypy, eslint)
- [ ] Manual testing performed on dev environment
- [ ] Code review requested with senior dev
- [ ] Documentation updated (API docs, architecture docs)
- [ ] Performance benchmarks met (100K rows <2min)
- [ ] Security checklist completed (RLS, rate limiting, validation)

---

## References

- **Story File**: [4-5-transactions-table-data-import.md](4-5-transactions-table-data-import.md)
- **Tech Spec**: [tech-spec-epic-4.md](tech-spec-epic-4.md)
- **Testing Matrix**: [TESTING_PRIORITY_MATRIX.md](../../devops/testing/TESTING_PRIORITY_MATRIX.md)
- **Architecture**: [architecture.md](../../architecture.md)

---

**Generated**: 2025-11-26
**Session**: Story 4.5 continuation after core backend completion
