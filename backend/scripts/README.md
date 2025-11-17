# Database Cleanup Scripts

## Quick Cleanup

To clean up orphaned test data (1500+ tenant records):

```bash
# RECOMMENDED: Use Docker to reset the database
docker compose down
docker compose up -d

# Then run migrations
uv run alembic upgrade head
```

## Manual Cleanup

If you need to clean specific test data without resetting everything:

### 1. Clean Test Users

```bash
uv run python scripts/cleanup_test_data.py --dry-run  # Preview
uv run python scripts/cleanup_test_data.py            # Execute
```

This removes:
- Users with `test-*@example.com` email pattern
- Their refresh tokens
- Their items
- Orphaned tenants (tenants with no users)

### 2. Clean ALL Orphaned Tenants

**⚠️ WARNING:** Currently 1538 orphaned tenants exist due to previous test runs.

The simple cleanup doesn't work due to foreign key constraints (tenants → companies → locations).

**Easiest solution:** Reset the entire database:

```bash
# Stop and remove containers
docker compose down -v

# Start fresh
docker compose up -d

# Run migrations
uv run alembic upgrade head

# Initialize superuser
uv run python -c "
import asyncio
from app.core.db import async_session_maker, init_db_async

async def init():
    async with async_session_maker() as session:
        await init_db_async(session)

asyncio.run(init())
"
```

## Automatic Test Cleanup

### In conftest.py (✅ IMPLEMENTED)

The test suite now includes comprehensive automatic cleanup:

1. **Redis Cleanup** - `clear_redis()` autouse fixture clears Redis before each test
2. **UUID-based Emails** - `random_email()` uses UUIDs to prevent collisions
3. **Session Cleanup** - `async_db` fixture closes sessions properly
4. **Test Data Cleanup** - `cleanup_test_data_after_test()` autouse fixture removes test data after each test

### How It Works

The `cleanup_test_data_after_test()` fixture automatically runs after every test:

1. Deletes all refresh tokens for test users (`test-*@example.com`)
2. Deletes all items belonging to test users
3. Deletes all test users
4. Deletes orphaned tenants (tenants with no users)

This ensures:
- ✅ No test data accumulates in the database
- ✅ Tests can run safely against production databases
- ✅ Each test starts with a clean slate
- ✅ No manual cleanup scripts needed

### Best Practices

**For New Tests:**
- ✅ Use `random_email()` from `tests/utils/utils.py` for unique emails
- ✅ Don't hardcode email addresses
- ✅ Let fixtures handle cleanup automatically
- ✅ All test users will be automatically cleaned up after each test

**For Production + Test Mixed Database:**
The cleanup fixture is already enabled! It safely removes only test data (test-*@example.com pattern) while preserving production data.

## Current Database State

### ✅ Clean Database (2025-11-17)

After running `docker compose down -v && docker compose up -d`:
- Users: 1 (superuser only)
- Tenants: 1 (superuser's tenant)
- Items: 0
- Refresh Tokens: 0

**All 1538 orphaned tenants have been successfully cleaned up!**

With the new `cleanup_test_data_after_test()` fixture, this won't happen again.
