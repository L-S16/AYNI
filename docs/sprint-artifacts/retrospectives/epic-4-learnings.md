# Epic 4 Learnings - In Progress

**Epic:** Data Upload & Processing Pipeline
**Purpose:** Capture learnings during Epic 4 development to incorporate into final retrospective

---

## Technical Learnings

### 1. HTTP DELETE Requests with Body Data

**Story:** 4.5.1 (Data Deletion by Time Period)
**Date:** 2025-12-02

**Issue:** DELETE request returning 422 Unprocessable Entity when sending confirmation text in request body.

**Root Cause:** Axios (and browsers in general) don't reliably handle DELETE requests with body payloads. While HTTP spec allows it, many implementations strip the body from DELETE requests.

**Symptoms:**
- Frontend sending: `axios.delete(url, { data: { confirmation_text: 'ELIMINAR' } })`
- Backend receiving: empty body
- Error: `422 Unprocessable Entity` with "Validation error: 1 errors"

**Solution:** Changed confirmation from request body to query parameter:

```python
# Before (didn't work)
async def delete_upload(upload_id: int, request: UploadDeletionConfirmRequest, ...):
    if request.confirmation_text.upper() != "ELIMINAR":

# After (works)
async def delete_upload(upload_id: int, confirmation_text: str = Query(...), ...):
    if confirmation_text.upper() != "ELIMINAR":
```

```typescript
// Before (didn't work)
await apiClient.delete(`/data/uploads/${uploadId}`, {
  data: { confirmation_text: confirmationText }
})

// After (works)
await apiClient.delete(`/data/uploads/${uploadId}`, {
  params: { confirmation_text: confirmationText }
})
```

**Best Practice:** For DELETE endpoints that need confirmation, use query parameters instead of request body. This is more compatible across HTTP clients and follows common API patterns.

---

### 2. FormatOverride Component - State Source Mismatch

**Story:** 4.3 (Format Detection & Normalization)
**Date:** 2025-12-02

**Issue:** FormatOverride component showing wrong number/date format values - always showing detected defaults instead of user-selected overrides.

**Root Cause:** Component was reading format from `formatDetection` (auto-detected values) instead of `formatConfigs` (user-selected/applied values).

**Symptoms:**
- User selects "US" format → preview shows US parsing
- But dropdown still shows "Chilean" selected
- Format reverts on re-render

**Solution:** Pass `formatConfigs[columnName]` values as props instead of `formatDetection` values:

```tsx
// Before (wrong)
detectedNumberFormat={formatDetection?.detected_number_format || 'chilean'}
detectedDateFormat={formatDetection?.detected_date_format || 'DD/MM/YYYY'}

// After (correct)
detectedNumberFormat={formatConfigs[columnName]?.numberFormat || formatDetection?.detected_number_format || 'chilean'}
detectedDateFormat={formatConfigs[columnName]?.dateFormat || formatDetection?.detected_date_format || 'DD/MM/YYYY'}
```

**Best Practice:** When components have both "detected" (auto) and "configured" (user) state, always prioritize user-configured state in UI display. Use detected values only as fallback defaults.

---

### 3. Table Overflow Visibility

**Story:** 4.5.1 (Data Deletion)
**Date:** 2025-12-02

**Issue:** Table columns hidden/cut off by container - "Acciones" column invisible.

**Root Cause:** Container had `overflow-hidden` preventing horizontal scroll.

**Solution:** Change to `overflow-x-auto`:

```tsx
// Before (columns cut off)
<div className="bg-white rounded-lg border border-gray-200 overflow-hidden">

// After (scrollable)
<div className="bg-white rounded-lg border border-gray-200 overflow-x-auto">
```

**Best Practice:** Use `overflow-x-auto` for data tables that may have many columns. Consider putting action columns early (2nd or 3rd position) for immediate visibility.

---

## Process Learnings

### 1. Upload Deletion as "Revert" Feature

**Insight:** Users think of upload deletion as "undoing" or "reverting" an upload, not as data deletion. The `upload_id` foreign key on transactions makes this trivial to implement.

**Implementation Pattern:**
```sql
-- No need to store transaction IDs separately
-- Just use the FK relationship
DELETE FROM transaction WHERE upload_id = :upload_id;
DELETE FROM uploads WHERE id = :upload_id;
```

This is simpler and more reliable than storing a list of transaction IDs in a separate table or JSON field.

---

## Patterns to Reuse

1. **Two-step deletion confirmation:**
   - Step 1: Preview impact (transaction count, revenue total)
   - Step 2: Type "ELIMINAR" to confirm
   - Always show warning message in Spanish

2. **Query parameter for DELETE confirmation:**
   - Use `?confirmation_text=ELIMINAR` instead of body
   - Works reliably across all HTTP clients

3. **Modal state pattern for deletions:**
   ```typescript
   const [deleteModalOpen, setDeleteModalOpen] = useState(false)
   const [deletePreview, setDeletePreview] = useState<PreviewType | null>(null)
   const [deleteLoading, setDeleteLoading] = useState(false)
   const [confirmText, setConfirmText] = useState('')
   const [deleteError, setDeleteError] = useState<string | null>(null)
   ```

---

*Last Updated: 2025-12-02*
*To be incorporated into Epic 4 Retrospective upon epic completion*
