# Story 3.7: Data Retention & Privacy Compliance Display

Status: drafted

## Story

As a **company owner**,
I want to understand how my data is stored and retained,
so that I'm confident the platform complies with Chilean data protection laws.

## Acceptance Criteria

### AC#1: Data & Privacy Section in Settings

**Given** I am reviewing company settings (Owner role)
**When** I navigate to Settings → Data & Privacy tab
**Then** I see clear explanation of data handling:
- "CSV files deleted after 15 days"
- "Processed transaction data retained indefinitely (anonymized)"
- "PII removed during processing"
- "Data localization: Chile (if applicable)"

### AC#2: Data Processing Timeline Visualization

**Given** I am viewing the Data & Privacy section
**When** I see the data processing timeline
**Then** the visualization shows:
- **Upload** → CSV file uploaded
- **Process** (15 days) → Data extracted and anonymized
- **Delete CSV** → Original file removed
- **Retain aggregated data** → Anonymized metrics kept indefinitely

**And** the timeline is visually clear (icons, arrows, or step-by-step diagram)

### AC#3: Company Data Export (GDPR-like Export)

**Given** I am viewing the Data & Privacy section
**When** I click "Export My Company Data"
**Then**:
- Backend generates ZIP file containing:
  - `company.json` - Company metadata
  - `locations.json` - All locations
  - `transactions.json` - All processed transactions (anonymized)
  - `aggregates.json` - All calculated aggregates
- ZIP file is downloadable via browser
- Export completes within 30 seconds for companies with <50k transactions

### AC#4: Full Company Deletion with Confirmation

**Given** I am viewing the Data & Privacy section
**When** I click "Delete Company Permanently"
**Then**:
- Confirmation modal appears with warning: "This cannot be undone. All data will be permanently deleted."
- User must type company name to confirm
- On confirmation, backend performs soft delete with cascade:
  - Mark `company.deleted_at = NOW()`
  - Cascade to `locations`, `transactions`, `aggregates`
  - Remove from `user_companies` junction table
- User is logged out and redirected to dashboard or onboarding
- Deleted company no longer appears in company switcher

### AC#5: Privacy Policy Links

**Given** I am viewing the Data & Privacy section
**When** I scroll to the bottom of the page
**Then** I see links to:
- Chilean Data Protection Law 19.628 compliance statement
- Data processor classification explanation (roles and responsibilities)
- Privacy policy (if separate document exists)

## Tasks / Subtasks

### Task 1: Backend - Company Data Export Endpoint (AC: #3)
- [ ] Create `backend/app/api/v1/endpoints/companies.py` export endpoint
  - [ ] Add `GET /api/v1/companies/{company_id}/export` route
  - [ ] Owner-only authorization (check `current_user.role == UserRole.OWNER`)
  - [ ] Query all company data:
    - [ ] Company metadata
    - [ ] All locations
    - [ ] All transactions (anonymized - remove customer PII if present)
    - [ ] All aggregates (hourly, daily, monthly, yearly)
  - [ ] Generate JSON files for each data type
  - [ ] Create ZIP archive using Python `zipfile` module
  - [ ] Return `FileResponse` with content-disposition header
  - [ ] Add timeout protection (30-second limit for large exports)
- [ ] Create response schema in `backend/app/schemas/company.py`:
  ```python
  class CompanyExportResponse(BaseModel):
      filename: str
      size_bytes: int
      generated_at: datetime
  ```

### Task 2: Backend - Company Deletion Endpoint (AC: #4)
- [ ] Add `DELETE /api/v1/companies/{company_id}` route in `backend/app/api/v1/endpoints/companies.py`
  - [ ] Owner-only authorization
  - [ ] Request body requires `confirmation_name: str` matching company name
  - [ ] Validation: `if company.name != confirmation_name: raise HTTPException(400, "Company name mismatch")`
  - [ ] Soft delete logic:
    - [ ] Set `company.deleted_at = NOW()`
    - [ ] RLS cascade handles related records (locations, transactions, aggregates)
    - [ ] Remove from `user_companies` junction table
  - [ ] Log deletion event: `logger.info(f"Company {company_id} deleted by user {user_id}")`
  - [ ] Return 204 No Content
- [ ] Add Alembic migration to add `deleted_at` column to `companies` table
  ```sql
  ALTER TABLE companies ADD COLUMN deleted_at TIMESTAMP NULL;
  CREATE INDEX idx_companies_deleted_at ON companies(deleted_at) WHERE deleted_at IS NOT NULL;
  ```

### Task 3: Backend - CSV Deletion Scheduled Task (AC: #1)
- [ ] Create Celery task in `backend/app/workers/tasks.py`
  - [ ] Task: `delete_old_csv_files()`
  - [ ] Query: Find all CSV files older than 15 days
  - [ ] Delete files from filesystem (if stored locally) or object storage (if S3/Railway storage)
  - [ ] Log deletion: `logger.info(f"Deleted {count} CSV files older than 15 days")`
- [ ] Schedule task with Celery Beat (daily at 2 AM)
  ```python
  app.conf.beat_schedule = {
      'delete-old-csvs': {
          'task': 'app.workers.tasks.delete_old_csv_files',
          'schedule': crontab(hour=2, minute=0),
      },
  }
  ```

### Task 4: Frontend - Data & Privacy Page Component (AC: #1, #2, #5)
- [ ] Create `frontend/src/pages/Settings.tsx` (if doesn't exist)
  - [ ] Add tab navigation: Company, Locations, **Data & Privacy**
  - [ ] Use react-router-dom for tab routing: `/settings/data-privacy`
- [ ] Create `frontend/src/components/settings/DataPrivacy.tsx`
  - [ ] **Section 1: Data Retention Policy**
    - [ ] Heading: "How We Handle Your Data"
    - [ ] Bullet points:
      - [ ] "CSV files are automatically deleted 15 days after upload"
      - [ ] "Processed transaction data is retained indefinitely (anonymized)"
      - [ ] "Personally Identifiable Information (PII) is removed during processing"
      - [ ] "Data is stored in compliance with Chilean regulations"
  - [ ] **Section 2: Data Processing Timeline**
    - [ ] Create `DataProcessingTimeline.tsx` component
    - [ ] Visual: 4-step timeline with icons
    - [ ] Steps:
      1. Upload (cloud upload icon)
      2. Process for 15 days (processing icon)
      3. Delete CSV (trash icon)
      4. Retain aggregated data (database icon)
    - [ ] Use Tailwind CSS for styling (responsive, mobile-friendly)
  - [ ] **Section 3: Privacy Links**
    - [ ] Link to Chilean Data Protection Law 19.628 (external link)
    - [ ] Link to data processor classification page (internal or external)

### Task 5: Frontend - Company Data Export Button (AC: #3)
- [ ] Add "Export My Company Data" button in `DataPrivacy.tsx`
  - [ ] Button placement: Below data retention policy section
  - [ ] OnClick: Call `GET /api/v1/companies/{company_id}/export`
  - [ ] Show loading spinner while export is being generated
  - [ ] On success: Trigger browser download of ZIP file
  - [ ] On error: Show error toast: "Export failed. Please try again."
  - [ ] Add size estimate: "Download will be approximately X MB"
- [ ] Create API client function in `frontend/src/api/companies.ts`:
  ```typescript
  export async function exportCompanyData(companyId: number): Promise<Blob> {
      const response = await axios.get(`/api/v1/companies/${companyId}/export`, {
          responseType: 'blob',
      });
      return response.data;
  }
  ```

### Task 6: Frontend - Company Deletion Modal (AC: #4)
- [ ] Create `frontend/src/components/settings/DeleteCompanyModal.tsx`
  - [ ] Modal triggered by "Delete Company Permanently" button (red, danger style)
  - [ ] **Step 1: Warning Screen**
    - [ ] Heading: "Are you absolutely sure?"
    - [ ] Warning text: "This action cannot be undone. This will permanently delete your company, all locations, transactions, and aggregates."
    - [ ] Button: "I understand, continue"
  - [ ] **Step 2: Confirmation Input**
    - [ ] Text: "Type the company name **{company.name}** to confirm"
    - [ ] Input field with validation
    - [ ] "Delete Company" button disabled until input matches company name
  - [ ] **Step 3: Final Confirmation**
    - [ ] OnClick: Call `DELETE /api/v1/companies/{company_id}` with confirmation name
    - [ ] On success:
      - [ ] Clear Zustand store (selected company)
      - [ ] Clear React Query cache
      - [ ] Redirect to `/onboarding` or `/dashboard` (if other companies exist)
      - [ ] Show success toast: "Company deleted successfully"
    - [ ] On error: Show error toast with reason

### Task 7: Testing - Backend Endpoint Tests (AC: #3, #4)
- [ ] Create `backend/tests/api/test_company_export.py`
  - [ ] Test export endpoint success (Owner role)
  - [ ] Test export ZIP contains all expected files (company.json, locations.json, transactions.json, aggregates.json)
  - [ ] Test export fails for non-owner (403)
  - [ ] Test export fails for cross-tenant access (403)
- [ ] Create `backend/tests/api/test_company_deletion.py`
  - [ ] Test deletion success with correct confirmation name
  - [ ] Test deletion fails with incorrect confirmation name (400)
  - [ ] Test deletion fails for non-owner (403)
  - [ ] Test soft delete sets `deleted_at` correctly
  - [ ] Test cascade deletion removes `user_companies` entry

### Task 8: Testing - Celery Task Tests (AC: #1)
- [ ] Create `backend/tests/workers/test_csv_deletion.py`
  - [ ] Test `delete_old_csv_files()` finds files older than 15 days
  - [ ] Test files newer than 15 days are not deleted
  - [ ] Test deletion count is logged correctly
  - [ ] Mock filesystem or use temp directory for testing

### Task 9: Testing - Frontend Component Tests (AC: #1-5)
- [ ] Create `frontend/src/components/settings/__tests__/DataPrivacy.test.tsx`
  - [ ] Test renders data retention policy text
  - [ ] Test renders data processing timeline with 4 steps
  - [ ] Test "Export My Company Data" button calls API
  - [ ] Test export button shows loading state
  - [ ] Test privacy links are present
- [ ] Create `frontend/src/components/settings/__tests__/DeleteCompanyModal.test.tsx`
  - [ ] Test modal opens on button click
  - [ ] Test confirmation input validation
  - [ ] Test delete button disabled until input matches
  - [ ] Test API call on confirmation
  - [ ] Test redirect after successful deletion

### Task 10: E2E Testing - Data Privacy Flow (AC: #1-5)
- [ ] Create `frontend/e2e/data-privacy.spec.ts`
  - [ ] Test: Login as Owner → Settings → Data & Privacy tab
  - [ ] Test: Verify data retention policy text visible
  - [ ] Test: Verify data processing timeline renders
  - [ ] Test: Click "Export My Company Data" → Download ZIP
  - [ ] Test: Verify ZIP contains expected files (extract and check file names)
  - [ ] Test: Click "Delete Company Permanently" → Confirmation modal → Type company name → Delete → Redirect
  - [ ] Test: Verify deleted company not in company switcher
  - [ ] Test: Non-owner cannot access Data & Privacy section (403 or hidden)

## Dev Notes

### Learnings from Previous Story (3-6)

**From Story 3-6 (Multi-Location Dashboard View Toggle)** - Status: done

- **Implementation Patterns**:
  - Settings page tab navigation established (Company, Locations, **Data & Privacy**)
  - React Query for API calls with proper loading/error states
  - React Router useSearchParams for tab routing

- **Review Findings**:
  - Event loop issues in backend tests (infrastructure problem, not story-specific)
  - Frontend component tests passing (21 tests)
  - E2E tests have environment login issues (infrastructure, not implementation)

- **Key Patterns to Reuse**:
  - Settings tab structure from Story 3.5 (Company Settings)
  - Modal patterns from existing components
  - File download handling via `axios` with `responseType: 'blob'`
  - Confirmation flows with multi-step modals

- **Files to Reference**:
  - `frontend/src/pages/Settings.tsx` - Settings page structure (if exists from Story 3.5)
  - `backend/app/api/v1/endpoints/companies.py` - Company endpoint patterns from Story 3.1
  - `backend/app/workers/tasks.py` - Celery task patterns from Story 1.4
  - Previous story: [Source: stories/3-6-multi-location-dashboard-view-toggle.md]

- **Technical Debt Items** (none affecting this story):
  - Pydantic ConfigDict migration (Story 3.6 - low priority)
  - Backend test event loop infrastructure (Story 3-0-1 - resolved)

### Architecture Alignment

**Epic 3 Requirements:**
- Data retention compliance: [Source: docs/epics.md#Story-3.7]
- Company data export (GDPR-like): [Source: docs/epics.md#Story-3.7]
- Full company deletion with cascade: [Source: docs/epics.md#Story-3.7]

**Architecture References:**
- Company endpoints: [Source: docs/architecture.md#API-Endpoints]
- Celery background tasks: [Source: docs/architecture.md#Background-Processing]
- Chilean Data Protection Law 19.628 compliance: [Source: docs/sprint-artifacts/tech-spec-epic-3.md#Non-Functional-Requirements]

**Tech Spec References:**
- Company deletion cascade: [Source: docs/sprint-artifacts/tech-spec-epic-3.md#Data-Models]
- CSV deletion scheduled task: [Source: docs/sprint-artifacts/tech-spec-epic-3.md#Workflows]
- Privacy compliance display: [Source: docs/sprint-artifacts/tech-spec-epic-3.md#Acceptance-Criteria]

### Project Structure Notes

**Files to Create**:

- Backend:
  - `backend/app/alembic/versions/YYYYMMDD_add_deleted_at_to_companies.py` - Migration for soft delete
  - `backend/tests/api/test_company_export.py` - Export endpoint tests
  - `backend/tests/api/test_company_deletion.py` - Deletion endpoint tests
  - `backend/tests/workers/test_csv_deletion.py` - Celery task tests

- Frontend:
  - `frontend/src/components/settings/DataPrivacy.tsx` - Main data privacy component
  - `frontend/src/components/settings/DataProcessingTimeline.tsx` - Timeline visualization
  - `frontend/src/components/settings/DeleteCompanyModal.tsx` - Deletion confirmation modal
  - `frontend/src/components/settings/__tests__/DataPrivacy.test.tsx` - Component tests
  - `frontend/src/components/settings/__tests__/DeleteCompanyModal.test.tsx` - Modal tests
  - `frontend/e2e/data-privacy.spec.ts` - E2E tests

**Files to Modify**:

- Backend:
  - `backend/app/api/v1/endpoints/companies.py` - Add export and deletion endpoints
  - `backend/app/schemas/company.py` - Add export and deletion schemas
  - `backend/app/workers/tasks.py` - Add CSV deletion scheduled task
  - `backend/app/workers/celery_app.py` - Configure Celery Beat schedule

- Frontend:
  - `frontend/src/pages/Settings.tsx` - Add Data & Privacy tab (if not already present)
  - `frontend/src/api/companies.ts` - Add export and delete API functions

### API Contracts

**Company Data Export:**
```json
// Request
GET /api/v1/companies/{company_id}/export
Authorization: Bearer {jwt_token}

// Response Headers
Content-Type: application/zip
Content-Disposition: attachment; filename="company-{company_id}-export-{timestamp}.zip"

// ZIP Contents:
// - company.json
// - locations.json
// - transactions.json
// - aggregates.json
```

**Company Deletion:**
```json
// Request
DELETE /api/v1/companies/{company_id}
Authorization: Bearer {jwt_token}
Content-Type: application/json

{
  "confirmation_name": "Test Company S.A."
}

// Response (Success)
Status: 204 No Content

// Response (Error - Wrong Name)
Status: 400 Bad Request
{
  "status": "error",
  "message": "Company name mismatch. Type the exact company name to confirm deletion."
}
```

### Implementation Dependencies

**Prerequisites (from story requirements):**
- Story 3.5 (Company Settings Management) - ✅ DONE (provides Settings page structure)
- Story 3.1 (Company Creation) - ✅ DONE (provides Company model and endpoints)
- Story 1.4 (Redis/Celery) - ✅ DONE (provides background task infrastructure)

**Critical Dependencies:**
- Chilean Data Protection Law 19.628 compliance statement (external legal document)
- CSV storage location (filesystem or S3) - needed for deletion task
- Soft delete pattern requires `deleted_at` column migration

### Security Considerations

**Authorization:**
- ✅ Export and deletion endpoints restricted to Owner role ONLY
- ✅ Company name confirmation prevents accidental deletion
- ✅ RLS ensures users can only export/delete their own companies
- ✅ Audit logging for all deletion events

**Data Privacy:**
- ✅ Transaction exports are anonymized (remove customer PII)
- ✅ CSV files deleted after 15 days (retention policy enforcement)
- ✅ Soft delete preserves audit trail (can be restored if needed)
- ✅ ZIP export does not expose other tenants' data

**GDPR/Chilean Law Compliance:**
- ✅ "Right to Data Portability" - export endpoint
- ✅ "Right to Erasure" - delete endpoint
- ✅ "Data Retention Policy" - 15-day CSV deletion
- ✅ "Transparency" - clear data processing timeline

### Testing Strategy

**Backend Tests:**
- Unit tests for export logic (data serialization, ZIP generation)
- Integration tests for export endpoint (authorization, response format)
- Unit tests for deletion logic (soft delete, cascade)
- Integration tests for deletion endpoint (confirmation validation, RLS)
- Celery task tests (CSV deletion logic, date filtering)

**Frontend Tests:**
- Component tests for DataPrivacy (rendering, links)
- Component tests for DeleteCompanyModal (confirmation flow)
- E2E tests for export flow (download ZIP, verify contents)
- E2E tests for deletion flow (modal → confirm → redirect)

**Accessibility Tests:**
- Data processing timeline keyboard navigable
- Delete button accessible with screen reader
- Modal focus trap and ARIA labels

**Coverage Target:**
- Backend: 80% for export/delete endpoints and services
- Frontend: 70% for DataPrivacy and DeleteCompanyModal components
- E2E: All critical paths (export, delete confirmation flow)

### Performance Considerations

**Export Performance:**
- Export should complete within 30 seconds for companies with <50k transactions
- Use streaming JSON serialization for large datasets (avoid loading entire dataset into memory)
- Consider pagination or chunking for very large companies (>100k transactions)

**Deletion Performance:**
- Soft delete is instant (single UPDATE query)
- Cascade handled by RLS policies (no N+1 query problem)
- Background cleanup can be deferred (actual file deletion via Celery)

## References

- Epic 3 Requirements: [Source: docs/epics.md#Story-3.7]
- Tech Spec Epic 3: [Source: docs/sprint-artifacts/tech-spec-epic-3.md]
- Architecture - Company Endpoints: [Source: docs/architecture.md#API-Endpoints]
- Architecture - Background Tasks: [Source: docs/architecture.md#Background-Processing]
- Chilean Data Protection Law 19.628: https://www.bcn.cl/leychile/navegar?idNorma=141599
- Story 3.5 - Company Settings: [Source: stories/3-5-company-settings-management.md]
- Story 3.6 - Multi-Location Dashboard: [Source: stories/3-6-multi-location-dashboard-view-toggle.md]

## Dev Agent Record

### Context Reference

<!-- Path(s) to story context XML will be added here by context workflow -->

### Agent Model Used

Claude Sonnet 4.5 (claude-sonnet-4-5-20250929)

### Debug Log References

### Completion Notes List

### File List

## Change Log

- **2025-11-22**: Story created from Epic 3.7 requirements
