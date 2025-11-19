-- Row-Level Security (RLS) Policies for Multi-Tenant Isolation
-- This file contains all RLS policies to enforce tenant isolation at the database level
-- CRITICAL: These policies prevent data leaks between tenants (NFR2.11-2.14)

-- ============================================================================
-- Enable RLS on all tenant-scoped tables
-- ============================================================================

-- Enable RLS and FORCE it to apply to table owners (important for tests!)
-- Without FORCE, RLS policies don't apply to the table owner (superuser)
-- CRITICAL: Table name is "user" (singular), not "users"
ALTER TABLE "user" ENABLE ROW LEVEL SECURITY;
ALTER TABLE "user" FORCE ROW LEVEL SECURITY;

ALTER TABLE companies ENABLE ROW LEVEL SECURITY;
ALTER TABLE companies FORCE ROW LEVEL SECURITY;

ALTER TABLE locations ENABLE ROW LEVEL SECURITY;
ALTER TABLE locations FORCE ROW LEVEL SECURITY;

ALTER TABLE user_invitations ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_invitations FORCE ROW LEVEL SECURITY;

-- Note: tenants table does NOT need RLS because:
--   1. It has no tenant_id column (it IS the tenant definition table)
--   2. Access control to tenants is managed at the application/API layer
--   3. RLS is for filtering rows within tenant-scoped tables, not for the tenant registry itself


-- ============================================================================
-- RLS Policy for users table
-- ============================================================================

-- CRITICAL: Drop ALL old/stale policies first (including ones from old migrations)
-- Table name is "user" (singular)
DROP POLICY IF EXISTS tenant_isolation_policy ON "user";
DROP POLICY IF EXISTS tenant_isolation_modify ON "user";
DROP POLICY IF EXISTS tenant_isolation_select ON "user";

-- Create single policy for ALL operations on user table
-- CRITICAL: No IS NULL check - this would create a security hole!
CREATE POLICY tenant_isolation_policy ON "user"
    FOR ALL
    USING (tenant_id = current_setting('app.current_tenant')::INTEGER);


-- ============================================================================
-- RLS Policy for companies table
-- ============================================================================

-- CRITICAL: Drop ALL old/stale policies first
DROP POLICY IF EXISTS tenant_isolation_policy ON companies;
DROP POLICY IF EXISTS tenant_isolation_modify ON companies;
DROP POLICY IF EXISTS tenant_isolation_select ON companies;

-- Create single policy for ALL operations on companies table
-- CRITICAL: No IS NULL check - this would create a security hole!
CREATE POLICY tenant_isolation_policy ON companies
    FOR ALL
    USING (tenant_id = current_setting('app.current_tenant')::INTEGER);


-- ============================================================================
-- RLS Policy for locations table
-- ============================================================================

-- CRITICAL: Drop ALL old/stale policies first
DROP POLICY IF EXISTS tenant_isolation_policy ON locations;
DROP POLICY IF EXISTS tenant_isolation_modify ON locations;
DROP POLICY IF EXISTS tenant_isolation_select ON locations;

-- Create single policy for ALL operations on locations table
-- CRITICAL: No IS NULL check - this would create a security hole!
CREATE POLICY tenant_isolation_policy ON locations
    FOR ALL
    USING (
        company_id IN (
            SELECT id FROM companies
            WHERE tenant_id = current_setting('app.current_tenant')::INTEGER
        )
    );


-- ============================================================================
-- RLS Policy for user_invitations table
-- ============================================================================

-- CRITICAL: Drop ALL old/stale policies first
DROP POLICY IF EXISTS tenant_isolation_policy ON user_invitations;
DROP POLICY IF EXISTS tenant_isolation_modify ON user_invitations;
DROP POLICY IF EXISTS tenant_isolation_select ON user_invitations;

-- Create single policy for ALL operations on user_invitations table
-- CRITICAL: No IS NULL check - this would create a security hole!
CREATE POLICY tenant_isolation_policy ON user_invitations
    FOR ALL
    USING (tenant_id = current_setting('app.current_tenant')::INTEGER);


-- ============================================================================
-- Verification Queries (for testing)
-- ============================================================================

-- To verify RLS policies are enabled, run:
-- SELECT tablename, rowsecurity FROM pg_tables WHERE schemaname = 'public';

-- To see all policies:
-- SELECT * FROM pg_policies WHERE schemaname = 'public';

-- To set tenant context manually:
-- SELECT set_config('app.current_tenant', '123', false);
