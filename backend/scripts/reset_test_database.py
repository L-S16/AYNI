"""
Reset the test database by truncating all tables and reinitializing.

⚠️  WARNING: This will DELETE ALL DATA in the database!
Only use in development/test environments.

Usage:
    uv run python scripts/reset_test_database.py [--confirm]
"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import text

from app.core.db import async_session_maker, init_db_async


async def reset_database(confirm: bool = False):
    """Reset the database by truncating all tables."""
    if not confirm:
        print("\n⚠️  WARNING: This will DELETE ALL DATA in the database!")
        print("\nThis script will:")
        print("  1. Truncate all tables (delete all rows)")
        print("  2. Reinitialize with superuser")
        print("\nTo proceed, run with --confirm flag")
        print("  uv run python scripts/reset_test_database.py --confirm")
        return

    async with async_session_maker() as session:
        print("\n🗑️  Truncating all tables...")

        # Disable foreign key checks temporarily
        await session.execute(text("SET session_replication_role = 'replica';"))

        # Truncate all tables
        tables = [
            "locations",
            "companies",
            "items",
            "refresh_tokens",
            "users",
            "tenants",
        ]

        for table in tables:
            try:
                await session.execute(text(f"TRUNCATE TABLE {table} CASCADE;"))
                print(f"  ✅ Truncated {table}")
            except Exception as e:
                print(f"  ⚠️  Could not truncate {table}: {e}")

        # Re-enable foreign key checks
        await session.execute(text("SET session_replication_role = 'origin';"))

        await session.commit()

        print("\n🔄 Reinitializing database with superuser...")
        await init_db_async(session)

        print("\n✨ Database reset complete!")
        print("  - All tables truncated")
        print("  - Superuser reinitialized")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Reset test database")
    parser.add_argument("--confirm", action="store_true", help="Confirm database reset")
    args = parser.parse_args()

    asyncio.run(reset_database(confirm=args.confirm))
