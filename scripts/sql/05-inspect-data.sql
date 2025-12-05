-- ============================================================================
-- Data Inspection Queries
-- ============================================================================
-- Useful queries to inspect data before performing operations
-- Run these BEFORE any destructive operation to verify targets
-- ============================================================================

-- ===================
-- USERS
-- ===================

-- List all users
SELECT id, email, full_name, is_active, is_superuser, role, tenant_id, created_at
FROM "user"
ORDER BY created_at DESC
LIMIT 50;

-- Find user by email (partial match)
SELECT id, email, full_name, is_active, role, tenant_id
FROM "user"
WHERE email ILIKE '%search_term%';

-- Users with their tenant and company count
SELECT
    u.id,
    u.email,
    u.role,
    u.is_active,
    t.id as tenant_id,
    COUNT(DISTINCT c.id) as company_count
FROM "user" u
LEFT JOIN tenants t ON u.tenant_id = t.id
LEFT JOIN companies c ON c.tenant_id = t.id
GROUP BY u.id, u.email, u.role, u.is_active, t.id
ORDER BY company_count DESC;

-- ===================
-- TENANTS
-- ===================

-- All tenants with user and company counts
SELECT
    t.id,
    t.created_at,
    COUNT(DISTINCT u.id) as user_count,
    COUNT(DISTINCT c.id) as company_count,
    ARRAY_AGG(DISTINCT u.email) as user_emails
FROM tenants t
LEFT JOIN "user" u ON u.tenant_id = t.id
LEFT JOIN companies c ON c.tenant_id = t.id
GROUP BY t.id
ORDER BY t.created_at DESC;

-- ===================
-- COMPANIES
-- ===================

-- All companies with data counts
SELECT
    c.id,
    c.name,
    c.identifier,
    c.is_demo,
    c.tenant_id,
    c.deleted_at,
    (SELECT COUNT(*) FROM locations WHERE company_id = c.id) as locations,
    (SELECT COUNT(*) FROM uploads WHERE company_id = c.id) as uploads,
    (SELECT COUNT(*) FROM transactions WHERE company_id = c.id) as transactions
FROM companies c
ORDER BY c.created_at DESC
LIMIT 50;

-- Find company by name
SELECT id, name, identifier, tenant_id, is_demo, deleted_at
FROM companies
WHERE name ILIKE '%search_term%';

-- Companies with soft-delete status
SELECT id, name, deleted_at,
    CASE WHEN deleted_at IS NULL THEN 'active' ELSE 'deleted' END as status
FROM companies
ORDER BY deleted_at NULLS FIRST;

-- ===================
-- UPLOADS
-- ===================

-- Recent uploads with status
SELECT
    u.id,
    u.file_name,
    u.status,
    u.rows_total,
    u.rows_processed,
    u.error_log,
    u.uploaded_at,
    u.aggregated_at,
    c.name as company_name,
    l.name as location_name
FROM uploads u
JOIN companies c ON u.company_id = c.id
JOIN locations l ON u.location_id = l.id
ORDER BY u.uploaded_at DESC
LIMIT 50;

-- Uploads by status (find problematic ones)
SELECT status, COUNT(*) as count
FROM uploads
GROUP BY status
ORDER BY count DESC;

-- Failed or stuck uploads
SELECT id, file_name, status, error_log, uploaded_at
FROM uploads
WHERE status IN ('FAILED', 'VALIDATION_FAILED', 'PROCESSING', 'AGGREGATING')
ORDER BY uploaded_at DESC;

-- Orphan uploads (no transactions)
SELECT u.id, u.file_name, u.status, u.uploaded_at
FROM uploads u
LEFT JOIN transactions t ON t.upload_id = u.id
WHERE t.id IS NULL
  AND u.status = 'COMPLETED'
ORDER BY u.uploaded_at DESC;

-- ===================
-- TRANSACTIONS
-- ===================

-- Transaction count by company
SELECT
    c.id as company_id,
    c.name,
    COUNT(t.id) as transaction_count,
    MIN(t.transaction_dt) as earliest,
    MAX(t.transaction_dt) as latest
FROM companies c
LEFT JOIN transactions t ON t.company_id = c.id
GROUP BY c.id, c.name
ORDER BY transaction_count DESC;

-- Transaction count by upload
SELECT
    u.id as upload_id,
    u.file_name,
    u.status,
    COUNT(t.id) as transaction_count
FROM uploads u
LEFT JOIN transactions t ON t.upload_id = u.id
GROUP BY u.id, u.file_name, u.status
ORDER BY u.uploaded_at DESC
LIMIT 50;

-- ===================
-- AGGREGATES
-- ===================

-- Aggregate counts by company
SELECT
    c.id as company_id,
    c.name,
    (SELECT COUNT(*) FROM aggregates_hourly WHERE company_id = c.id) as hourly,
    (SELECT COUNT(*) FROM aggregates_daily WHERE company_id = c.id) as daily,
    (SELECT COUNT(*) FROM aggregates_weekly WHERE company_id = c.id) as weekly,
    (SELECT COUNT(*) FROM aggregates_monthly WHERE company_id = c.id) as monthly,
    (SELECT COUNT(*) FROM aggregates_quarterly WHERE company_id = c.id) as quarterly,
    (SELECT COUNT(*) FROM aggregates_yearly WHERE company_id = c.id) as yearly
FROM companies c
ORDER BY c.id;

-- ===================
-- ENUM VALUES
-- ===================

-- List all values in uploadstatus enum
SELECT enumlabel
FROM pg_enum
WHERE enumtypid = (SELECT oid FROM pg_type WHERE typname = 'uploadstatus')
ORDER BY enumsortorder;

-- List all values in userrole enum
SELECT enumlabel
FROM pg_enum
WHERE enumtypid = (SELECT oid FROM pg_type WHERE typname = 'userrole')
ORDER BY enumsortorder;

-- ===================
-- DATABASE SIZE
-- ===================

-- Table sizes
SELECT
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname || '.' || tablename)) as size,
    pg_total_relation_size(schemaname || '.' || tablename) as size_bytes
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY size_bytes DESC;

-- Row counts for all tables
SELECT
    schemaname,
    relname as table_name,
    n_live_tup as row_count
FROM pg_stat_user_tables
ORDER BY n_live_tup DESC;

-- ===================
-- FOREIGN KEY DEPENDENCIES
-- ===================

-- Show all foreign keys (useful for understanding deletion order)
SELECT
    tc.table_name as child_table,
    kcu.column_name as fk_column,
    ccu.table_name AS parent_table,
    ccu.column_name AS parent_column,
    rc.delete_rule
FROM information_schema.table_constraints AS tc
JOIN information_schema.key_column_usage AS kcu
    ON tc.constraint_name = kcu.constraint_name
JOIN information_schema.constraint_column_usage AS ccu
    ON ccu.constraint_name = tc.constraint_name
JOIN information_schema.referential_constraints AS rc
    ON tc.constraint_name = rc.constraint_name
WHERE tc.constraint_type = 'FOREIGN KEY'
ORDER BY tc.table_name;
