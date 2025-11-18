-- ============================================================================
-- Simple User Deletion Script
-- ============================================================================
-- INSTRUCTIONS:
--   1. Replace 'USER_EMAIL_OR_ID_HERE' below with the actual user email or UUID
--   2. Execute via Docker:
--      docker exec -i ayni-db-1 psql -U ayni_user -d ayni_dev < docs/sql/delete_user_simple.sql
--
-- EXAMPLES:
--   - By email: WHERE email = 'brownbullforest@gmail.com'
--   - By UUID:  WHERE id = '695f5239-d479-45f3-8ffd-e62a60e53bcc'::UUID
--
-- ⚠️  WARNING: This operation is IRREVERSIBLE
-- ============================================================================

BEGIN;

-- ============================================================================
-- STEP 1: Replace the WHERE clause below with your user identifier
-- ============================================================================

-- Show user info before deletion
SELECT
    '========================================' as "INFO",
    id as "User ID",
    email as "Email",
    full_name as "Name",
    is_verified as "Verified",
    created_at as "Created",
    (SELECT COUNT(*) FROM refresh_tokens WHERE user_id = "user".id) as "Refresh Tokens",
    (SELECT COUNT(*) FROM oauth_accounts WHERE user_id = "user".id) as "OAuth Accounts",
    (SELECT COUNT(*) FROM item WHERE owner_id = "user".id) as "Items"
FROM "user"
WHERE email = 'brownbullforest@gmail.com';  -- ⬅️ CHANGE THIS LINE

-- Delete related data (CASCADE order matters!)
DELETE FROM refresh_tokens
WHERE user_id IN (
    SELECT id FROM "user"
    WHERE email = 'brownbullforest@gmail.com'  -- ⬅️ CHANGE THIS LINE
);

DELETE FROM oauth_accounts
WHERE user_id IN (
    SELECT id FROM "user"
    WHERE email = 'brownbullforest@gmail.com'  -- ⬅️ CHANGE THIS LINE
);

DELETE FROM item
WHERE owner_id IN (
    SELECT id FROM "user"
    WHERE email = 'brownbullforest@gmail.com'  -- ⬅️ CHANGE THIS LINE
);

-- Delete the user
DELETE FROM "user"
WHERE email = 'brownbullforest@gmail.com';  -- ⬅️ CHANGE THIS LINE

-- Show confirmation
SELECT '✅ User deleted successfully!' as "Result";

COMMIT;
