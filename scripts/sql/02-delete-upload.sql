-- ============================================================================
-- Delete Upload and Related Data
-- ============================================================================
-- Dependency order: transactions → uploads
-- Aggregates are NOT deleted (they are computed summaries, not per-upload)
-- ============================================================================

-- ===================
-- STEP 1: INSPECT
-- ===================

-- Find uploads for a company
SELECT
    u.id,
    u.file_name,
    u.status,
    u.rows_total,
    u.rows_processed,
    u.uploaded_at,
    c.name as company_name,
    l.name as location_name
FROM uploads u
JOIN companies c ON u.company_id = c.id
JOIN locations l ON u.location_id = l.id
WHERE u.company_id = 2  -- Replace with actual company_id
ORDER BY u.uploaded_at DESC;

-- Find uploads by status (e.g., failed or stuck)
SELECT id, file_name, status, error_log, uploaded_at
FROM uploads
WHERE status IN ('FAILED', 'VALIDATION_FAILED', 'PROCESSING')
ORDER BY uploaded_at DESC;

-- Count transactions per upload
SELECT
    u.id as upload_id,
    u.file_name,
    u.status,
    COUNT(t.id) as transaction_count
FROM uploads u
LEFT JOIN transaction t ON t.upload_id = u.id
WHERE u.company_id = 1  -- Replace with actual company_id
GROUP BY u.id, u.file_name, u.status
ORDER BY u.uploaded_at DESC;

-- ===================
-- STEP 2: DELETE (Single Upload)
-- ===================
-- Replace UPLOAD_ID with actual upload ID

BEGIN;

-- Check count
select count(1) from transaction
where upload_id = 1;

-- CHECK uploads
select distinct(upload_id) from transaction;

-- First, delete transactions for this upload
DELETE FROM transaction
where upload_id = 1;  -- Replace UPLOAD_ID

-- Check count
select count(1) from uploads
where id = 2;

-- check distinct uploads
select distinct(id) from uploads;

-- Then, delete the upload record
DELETE FROM uploads
WHERE id = 1;  -- Replace UPLOAD_ID

-- Verify deletion
SELECT 'Deleted upload' as action, 2 as upload_id;

COMMIT;
-- Or ROLLBACK; if something went wrong

-- ===================
-- STEP 3: DELETE (Multiple Uploads)
-- ===================
-- Delete multiple orphan/failed uploads at once

BEGIN;

-- Delete transactions for multiple uploads
DELETE FROM transactions
WHERE upload_id IN (1, 2, 3);  -- Replace with actual upload IDs

-- Delete the uploads
DELETE FROM uploads
WHERE id IN (1, 2, 3);  -- Replace with actual upload IDs

COMMIT;

-- ===================
-- STEP 4: DELETE (All Uploads for a Company)
-- ===================
-- WARNING: This deletes ALL upload history for a company

BEGIN;

-- First, delete all transactions for the company
DELETE FROM transactions
WHERE company_id = 1;  -- Replace with actual company_id

-- Then, delete all uploads for the company
DELETE FROM uploads
WHERE company_id = 1;  -- Replace with actual company_id

-- Optionally, also delete aggregates to reset completely
DELETE FROM aggregates_hourly WHERE company_id = 1;
DELETE FROM aggregates_daily WHERE company_id = 1;
DELETE FROM aggregates_weekly WHERE company_id = 1;
DELETE FROM aggregates_monthly WHERE company_id = 1;
DELETE FROM aggregates_quarterly WHERE company_id = 1;
DELETE FROM aggregates_yearly WHERE company_id = 1;

COMMIT;

-- ===================
-- CLEANUP: Reset Upload for Re-processing
-- ===================
-- Instead of deleting, reset an upload to allow re-processing

UPDATE uploads
SET status = 'VALIDATED',
    error_log = NULL,
    aggregated_at = NULL,
    updated_at = NOW()
WHERE id = UPLOAD_ID;  -- Replace UPLOAD_ID
