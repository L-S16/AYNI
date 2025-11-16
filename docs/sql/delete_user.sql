-- ============================================================================
-- Delete User Script
-- ============================================================================
-- Description: Safely delete a user and all their related data
-- Usage: Replace 'USER_EMAIL_HERE' with the actual user email
--        or replace 'USER_ID_HERE' with the actual user UUID
--
-- Execute with:
--   psql -U ayni_user -d ayni_dev -f delete_user.sql
--
-- Or via Docker:
--   docker exec -i ayni-db-1 psql -U ayni_user -d ayni_dev < delete_user.sql
--
-- IMPORTANT: This operation is irreversible. Make sure you have the correct
--            user email or ID before executing.
-- ============================================================================

-- Start a transaction to ensure atomicity
BEGIN;

-- Option 1: Set user email (recommended for safety)
-- Uncomment and set the email:
-- \set user_email 'brownbullforest@gmail.com'

-- Option 2: Set user ID directly (if you know the UUID)
-- Uncomment and set the ID:
-- \set user_id '695f5239-d479-45f3-8ffd-e62a60e53bcc'

-- ============================================================================
-- Safety Check: Display user information before deletion
-- ============================================================================
DO $$
DECLARE
    v_user_id UUID;
    v_user_email VARCHAR;
    v_user_name VARCHAR;
    v_created_at TIMESTAMP;
    v_is_verified BOOLEAN;
    v_refresh_token_count INTEGER;
    v_oauth_account_count INTEGER;
    v_item_count INTEGER;
BEGIN
    -- Get user ID from email (if using email option)
    -- Comment out this section if using user_id directly
    SELECT id, email, full_name, created_at, is_verified
    INTO v_user_id, v_user_email, v_user_name, v_created_at, v_is_verified
    FROM "user"
    WHERE email = :'user_email';  -- Change this to the user's email

    -- Or get user info from ID directly (uncomment if using user_id)
    -- SELECT id, email, full_name, created_at, is_verified
    -- INTO v_user_id, v_user_email, v_user_name, v_created_at, v_is_verified
    -- FROM "user"
    -- WHERE id = :'user_id'::UUID;

    IF v_user_id IS NULL THEN
        RAISE EXCEPTION 'User not found. Please check the email or ID and try again.';
    END IF;

    -- Count related records
    SELECT COUNT(*) INTO v_refresh_token_count FROM refresh_tokens WHERE user_id = v_user_id;
    SELECT COUNT(*) INTO v_oauth_account_count FROM oauth_accounts WHERE user_id = v_user_id;
    SELECT COUNT(*) INTO v_item_count FROM item WHERE owner_id = v_user_id;

    -- Display user information
    RAISE NOTICE '====================================================================';
    RAISE NOTICE 'USER DELETION SUMMARY';
    RAISE NOTICE '====================================================================';
    RAISE NOTICE 'User ID:         %', v_user_id;
    RAISE NOTICE 'Email:           %', v_user_email;
    RAISE NOTICE 'Full Name:       %', COALESCE(v_user_name, 'NULL');
    RAISE NOTICE 'Created At:      %', v_created_at;
    RAISE NOTICE 'Is Verified:     %', v_is_verified;
    RAISE NOTICE '--------------------------------------------------------------------';
    RAISE NOTICE 'Related Records to be Deleted:';
    RAISE NOTICE '  - Refresh Tokens:  %', v_refresh_token_count;
    RAISE NOTICE '  - OAuth Accounts:  %', v_oauth_account_count;
    RAISE NOTICE '  - Items:           %', v_item_count;
    RAISE NOTICE '====================================================================';
END $$;

-- ============================================================================
-- Deletion Process (in order to respect foreign key constraints)
-- ============================================================================

-- 1. Delete refresh tokens
DELETE FROM refresh_tokens
WHERE user_id = (SELECT id FROM "user" WHERE email = :'user_email');  -- Change email as needed

-- 2. Delete OAuth accounts
DELETE FROM oauth_accounts
WHERE user_id = (SELECT id FROM "user" WHERE email = :'user_email');  -- Change email as needed

-- 3. Delete items owned by the user
DELETE FROM item
WHERE owner_id = (SELECT id FROM "user" WHERE email = :'user_email');  -- Change email as needed

-- 4. Finally, delete the user
DELETE FROM "user"
WHERE email = :'user_email';  -- Change email as needed

-- ============================================================================
-- Confirmation
-- ============================================================================
DO $$
BEGIN
    RAISE NOTICE '====================================================================';
    RAISE NOTICE 'User and all related data have been successfully deleted.';
    RAISE NOTICE '====================================================================';
END $$;

-- Commit the transaction
COMMIT;

-- ============================================================================
-- Alternative: If using UUID directly, use this version instead
-- ============================================================================
-- Uncomment the section below if you prefer to delete by user ID:

/*
BEGIN;

-- Display user information
DO $$
DECLARE
    v_user_id UUID := 'USER_ID_HERE'::UUID;  -- Replace with actual UUID
    v_user_email VARCHAR;
    v_user_name VARCHAR;
    v_created_at TIMESTAMP;
    v_is_verified BOOLEAN;
    v_refresh_token_count INTEGER;
    v_oauth_account_count INTEGER;
    v_item_count INTEGER;
BEGIN
    SELECT id, email, full_name, created_at, is_verified
    INTO v_user_id, v_user_email, v_user_name, v_created_at, v_is_verified
    FROM "user"
    WHERE id = v_user_id;

    IF v_user_id IS NULL THEN
        RAISE EXCEPTION 'User not found with ID: %', v_user_id;
    END IF;

    -- Count related records
    SELECT COUNT(*) INTO v_refresh_token_count FROM refresh_tokens WHERE user_id = v_user_id;
    SELECT COUNT(*) INTO v_oauth_account_count FROM oauth_accounts WHERE user_id = v_user_id;
    SELECT COUNT(*) INTO v_item_count FROM item WHERE owner_id = v_user_id;

    RAISE NOTICE '====================================================================';
    RAISE NOTICE 'USER DELETION SUMMARY';
    RAISE NOTICE '====================================================================';
    RAISE NOTICE 'User ID:         %', v_user_id;
    RAISE NOTICE 'Email:           %', v_user_email;
    RAISE NOTICE 'Full Name:       %', COALESCE(v_user_name, 'NULL');
    RAISE NOTICE 'Created At:      %', v_created_at;
    RAISE NOTICE 'Is Verified:     %', v_is_verified;
    RAISE NOTICE '--------------------------------------------------------------------';
    RAISE NOTICE 'Related Records to be Deleted:';
    RAISE NOTICE '  - Refresh Tokens:  %', v_refresh_token_count;
    RAISE NOTICE '  - OAuth Accounts:  %', v_oauth_account_count;
    RAISE NOTICE '  - Items:           %', v_item_count;
    RAISE NOTICE '====================================================================';
END $$;

-- Delete related data
DELETE FROM refresh_tokens WHERE user_id = 'USER_ID_HERE'::UUID;
DELETE FROM oauth_accounts WHERE user_id = 'USER_ID_HERE'::UUID;
DELETE FROM item WHERE owner_id = 'USER_ID_HERE'::UUID;

-- Delete the user
DELETE FROM "user" WHERE id = 'USER_ID_HERE'::UUID;

RAISE NOTICE '====================================================================';
RAISE NOTICE 'User and all related data have been successfully deleted.';
RAISE NOTICE '====================================================================';

COMMIT;
*/
