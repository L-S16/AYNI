-- ============================================================================
-- Delete User and Related Data
-- ============================================================================
-- Dependency order:
--   If user is the only one in tenant → delete entire tenant tree
--   If user is one of many → just delete user record
-- ============================================================================

-- ===================
-- STEP 1: INSPECT
-- ===================

-- Find user by email
SELECT
    u.id,
    u.email,
    u.full_name,
    u.is_active,
    u.role,
    u.tenant_id,
    u.created_at,
    (SELECT COUNT(*) FROM "user" WHERE tenant_id = u.tenant_id) as users_in_tenant
FROM "user" u
WHERE u.email = 'user@example.com';

-- See all users in the same tenant
SELECT id, email, full_name, role, is_active
FROM "user"
WHERE tenant_id = (SELECT tenant_id FROM "user" WHERE email = 'user@example.com');

-- See what companies/data the tenant has
SELECT
    t.id as tenant_id,
    (SELECT COUNT(*) FROM "user" WHERE tenant_id = t.id) as users,
    (SELECT COUNT(*) FROM companies WHERE tenant_id = t.id) as companies,
    (SELECT COUNT(*) FROM user_invitations WHERE tenant_id = t.id) as invitations
FROM tenants t
WHERE t.id = 1;  -- Replace with actual tenant_id

-- ===================
-- STEP 2: DELETE USER ONLY (Keep Tenant)
-- ===================
-- Use when there are other users in the tenant

BEGIN;

-- Delete any pending invitations created by this user
DELETE FROM user_invitations
WHERE invited_by_id = 'USER_UUID';  -- Replace with actual user UUID

-- Delete the user
DELETE FROM "user"
WHERE id = 'USER_UUID';  -- Replace with actual user UUID

COMMIT;

-- ===================
-- STEP 3: DELETE USER AND ENTIRE TENANT
-- ===================
-- Use when this is the ONLY user in the tenant
-- WARNING: This deletes ALL data for the tenant!

BEGIN;

-- Get tenant_id for the user
-- Replace 'user@example.com' with actual email
DO $$
DECLARE
    v_tenant_id INT;
    v_user_id UUID;
BEGIN
    SELECT tenant_id, id INTO v_tenant_id, v_user_id
    FROM "user"
    WHERE email = 'user@example.com';

    -- Delete invitations
    DELETE FROM user_invitations WHERE tenant_id = v_tenant_id;

    -- Delete all aggregates for all companies in tenant
    DELETE FROM aggregates_hourly WHERE company_id IN (SELECT id FROM companies WHERE tenant_id = v_tenant_id);
    DELETE FROM aggregates_daily WHERE company_id IN (SELECT id FROM companies WHERE tenant_id = v_tenant_id);
    DELETE FROM aggregates_weekly WHERE company_id IN (SELECT id FROM companies WHERE tenant_id = v_tenant_id);
    DELETE FROM aggregates_monthly WHERE company_id IN (SELECT id FROM companies WHERE tenant_id = v_tenant_id);
    DELETE FROM aggregates_quarterly WHERE company_id IN (SELECT id FROM companies WHERE tenant_id = v_tenant_id);
    DELETE FROM aggregates_yearly WHERE company_id IN (SELECT id FROM companies WHERE tenant_id = v_tenant_id);

    -- Delete all transactions
    DELETE FROM transactions WHERE company_id IN (SELECT id FROM companies WHERE tenant_id = v_tenant_id);

    -- Delete all uploads
    DELETE FROM uploads WHERE company_id IN (SELECT id FROM companies WHERE tenant_id = v_tenant_id);

    -- Delete mapping templates
    DELETE FROM mapping_templates WHERE company_id IN (SELECT id FROM companies WHERE tenant_id = v_tenant_id);

    -- Delete rate limits
    DELETE FROM company_rate_limits WHERE company_id IN (SELECT id FROM companies WHERE tenant_id = v_tenant_id);

    -- Delete locations
    DELETE FROM locations WHERE company_id IN (SELECT id FROM companies WHERE tenant_id = v_tenant_id);

    -- Delete companies
    DELETE FROM companies WHERE tenant_id = v_tenant_id;

    -- Delete all users in tenant
    DELETE FROM "user" WHERE tenant_id = v_tenant_id;

    -- Delete the tenant
    DELETE FROM tenants WHERE id = v_tenant_id;

    RAISE NOTICE 'Deleted tenant % and all related data', v_tenant_id;
END $$;

COMMIT;

-- ===================
-- ALTERNATIVE: Simple Version (Manual Steps)
-- ===================
-- If you prefer not to use PL/pgSQL

BEGIN;

-- Step 1: Get the tenant_id (note it down)
SELECT tenant_id FROM "user" WHERE email = 'user@example.com';
-- Let's say tenant_id = 5

-- Step 2: Delete invitations
DELETE FROM user_invitations WHERE tenant_id = 5;

-- Step 3: Get company IDs for the tenant
SELECT id FROM companies WHERE tenant_id = 5;
-- Let's say company_ids = (10, 11)

-- Step 4: Delete company data in order
DELETE FROM aggregates_hourly WHERE company_id IN (10, 11);
DELETE FROM aggregates_daily WHERE company_id IN (10, 11);
DELETE FROM aggregates_weekly WHERE company_id IN (10, 11);
DELETE FROM aggregates_monthly WHERE company_id IN (10, 11);
DELETE FROM aggregates_quarterly WHERE company_id IN (10, 11);
DELETE FROM aggregates_yearly WHERE company_id IN (10, 11);
DELETE FROM transactions WHERE company_id IN (10, 11);
DELETE FROM uploads WHERE company_id IN (10, 11);
DELETE FROM mapping_templates WHERE company_id IN (10, 11);
DELETE FROM company_rate_limits WHERE company_id IN (10, 11);
DELETE FROM locations WHERE company_id IN (10, 11);
DELETE FROM companies WHERE tenant_id = 5;

-- Step 5: Delete user
DELETE FROM "user" WHERE tenant_id = 5;

-- Step 6: Delete tenant
DELETE FROM tenants WHERE id = 5;

COMMIT;

-- ===================
-- ANONYMIZE USER (GDPR Alternative)
-- ===================
-- Instead of deleting, anonymize for compliance

UPDATE "user"
SET email = 'deleted_' || id || '@deleted.local',
    full_name = 'Deleted User',
    hashed_password = NULL,
    is_active = false,
    updated_at = NOW()
WHERE id = 'USER_UUID';  -- Replace with actual user UUID
