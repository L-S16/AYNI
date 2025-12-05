-- ============================================================================
-- Find Orphan and Inconsistent Data
-- ============================================================================
-- Identifies data integrity issues that shouldn't exist:
-- - NULL foreign keys where they should have values
-- - References to deleted/non-existent parent records
-- - Incomplete processing states
-- ============================================================================

-- ===================
-- TRANSACTIONS
-- ===================

-- Transactions with NULL upload_id (should always have an upload reference)
SELECT
    t.id,
    t.transaction_id,
    t.transaction_dt,
    t.company_id,
    t.location_id,
    c.name as company_name
FROM transactions t
LEFT JOIN companies c ON t.company_id = c.id
WHERE t.upload_id IS NULL
ORDER BY t.transaction_dt DESC
LIMIT 100;

-- Count of transactions with NULL upload_id by company
SELECT
    c.id as company_id,
    c.name as company_name,
    COUNT(t.id) as orphan_transaction_count
FROM transactions t
JOIN companies c ON t.company_id = c.id
WHERE t.upload_id IS NULL
GROUP BY c.id, c.name
ORDER BY orphan_transaction_count DESC;

-- Transactions referencing non-existent uploads
SELECT
    t.id,
    t.upload_id,
    t.transaction_id,
    t.company_id
FROM transactions t
LEFT JOIN uploads u ON t.upload_id = u.id
WHERE t.upload_id IS NOT NULL
  AND u.id IS NULL
LIMIT 100;

-- Transactions referencing non-existent companies
SELECT t.id, t.company_id, t.transaction_id
FROM transactions t
LEFT JOIN companies c ON t.company_id = c.id
WHERE c.id IS NULL;

-- Transactions referencing non-existent locations
SELECT t.id, t.location_id, t.transaction_id
FROM transactions t
LEFT JOIN locations l ON t.location_id = l.id
WHERE l.id IS NULL;

-- ===================
-- UPLOADS
-- ===================

-- Uploads referencing non-existent companies
SELECT u.id, u.file_name, u.company_id
FROM uploads u
LEFT JOIN companies c ON u.company_id = c.id
WHERE c.id IS NULL;

-- Uploads referencing non-existent locations
SELECT u.id, u.file_name, u.location_id
FROM uploads u
LEFT JOIN locations l ON u.location_id = l.id
WHERE l.id IS NULL;

-- Uploads referencing non-existent users
SELECT u.id, u.file_name, u.user_id
FROM uploads u
LEFT JOIN "user" usr ON u.user_id = usr.id
WHERE usr.id IS NULL;

-- Uploads stuck in processing states (older than 1 hour)
SELECT
    id,
    file_name,
    status,
    uploaded_at,
    NOW() - uploaded_at as age
FROM uploads
WHERE status IN ('PENDING', 'PROCESSING', 'VALIDATING', 'AGGREGATING')
  AND uploaded_at < NOW() - INTERVAL '1 hour'
ORDER BY uploaded_at;

-- Uploads marked COMPLETED but with no transactions
SELECT
    u.id,
    u.file_name,
    u.status,
    u.rows_total,
    u.uploaded_at
FROM uploads u
LEFT JOIN transactions t ON t.upload_id = u.id
WHERE u.status = 'COMPLETED'
  AND t.id IS NULL
ORDER BY u.uploaded_at DESC;

-- Uploads with mismatched row counts
SELECT
    u.id,
    u.file_name,
    u.rows_total as expected_rows,
    u.rows_processed as reported_processed,
    COUNT(t.id) as actual_transactions,
    u.rows_total - COUNT(t.id) as difference
FROM uploads u
LEFT JOIN transactions t ON t.upload_id = u.id
WHERE u.status = 'COMPLETED'
  AND u.rows_total IS NOT NULL
GROUP BY u.id, u.file_name, u.rows_total, u.rows_processed
HAVING u.rows_total != COUNT(t.id)
ORDER BY ABS(u.rows_total - COUNT(t.id)) DESC;

-- ===================
-- LOCATIONS
-- ===================

-- Locations referencing non-existent companies
SELECT l.id, l.name, l.company_id
FROM locations l
LEFT JOIN companies c ON l.company_id = c.id
WHERE c.id IS NULL;

-- Locations with no uploads or transactions (potentially unused)
SELECT
    l.id,
    l.name,
    c.name as company_name,
    l.created_at
FROM locations l
JOIN companies c ON l.company_id = c.id
LEFT JOIN uploads u ON u.location_id = l.id
LEFT JOIN transactions t ON t.location_id = l.id
WHERE u.id IS NULL
  AND t.id IS NULL
ORDER BY l.created_at;

-- ===================
-- COMPANIES
-- ===================

-- Companies referencing non-existent tenants
SELECT c.id, c.name, c.tenant_id
FROM companies c
LEFT JOIN tenants t ON c.tenant_id = t.id
WHERE t.id IS NULL;

-- Companies with no locations (every company should have at least one)
SELECT
    c.id,
    c.name,
    c.created_at
FROM companies c
LEFT JOIN locations l ON l.company_id = c.id
WHERE l.id IS NULL
  AND c.deleted_at IS NULL;

-- Soft-deleted companies that still have active data
SELECT
    c.id,
    c.name,
    c.deleted_at,
    (SELECT COUNT(*) FROM uploads WHERE company_id = c.id) as upload_count,
    (SELECT COUNT(*) FROM transactions WHERE company_id = c.id) as transaction_count
FROM companies c
WHERE c.deleted_at IS NOT NULL
  AND (
    (SELECT COUNT(*) FROM uploads WHERE company_id = c.id) > 0
    OR (SELECT COUNT(*) FROM transactions WHERE company_id = c.id) > 0
  );

-- ===================
-- USERS
-- ===================

-- Users referencing non-existent tenants
SELECT u.id, u.email, u.tenant_id
FROM "user" u
LEFT JOIN tenants t ON u.tenant_id = t.id
WHERE u.tenant_id IS NOT NULL
  AND t.id IS NULL;

-- Users with no tenant (orphan users)
SELECT id, email, full_name, created_at
FROM "user"
WHERE tenant_id IS NULL;

-- ===================
-- AGGREGATES
-- ===================

-- Aggregates referencing non-existent companies
SELECT 'aggregates_hourly' as table_name, COUNT(*) as orphan_count
FROM aggregates_hourly a
LEFT JOIN companies c ON a.company_id = c.id
WHERE c.id IS NULL
UNION ALL
SELECT 'aggregates_daily', COUNT(*)
FROM aggregates_daily a
LEFT JOIN companies c ON a.company_id = c.id
WHERE c.id IS NULL
UNION ALL
SELECT 'aggregates_weekly', COUNT(*)
FROM aggregates_weekly a
LEFT JOIN companies c ON a.company_id = c.id
WHERE c.id IS NULL
UNION ALL
SELECT 'aggregates_monthly', COUNT(*)
FROM aggregates_monthly a
LEFT JOIN companies c ON a.company_id = c.id
WHERE c.id IS NULL
UNION ALL
SELECT 'aggregates_quarterly', COUNT(*)
FROM aggregates_quarterly a
LEFT JOIN companies c ON a.company_id = c.id
WHERE c.id IS NULL
UNION ALL
SELECT 'aggregates_yearly', COUNT(*)
FROM aggregates_yearly a
LEFT JOIN companies c ON a.company_id = c.id
WHERE c.id IS NULL;

-- Aggregates referencing non-existent locations
SELECT 'aggregates_hourly' as table_name, COUNT(*) as orphan_count
FROM aggregates_hourly a
LEFT JOIN locations l ON a.location_id = l.id
WHERE l.id IS NULL
UNION ALL
SELECT 'aggregates_daily', COUNT(*)
FROM aggregates_daily a
LEFT JOIN locations l ON a.location_id = l.id
WHERE l.id IS NULL
UNION ALL
SELECT 'aggregates_weekly', COUNT(*)
FROM aggregates_weekly a
LEFT JOIN locations l ON a.location_id = l.id
WHERE l.id IS NULL
UNION ALL
SELECT 'aggregates_monthly', COUNT(*)
FROM aggregates_monthly a
LEFT JOIN locations l ON a.location_id = l.id
WHERE l.id IS NULL
UNION ALL
SELECT 'aggregates_quarterly', COUNT(*)
FROM aggregates_quarterly a
LEFT JOIN locations l ON a.location_id = l.id
WHERE l.id IS NULL
UNION ALL
SELECT 'aggregates_yearly', COUNT(*)
FROM aggregates_yearly a
LEFT JOIN locations l ON a.location_id = l.id
WHERE l.id IS NULL;

-- ===================
-- INVITATIONS
-- ===================

-- Invitations referencing non-existent tenants
SELECT ui.id, ui.email, ui.tenant_id
FROM user_invitations ui
LEFT JOIN tenants t ON ui.tenant_id = t.id
WHERE t.id IS NULL;

-- Invitations referencing non-existent inviters
SELECT ui.id, ui.email, ui.invited_by_id
FROM user_invitations ui
LEFT JOIN "user" u ON ui.invited_by_id = u.id
WHERE ui.invited_by_id IS NOT NULL
  AND u.id IS NULL;

-- Expired pending invitations (older than 7 days)
SELECT id, email, status, created_at, NOW() - created_at as age
FROM user_invitations
WHERE status = 'PENDING'
  AND created_at < NOW() - INTERVAL '7 days'
ORDER BY created_at;

-- ===================
-- MAPPING TEMPLATES
-- ===================

-- Templates referencing non-existent companies
SELECT mt.id, mt.name, mt.company_id
FROM mapping_templates mt
LEFT JOIN companies c ON mt.company_id = c.id
WHERE c.id IS NULL;

-- ===================
-- RATE LIMITS
-- ===================

-- Rate limits referencing non-existent companies
SELECT crl.id, crl.endpoint, crl.company_id
FROM company_rate_limits crl
LEFT JOIN companies c ON crl.company_id = c.id
WHERE c.id IS NULL;

-- ===================
-- SUMMARY REPORT
-- ===================

-- Quick summary of all orphan issues
SELECT 'Transactions with NULL upload_id' as issue, COUNT(*) as count
FROM transactions WHERE upload_id IS NULL
UNION ALL
SELECT 'Transactions with invalid upload_id', COUNT(*)
FROM transactions t LEFT JOIN uploads u ON t.upload_id = u.id
WHERE t.upload_id IS NOT NULL AND u.id IS NULL
UNION ALL
SELECT 'Uploads stuck in processing', COUNT(*)
FROM uploads WHERE status IN ('PENDING', 'PROCESSING', 'VALIDATING', 'AGGREGATING')
  AND uploaded_at < NOW() - INTERVAL '1 hour'
UNION ALL
SELECT 'Uploads COMPLETED with no transactions', COUNT(*)
FROM uploads u LEFT JOIN transactions t ON t.upload_id = u.id
WHERE u.status = 'COMPLETED' AND t.id IS NULL
UNION ALL
SELECT 'Companies with no locations', COUNT(*)
FROM companies c LEFT JOIN locations l ON l.company_id = c.id
WHERE l.id IS NULL AND c.deleted_at IS NULL
UNION ALL
SELECT 'Users with no tenant', COUNT(*)
FROM "user" WHERE tenant_id IS NULL
UNION ALL
SELECT 'Expired pending invitations', COUNT(*)
FROM user_invitations WHERE status = 'PENDING' AND created_at < NOW() - INTERVAL '7 days'
ORDER BY count DESC;
