-- ============================================================================
-- Delete Company and All Related Data
-- ============================================================================
-- Dependency order:
--   aggregates_* → transactions → uploads → mapping_templates
--                                    ↓
--                    company_rate_limits → locations → companies
-- ============================================================================

-- ===================
-- STEP 1: INSPECT
-- ===================

-- Find company by name or identifier
SELECT id, name, identifier, tenant_id, is_demo, created_at, deleted_at
FROM companies
WHERE name ILIKE '%company_name%'  -- Replace with search term
   OR identifier = 'RUT_OR_ID';    -- Replace with identifier

-- See all data counts for a company
SELECT
    c.id as company_id,
    c.name,
    (SELECT COUNT(*) FROM locations WHERE company_id = c.id) as locations,
    (SELECT COUNT(*) FROM uploads WHERE company_id = c.id) as uploads,
    (SELECT COUNT(*) FROM transactions WHERE company_id = c.id) as transactions,
    (SELECT COUNT(*) FROM aggregates_monthly WHERE company_id = c.id) as monthly_aggregates,
    (SELECT COUNT(*) FROM mapping_templates WHERE company_id = c.id) as templates
FROM companies c
WHERE c.id = 1;  -- Replace with actual company_id

-- ===================
-- STEP 2: SOFT DELETE (Recommended)
-- ===================
-- Soft delete preserves data but hides from application

UPDATE companies
SET deleted_at = NOW(),
    updated_at = NOW()
WHERE id = 1;  -- Replace with actual company_id

-- Restore soft-deleted company
UPDATE companies
SET deleted_at = NULL,
    updated_at = NOW()
WHERE id = 1;  -- Replace with actual company_id

-- ===================
-- STEP 3: HARD DELETE (Complete Removal)
-- ===================
-- WARNING: This permanently deletes ALL company data!

BEGIN;

-- 1. Delete all aggregates
DELETE FROM aggregates_hourly WHERE company_id = 1;
DELETE FROM aggregates_daily WHERE company_id = 1;
DELETE FROM aggregates_weekly WHERE company_id = 1;
DELETE FROM aggregates_monthly WHERE company_id = 1;
DELETE FROM aggregates_quarterly WHERE company_id = 1;
DELETE FROM aggregates_yearly WHERE company_id = 1;

-- 2. Delete all transactions
DELETE FROM transactions WHERE company_id = 1;

-- 3. Delete all uploads
DELETE FROM uploads WHERE company_id = 1;

-- 4. Delete mapping templates
DELETE FROM mapping_templates WHERE company_id = 1;

-- 5. Delete rate limits
DELETE FROM company_rate_limits WHERE company_id = 1;

-- 6. Delete locations (CASCADE should handle this, but explicit is safer)
DELETE FROM locations WHERE company_id = 1;

-- 7. Finally, delete the company
DELETE FROM companies WHERE id = 1;

-- Verify deletion
SELECT 'Company deleted' as action, 1 as company_id;

COMMIT;
-- Or ROLLBACK; if something went wrong

-- ===================
-- DELETE DEMO COMPANIES
-- ===================
-- Clean up all demo companies for a tenant

BEGIN;

-- Get demo company IDs for the tenant
WITH demo_companies AS (
    SELECT id FROM companies WHERE tenant_id = 1 AND is_demo = true
)
-- Delete in order
DELETE FROM aggregates_hourly WHERE company_id IN (SELECT id FROM demo_companies);
DELETE FROM aggregates_daily WHERE company_id IN (SELECT id FROM demo_companies);
DELETE FROM aggregates_weekly WHERE company_id IN (SELECT id FROM demo_companies);
DELETE FROM aggregates_monthly WHERE company_id IN (SELECT id FROM demo_companies);
DELETE FROM aggregates_quarterly WHERE company_id IN (SELECT id FROM demo_companies);
DELETE FROM aggregates_yearly WHERE company_id IN (SELECT id FROM demo_companies);
DELETE FROM transactions WHERE company_id IN (SELECT id FROM demo_companies);
DELETE FROM uploads WHERE company_id IN (SELECT id FROM demo_companies);
DELETE FROM mapping_templates WHERE company_id IN (SELECT id FROM demo_companies);
DELETE FROM company_rate_limits WHERE company_id IN (SELECT id FROM demo_companies);
DELETE FROM locations WHERE company_id IN (SELECT id FROM demo_companies);
DELETE FROM companies WHERE tenant_id = 1 AND is_demo = true;

-- Reset user's demo_created flag
UPDATE "user"
SET demo_created = false,
    updated_at = NOW()
WHERE tenant_id = 1;

COMMIT;
