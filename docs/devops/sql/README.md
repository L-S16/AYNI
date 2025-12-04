# SQL Utility Scripts

This folder contains SQL scripts for database maintenance and operations.

## Available Scripts

### [companies.sql](./companies.sql)
Comprehensive SQL reference for company operations including:
- SELECT queries with various filters
- INSERT operations for manual company creation
- UPDATE operations for modifying company data
- DELETE operations with cascade handling
- Cleanup and maintenance queries
- Multi-tenant verification and RLS testing

**Quick Delete Example:**
```sql
-- Delete company and all locations
DELETE FROM public.locations WHERE company_id = 5;
DELETE FROM public.companies WHERE id = 5;
```

## User Deletion Scripts

### Quick Usage

The simplest way to delete a user:

```bash
# 1. Copy the simple script
cp docs/sql/delete_user_simple.sql /tmp/delete_user_temp.sql

# 2. Edit the file and replace 'brownbullforest@gmail.com' with your target user email
nano /tmp/delete_user_temp.sql

# 3. Execute the script
docker exec -i ayni-db-1 psql -U ayni_user -d ayni_dev < /tmp/delete_user_temp.sql

# 4. Clean up
rm /tmp/delete_user_temp.sql
```

### Available Scripts

#### 1. `delete_user_simple.sql` (Recommended)
- **Purpose**: Quick and simple user deletion
- **Best for**: One-time deletions during development
- **Usage**: Edit the script, replace email/ID in 4 places, execute

```sql
-- Example: Delete by email
WHERE email = 'user@example.com'

-- Example: Delete by UUID
WHERE id = '695f5239-d479-45f3-8ffd-e62a60e53bcc'::UUID
```

#### 2. `delete_user.sql` (Advanced)
- **Purpose**: Detailed user deletion with confirmation summary
- **Best for**: Production environments requiring audit trails
- **Features**:
  - Shows detailed summary before deletion
  - Counts all related records
  - Uses psql variables for safer execution

### What Gets Deleted

When you delete a user, the following related data is also removed:

1. **Refresh Tokens** (`refresh_tokens` table)
   - All JWT refresh tokens for the user
   - Ensures user cannot log back in with old tokens

2. **OAuth Accounts** (`oauth_accounts` table)
   - Google OAuth connections
   - Any other OAuth provider links

3. **Items** (`item` table)
   - Any items owned by the user
   - (Currently used for testing/demo purposes)

4. **User Record** (`user` table)
   - The main user account record

### Execution Methods

#### Method 1: Via Docker (Recommended)
```bash
# Create a temporary script with your changes
cp docs/sql/delete_user_simple.sql /tmp/delete_temp.sql
# Edit /tmp/delete_temp.sql with your user email/ID
docker exec -i ayni-db-1 psql -U ayni_user -d ayni_dev < /tmp/delete_temp.sql
rm /tmp/delete_temp.sql
```

#### Method 2: Direct psql
```bash
# If PostgreSQL is running locally
psql -U ayni_user -d ayni_dev -f docs/sql/delete_user_simple.sql
```

#### Method 3: One-liner (Quick Dev)
```bash
docker exec ayni-db-1 psql -U ayni_user -d ayni_dev -c "
DELETE FROM refresh_tokens WHERE user_id = (SELECT id FROM \"user\" WHERE email = 'user@example.com');
DELETE FROM oauth_accounts WHERE user_id = (SELECT id FROM \"user\" WHERE email = 'user@example.com');
DELETE FROM item WHERE owner_id = (SELECT id FROM \"user\" WHERE email = 'user@example.com');
DELETE FROM \"user\" WHERE email = 'user@example.com';
"
```

### Safety Tips

⚠️ **IMPORTANT**: User deletion is irreversible!

- **Always verify** the email/ID before executing
- **Test first** with a SELECT query to confirm the user exists:
  ```sql
  SELECT * FROM "user" WHERE email = 'user@example.com';
  ```
- **Use transactions** (BEGIN/COMMIT) to allow rollback if needed
- **Backup data** before bulk deletions
- **Never** delete users in production without proper approval

### Example Workflow

```bash
# 1. Verify user exists
docker exec ayni-db-1 psql -U ayni_user -d ayni_dev -c \
  "SELECT id, email, is_verified, created_at FROM \"user\" WHERE email = 'test@example.com';"

# 2. Copy and edit script
cp docs/sql/delete_user_simple.sql /tmp/delete.sql
sed -i "s/brownbullforest@gmail.com/test@example.com/g" /tmp/delete.sql

# 3. Execute deletion
docker exec -i ayni-db-1 psql -U ayni_user -d ayni_dev < /tmp/delete.sql

# 4. Verify deletion
docker exec ayni-db-1 psql -U ayni_user -d ayni_dev -c \
  "SELECT COUNT(*) FROM \"user\" WHERE email = 'test@example.com';"
# Should return 0

# 5. Clean up temp file
rm /tmp/delete.sql
```

### Troubleshooting

**Error: "update or delete on table violates foreign key constraint"**
- The script should handle this automatically by deleting in the correct order
- If you still see this, there may be additional foreign key relationships

**Error: "User not found"**
- Double-check the email or UUID
- Verify the user exists: `SELECT * FROM "user" WHERE email = 'email@example.com';`

**Need to recover deleted user?**
- User deletion is permanent
- Restore from database backup if available
- In development, you can re-register the user
