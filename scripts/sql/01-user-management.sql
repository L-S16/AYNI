-- ============================================================================
-- User Management Operations
-- ============================================================================
-- Operations: Premium upgrade, block/unblock, role changes, activation
-- Table: "user" (quoted because 'user' is a reserved word in PostgreSQL)
-- ============================================================================

-- ===================
-- INSPECT FIRST
-- ===================

-- Find user by email
SELECT id, email, full_name, is_active, is_superuser, role, tenant_id, created_at
FROM "user"
WHERE email = 'user@example.com';

-- List all users in a tenant
SELECT id, email, full_name, is_active, role
FROM "user"
WHERE tenant_id = 1
ORDER BY created_at;

-- ===================
-- BLOCK/UNBLOCK USER
-- ===================

-- Block a user (set is_active = false)
-- User will not be able to login
UPDATE "user"
SET is_active = false,
    updated_at = NOW()
WHERE email = 'user@example.com';

-- Unblock a user (set is_active = true)
UPDATE "user"
SET is_active = true,
    updated_at = NOW()
WHERE email = 'user@example.com';

-- ===================
-- CHANGE USER ROLE
-- ===================
-- Available roles: 'owner', 'manager', 'analyst', 'viewer'

-- Promote to owner
UPDATE "user"
SET role = 'owner',
    updated_at = NOW()
WHERE email = 'user@example.com';

-- Downgrade to viewer
UPDATE "user"
SET role = 'viewer',
    updated_at = NOW()
WHERE email = 'user@example.com';

-- Set as manager
UPDATE "user"
SET role = 'manager',
    updated_at = NOW()
WHERE email = 'user@example.com';

-- ===================
-- SUPERUSER STATUS
-- ===================

-- Make superuser (admin access)
UPDATE "user"
SET is_superuser = true,
    updated_at = NOW()
WHERE email = 'user@example.com';

-- Remove superuser status
UPDATE "user"
SET is_superuser = false,
    updated_at = NOW()
WHERE email = 'user@example.com';

-- ===================
-- PREMIUM / TIER UPGRADE
-- ===================
-- Premium status is managed via company_rate_limits table
-- Tiers: 'free', 'basic', 'pro', 'enterprise'

-- First, find the company for the user
SELECT c.id as company_id, c.name, u.email
FROM companies c
JOIN "user" u ON u.tenant_id = c.tenant_id
WHERE u.email = 'user@example.com';

-- Upgrade company to 'pro' tier (increases rate limits)
UPDATE company_rate_limits
SET tier = 'pro',
    requests_per_hour = 100,
    requests_per_day = 1000,
    updated_at = NOW()
WHERE company_id = 1;  -- Replace with actual company_id

-- Downgrade company to 'free' tier
UPDATE company_rate_limits
SET tier = 'free',
    requests_per_hour = 5,
    requests_per_day = 50,
    updated_at = NOW()
WHERE company_id = 1;  -- Replace with actual company_id

-- Insert rate limits if they don't exist (for new tier)
INSERT INTO company_rate_limits (company_id, endpoint, tier, requests_per_hour, requests_per_day, created_at, updated_at)
VALUES
    (1, 'data/validate', 'pro', 100, 1000, NOW(), NOW()),
    (1, 'data/preview', 'pro', 100, 1000, NOW(), NOW())
ON CONFLICT (company_id, endpoint)
DO UPDATE SET
    tier = EXCLUDED.tier,
    requests_per_hour = EXCLUDED.requests_per_hour,
    requests_per_day = EXCLUDED.requests_per_day,
    updated_at = NOW();

-- ===================
-- VERIFY EMAIL
-- ===================

-- Manually verify a user's email
UPDATE "user"
SET is_verified = true,
    updated_at = NOW()
WHERE email = 'user@example.com';

-- ===================
-- RESET DEMO FLAG
-- ===================

-- Reset demo_created flag (allows creating demo company again)
UPDATE "user"
SET demo_created = false,
    updated_at = NOW()
WHERE email = 'user@example.com';
