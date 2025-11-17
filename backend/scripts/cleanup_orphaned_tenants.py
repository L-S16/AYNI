"""
Clean up orphaned tenants from the database.

Orphaned tenants are tenants that have NO users associated with them.
This happens when test users are deleted but their tenants remain.

Usage:
    uv run python scripts/cleanup_orphaned_tenants.py [--dry-run]
"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import delete, func, select

from app.core.db import async_session_maker
from app.models import Company, Tenant, User


async def cleanup_orphaned_tenants(dry_run: bool = False):
    """Remove all orphaned tenants (tenants with no users)."""
    async with async_session_maker() as session:
        # Get all tenant IDs
        result = await session.execute(select(Tenant.id))
        all_tenant_ids = [row[0] for row in result.all()]

        print(f"\n🔍 Scanning {len(all_tenant_ids)} tenants...")

        orphaned_count = 0
        orphaned_ids = []

        for tenant_id in all_tenant_ids:
            result = await session.execute(
                select(func.count(User.id)).where(User.tenant_id == tenant_id)
            )
            user_count = result.scalar()

            if user_count == 0:
                orphaned_count += 1
                orphaned_ids.append(tenant_id)

        print(f"\n📊 Found {orphaned_count} orphaned tenants (no users)")

        if dry_run:
            print("\n✋ DRY RUN - No changes will be made")
            if orphaned_count > 0:
                print(
                    f"\nWould delete tenant IDs: {orphaned_ids[:10]}{'...' if len(orphaned_ids) > 10 else ''}"
                )
            return

        if orphaned_count == 0:
            print("✨ No orphaned tenants found!")
            return

        # Delete companies for orphaned tenants first (foreign key constraint)
        print(f"\n🧹 Deleting companies for {orphaned_count} orphaned tenants...")
        result = await session.execute(
            delete(Company).where(Company.tenant_id.in_(orphaned_ids))
        )
        companies_deleted = result.rowcount
        print(f"✅ Deleted {companies_deleted} companies")

        # Now delete orphaned tenants
        print(f"🧹 Deleting {orphaned_count} orphaned tenants...")
        result = await session.execute(
            delete(Tenant).where(Tenant.id.in_(orphaned_ids))
        )
        await session.commit()

        print(f"✅ Deleted {result.rowcount} orphaned tenants")

        # Count remaining
        result = await session.execute(select(func.count(Tenant.id)))
        remaining = result.scalar()
        print(f"✨ Remaining tenants: {remaining}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Clean up orphaned tenants")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be deleted without actually deleting",
    )
    args = parser.parse_args()

    asyncio.run(cleanup_orphaned_tenants(dry_run=args.dry_run))
