"""
Clean up test data from the database.

This script removes:
- All users with test-* email pattern (UUID-based test emails: test-abc123@example.com)
- All users with known test prefix patterns (test-specific emails: newuser_456@example.com, loginuser_123@example.com, etc.)
- All tenants that only have test users
- All items belonging to test users or orphaned tenants
- All refresh tokens for test users

Supported test email prefixes:
- confirmreset, dbtoken, duplicate, emailtest, expiredtoken
- invalidatetokens, jwttest, loginuser, logout, meuser
- newuser, ratelimit, resetuser, shortpass, tokenreuse, unverified

Pattern: {prefix}_###@example.com (exactly 3 digits)

Usage:
    uv run python scripts/cleanup_test_data.py [--dry-run]
"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import delete, func, or_, select

from app.core.db import async_session_maker
from app.models import Item, RefreshToken, Tenant, User


async def cleanup_test_data(dry_run: bool = False):
    """Remove all test data from the database."""
    async with async_session_maker() as session:
        # Define test email patterns
        # Pattern 1: test-<uuid>@example.com (old UUID-based pattern)
        # Pattern 2: <testname>_<digits>@example.com (new test-specific pattern)
        # Only match specific test prefixes to avoid deleting legitimate emails

        test_name_prefixes = [
            "confirmreset",
            "dbtoken",
            "duplicate",
            "emailtest",
            "expiredtoken",
            "invalidatetokens",
            "jwttest",
            "loginuser",
            "logout",
            "meuser",
            "newuser",
            "ratelimit",
            "resetuser",
            "shortpass",
            "tokenreuse",
            "unverified",
        ]

        # Build patterns for each test prefix
        test_patterns = ["test-%@example.com"]  # Old UUID pattern
        for prefix in test_name_prefixes:
            # Match: prefix_###@example.com (exactly 3 digits)
            test_patterns.append(f"{prefix}\\_[0-9][0-9][0-9]@example.com")

        # Count before cleanup
        test_user_conditions = [User.email.like(pattern) for pattern in test_patterns]
        result = await session.execute(
            select(func.count(User.id)).where(or_(*test_user_conditions))
        )
        test_users_count = result.scalar()

        result = await session.execute(select(func.count(Tenant.id)))
        total_tenants = result.scalar()

        result = await session.execute(select(func.count(Item.id)))
        total_items = result.scalar()

        result = await session.execute(select(func.count(RefreshToken.id)))
        total_tokens = result.scalar()

        print("\n🔍 Current database state:")
        print(
            f"  - Test users (test-*@example.com, *_###@example.com): {test_users_count}"
        )
        print(f"  - Total tenants: {total_tenants}")
        print(f"  - Total items: {total_items}")
        print(f"  - Total refresh tokens: {total_tokens}")

        if dry_run:
            print("\n✋ DRY RUN - No changes will be made")
            return

        print("\n🧹 Starting cleanup...")

        # 1. Delete all refresh tokens for test users
        test_user_ids_subquery = select(User.id).where(or_(*test_user_conditions))
        result = await session.execute(
            delete(RefreshToken).where(RefreshToken.user_id.in_(test_user_ids_subquery))
        )
        tokens_deleted = result.rowcount
        print(f"  ✅ Deleted {tokens_deleted} refresh tokens")

        # 2. Delete all items belonging to test users
        result = await session.execute(
            delete(Item).where(Item.owner_id.in_(test_user_ids_subquery))
        )
        items_deleted = result.rowcount
        print(f"  ✅ Deleted {items_deleted} items")

        # 3. Get tenant IDs of test users (to delete orphaned tenants later)
        result = await session.execute(
            select(User.tenant_id).where(or_(*test_user_conditions)).distinct()
        )
        test_tenant_ids = [row[0] for row in result.all() if row[0] is not None]

        # 4. Delete all test users
        result = await session.execute(delete(User).where(or_(*test_user_conditions)))
        users_deleted = result.rowcount
        print(f"  ✅ Deleted {users_deleted} test users")

        # 5. Delete orphaned tenants (tenants with no users left)
        orphaned_tenants = 0
        for tenant_id in test_tenant_ids:
            result = await session.execute(
                select(func.count(User.id)).where(User.tenant_id == tenant_id)
            )
            user_count = result.scalar()

            if user_count == 0:
                await session.execute(delete(Tenant).where(Tenant.id == tenant_id))
                orphaned_tenants += 1

        print(f"  ✅ Deleted {orphaned_tenants} orphaned tenants")

        await session.commit()

        # Count after cleanup
        result = await session.execute(select(func.count(User.id)))
        remaining_users = result.scalar()

        result = await session.execute(select(func.count(Tenant.id)))
        remaining_tenants = result.scalar()

        result = await session.execute(select(func.count(Item.id)))
        remaining_items = result.scalar()

        print("\n✨ Cleanup complete!")
        print(f"  - Remaining users: {remaining_users}")
        print(f"  - Remaining tenants: {remaining_tenants}")
        print(f"  - Remaining items: {remaining_items}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Clean up test data from database")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be deleted without actually deleting",
    )
    args = parser.parse_args()

    asyncio.run(cleanup_test_data(dry_run=args.dry_run))
