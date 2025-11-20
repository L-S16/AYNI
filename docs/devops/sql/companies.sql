-- ============================================================================
-- Company SQL Operations Reference
-- ============================================================================
-- This file contains common SQL operations for managing company records
-- in the database. Use these queries for testing, debugging, and manual
-- data management.
--
-- IMPORTANT: These operations should be used carefully in production.
-- Always verify the company_id before deleting records.
-- ============================================================================

-- ============================================================================
-- SELECT Operations
-- ============================================================================

-- Get all companies with their tenant information
SELECT
    c.id,
    c.tenant_id,
    c.name,
    c.country,
    c.identifier,
    c.industry,
    c.timezone,
    c.opt_in_benchmarking,
    c.is_demo,
    c.created_at,
    c.updated_at
FROM public.companies c
ORDER BY c.created_at DESC;

-- Get a specific company by ID
SELECT * FROM public.companies WHERE id = 1;

-- Get a company by identifier (RUT or Tax ID)
SELECT * FROM public.companies WHERE identifier = '12.345.678-5';

-- Get companies by country
SELECT * FROM public.companies WHERE country = 'CL';

-- Get company with its locations
SELECT
    c.id AS company_id,
    c.name AS company_name,
    c.identifier,
    l.id AS location_id,
    l.name AS location_name,
    l.is_primary,
    l.address,
    l.website
FROM public.companies c
LEFT JOIN public.locations l ON l.company_id = c.id
WHERE c.id = 1
ORDER BY l.is_primary DESC, l.name;

-- Get company with user count
SELECT
    c.id,
    c.name,
    c.identifier,
    COUNT(u.id) AS user_count
FROM public.companies c
LEFT JOIN public.user u ON u.tenant_id = c.tenant_id
GROUP BY c.id, c.name, c.identifier
ORDER BY c.created_at DESC;

-- Get companies created in the last 24 hours
SELECT * FROM public.companies
WHERE created_at > NOW() - INTERVAL '24 hours'
ORDER BY created_at DESC;

-- ============================================================================
-- INSERT Operations
-- ============================================================================

-- Create a new company (requires existing tenant_id)
-- Note: In production, use the API endpoint which handles tenant creation
INSERT INTO public.companies (
    tenant_id,
    name,
    country,
    identifier,
    industry,
    timezone,
    opt_in_benchmarking,
    is_demo
) VALUES (
    1,                          -- tenant_id (must exist)
    'Mi Empresa de Prueba',     -- name
    'CL',                       -- country
    '12.345.678-5',             -- identifier (RUT)
    'Restaurant',               -- industry
    'America/Santiago',         -- timezone
    true,                       -- opt_in_benchmarking
    false                       -- is_demo
);

-- ============================================================================
-- UPDATE Operations
-- ============================================================================

-- Update company basic information
UPDATE public.companies
SET
    name = 'New Company Name',
    industry = 'Services',
    timezone = 'America/New_York',
    updated_at = NOW()
WHERE id = 1;

-- Update company identifier (RUT)
UPDATE public.companies
SET
    identifier = '11.111.111-1',
    updated_at = NOW()
WHERE id = 1;

-- Mark company as demo
UPDATE public.companies
SET
    is_demo = true,
    updated_at = NOW()
WHERE id = 1;

-- Enable/disable benchmarking opt-in
UPDATE public.companies
SET
    opt_in_benchmarking = false,
    updated_at = NOW()
WHERE id = 1;

-- ============================================================================
-- DELETE Operations
-- ============================================================================

-- DELETE a company and all related records
-- ⚠️  WARNING: This is destructive and cannot be undone!
-- ⚠️  Always verify the company_id before executing!
-- ============================================================================

-- Method 1: Manual Cascade Delete (RECOMMENDED for testing)
-- Delete in order of foreign key dependencies

-- Step 1: Delete all locations for the company
DELETE FROM public.locations WHERE company_id = 5;

-- Step 2: Delete the company
DELETE FROM public.companies WHERE id = 5;

-- Step 3 (Optional): Clean up orphaned tenant
-- Only delete if no other records reference it
DELETE FROM public.tenants
WHERE id = (SELECT tenant_id FROM public.companies WHERE id = 5)
  AND NOT EXISTS (
      SELECT 1 FROM public.companies WHERE tenant_id = tenants.id
  )
  AND NOT EXISTS (
      SELECT 1 FROM public.user WHERE tenant_id = tenants.id
  );

-- ============================================================================

-- Method 2: Verify Cascade Configuration
-- Check if ON DELETE CASCADE is enabled on the foreign key
SELECT
    conname AS constraint_name,
    conrelid::regclass AS table_name,
    confrelid::regclass AS referenced_table,
    confdeltype AS delete_action
FROM pg_constraint
WHERE conname = 'locations_company_id_fkey';

-- confdeltype values:
-- 'a' = NO ACTION
-- 'r' = RESTRICT
-- 'c' = CASCADE  ← Should be this
-- 'n' = SET NULL
-- 'd' = SET DEFAULT

-- ============================================================================

-- Method 3: Fix Foreign Key if Cascade is not enabled
-- Drop and recreate the foreign key with CASCADE

-- Drop existing constraint
ALTER TABLE public.locations
DROP CONSTRAINT IF EXISTS locations_company_id_fkey;

-- Recreate with CASCADE
ALTER TABLE public.locations
ADD CONSTRAINT locations_company_id_fkey
FOREIGN KEY (company_id)
REFERENCES public.companies(id)
ON DELETE CASCADE;

-- Now you can delete companies directly (locations auto-delete)
DELETE FROM public.companies WHERE id = 5;

-- ============================================================================
-- Cleanup and Maintenance
-- ============================================================================

-- Find orphaned tenants (no companies or users)
SELECT t.id, t.created_at
FROM public.tenants t
WHERE NOT EXISTS (
    SELECT 1 FROM public.companies c WHERE c.tenant_id = t.id
)
AND NOT EXISTS (
    SELECT 1 FROM public.user u WHERE u.tenant_id = t.id
)
ORDER BY t.created_at;

-- Delete orphaned tenants
DELETE FROM public.tenants
WHERE id IN (
    SELECT t.id
    FROM public.tenants t
    WHERE NOT EXISTS (
        SELECT 1 FROM public.companies c WHERE c.tenant_id = t.id
    )
    AND NOT EXISTS (
        SELECT 1 FROM public.user u WHERE u.tenant_id = t.id
    )
);

-- Find companies with no locations
SELECT c.id, c.name, c.identifier
FROM public.companies c
WHERE NOT EXISTS (
    SELECT 1 FROM public.locations l WHERE l.company_id = c.id
)
ORDER BY c.created_at DESC;

-- Find duplicate identifiers (should not exist due to unique constraint)
SELECT identifier, COUNT(*) AS count
FROM public.companies
WHERE identifier IS NOT NULL
GROUP BY identifier
HAVING COUNT(*) > 1;

-- ============================================================================
-- Testing and Development Helpers
-- ============================================================================

-- Delete ALL test companies (BE VERY CAREFUL!)
-- Only use this in development/test environments!
DELETE FROM public.locations
WHERE company_id IN (
    SELECT id FROM public.companies
    WHERE name LIKE '%Test%' OR name LIKE '%Prueba%'
);

DELETE FROM public.companies
WHERE name LIKE '%Test%' OR name LIKE '%Prueba%';

-- Reset auto-increment sequences (useful after bulk deletions)
-- Replace <max_id> with the current maximum ID + 1
SELECT setval('companies_id_seq', (SELECT COALESCE(MAX(id), 1) FROM public.companies));
SELECT setval('locations_id_seq', (SELECT COALESCE(MAX(id), 1) FROM public.locations));

-- Get database statistics for companies table
SELECT
    schemaname,
    tablename,
    n_live_tup AS row_count,
    n_dead_tup AS dead_rows,
    last_vacuum,
    last_autovacuum
FROM pg_stat_user_tables
WHERE tablename = 'companies';

-- ============================================================================
-- Multi-Tenant Verification
-- ============================================================================

-- Verify RLS (Row Level Security) is enabled
SELECT
    schemaname,
    tablename,
    rowsecurity
FROM pg_tables
WHERE tablename IN ('companies', 'locations')
ORDER BY tablename;

-- Show RLS policies for companies table
SELECT
    schemaname,
    tablename,
    policyname,
    permissive,
    roles,
    cmd,
    qual
FROM pg_policies
WHERE tablename = 'companies'
ORDER BY policyname;

-- Test RLS context (verify tenant isolation)
-- Set tenant context
SELECT set_config('app.tenant_id', '1', false);

-- Query should only return companies for tenant 1
SELECT * FROM public.companies;

-- Reset context
SELECT set_config('app.tenant_id', '', false);

-- ============================================================================
-- Notes and Best Practices
-- ============================================================================

-- 1. Always use transactions for multi-step operations:
--    BEGIN;
--    DELETE FROM public.locations WHERE company_id = 5;
--    DELETE FROM public.companies WHERE id = 5;
--    COMMIT; -- or ROLLBACK; if something went wrong

-- 2. For production, use the API endpoints instead of direct SQL:
--    POST /api/v1/companies (create)
--    GET /api/v1/companies/me (read)
--    PUT /api/v1/companies/{id} (update - when implemented)
--    DELETE /api/v1/companies/{id} (delete - when implemented)

-- 3. Always verify the company_id before DELETE operations:
--    SELECT * FROM public.companies WHERE id = 5;

-- 4. Consider soft deletes for production (add deleted_at column)
--    instead of hard deletes

-- 5. For bulk operations, use transactions to ensure atomicity

-- 6. Remember that RLS policies may affect what you can see/modify
--    when querying as a specific user/tenant
