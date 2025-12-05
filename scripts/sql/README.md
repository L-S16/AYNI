# SQL Administrative Scripts

Scripts for common database operations that need to be performed directly on the database.

## Usage

Connect to the production database:
```bash
# Via Railway CLI
railway run psql

# Or directly with connection string
PGPASSWORD=<password> psql -h <host> -U postgres -d railway
```

## Scripts

| Script | Description |
|--------|-------------|
| [01-user-management.sql](01-user-management.sql) | Make user premium, block, activate, change role |
| [02-delete-upload.sql](02-delete-upload.sql) | Delete an upload and its transactions |
| [03-delete-company.sql](03-delete-company.sql) | Delete a company and all related data |
| [04-delete-user.sql](04-delete-user.sql) | Delete a user completely |
| [05-inspect-data.sql](05-inspect-data.sql) | Useful queries to inspect data before operations |
| [06-find-orphans.sql](06-find-orphans.sql) | Find orphan records, NULL FKs, and data integrity issues |

## Important Notes

1. **Always backup first** - Before any destructive operation
2. **Use transactions** - Wrap operations in `BEGIN; ... COMMIT;` or `ROLLBACK;`
3. **Verify IDs** - Always run the SELECT queries first to verify you're targeting the right data
4. **Cascade order** - Delete in dependency order to avoid FK violations

## Dependency Order (for deletions)

```
aggregates_* → transactions → uploads → mapping_templates
                    ↓
                companies → locations
                    ↓
                 tenants → users
```

## Quick Reference

```sql
-- Find user by email
SELECT id, email, is_active, tenant_id FROM "user" WHERE email = 'user@example.com';

-- Find company by name
SELECT id, name, tenant_id FROM companies WHERE name ILIKE '%company%';

-- Find uploads for a company
SELECT id, file_name, status, uploaded_at FROM uploads WHERE company_id = X;
```
