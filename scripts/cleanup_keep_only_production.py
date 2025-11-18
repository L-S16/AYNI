#!/usr/bin/env python3
"""
Nuclear Cleanup - Keep Only Production User

This script removes EVERYTHING except the production user (brownbullforest@gmail.com)
and their associated tenant, companies, and locations.

What gets preserved:
- Production user (brownbullforest@gmail.com)
- Production user's tenant (if exists)
- Production user's companies (if exists)
- Production user's locations (if exists)
- Production user's refresh tokens

What gets deleted:
- ALL other users
- ALL other tenants
- ALL other companies and locations
- ALL other invitations and refresh tokens

IMPORTANT: This will delete ALL test data including orphaned tenants!
Use this to completely reset the database to a clean state while preserving production data.
"""

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.db import async_engine
from app.models import Company, Location, RefreshToken, Tenant, User, UserInvitation

# Production user email (the ONLY user to keep)
PRODUCTION_USER_EMAIL = "brownbullforest@gmail.com"


async def count_all_records(session: AsyncSession) -> dict[str, int]:
    """Count all records in key tables"""
    counts = {}
    for model, name in [
        (Tenant, "tenants"),
        (User, "users"),
        (Company, "companies"),
        (Location, "locations"),
        (RefreshToken, "refresh_tokens"),
        (UserInvitation, "user_invitations"),
    ]:
        result = await session.execute(select(func.count()).select_from(model))
        counts[name] = result.scalar_one()
    return counts


async def cleanup_everything_except_production(session: AsyncSession) -> dict[str, int]:
    """Delete ALL data except production user. Returns deletion counts."""
    counts = {
        "locations": 0,
        "companies": 0,
        "user_invitations": 0,
        "refresh_tokens": 0,
        "users": 0,
        "tenants": 0,
    }

    # Get production user ID and tenant (if they exist)
    result = await session.execute(
        select(User.id, User.tenant_id).where(User.email == PRODUCTION_USER_EMAIL)
    )
    production_user = result.first()

    if production_user:
        production_user_id, production_tenant_id = production_user
        print(f"\n✓ Found production user: {PRODUCTION_USER_EMAIL}")
        print(f"  User ID: {production_user_id}")
        print(f"  Tenant ID: {production_tenant_id}")
    else:
        print(f"\n⚠️  Production user {PRODUCTION_USER_EMAIL} not found!")
        print("  Will delete EVERYTHING")
        production_user_id = None
        production_tenant_id = None

    # Get production company IDs (if production tenant exists)
    production_company_ids = []
    if production_tenant_id:
        result = await session.execute(
            select(Company.id).where(Company.tenant_id == production_tenant_id)
        )
        production_company_ids = [row[0] for row in result.all()]

    # 1. Delete locations (except production tenant's)
    if production_company_ids:
        result = await session.execute(
            select(Location).where(Location.company_id.notin_(production_company_ids))
        )
    else:
        result = await session.execute(select(Location))

    for loc in result.scalars().all():
        await session.delete(loc)
        counts["locations"] += 1

    # 2. Delete companies (except production tenant's)
    if production_tenant_id:
        result = await session.execute(
            select(Company).where(Company.tenant_id != production_tenant_id)
        )
    else:
        result = await session.execute(select(Company))

    for company in result.scalars().all():
        await session.delete(company)
        counts["companies"] += 1

    # 3. Delete user invitations (except production tenant's)
    if production_tenant_id:
        result = await session.execute(
            select(UserInvitation).where(
                UserInvitation.tenant_id != production_tenant_id
            )
        )
    else:
        result = await session.execute(select(UserInvitation))

    for inv in result.scalars().all():
        await session.delete(inv)
        counts["user_invitations"] += 1

    # 4. Delete refresh tokens (except production user's)
    if production_user_id:
        result = await session.execute(
            select(RefreshToken).where(RefreshToken.user_id != production_user_id)
        )
    else:
        result = await session.execute(select(RefreshToken))

    for token in result.scalars().all():
        await session.delete(token)
        counts["refresh_tokens"] += 1

    # 5. Delete all users (except production user)
    if production_user_id:
        result = await session.execute(
            select(User).where(User.id != production_user_id)
        )
    else:
        result = await session.execute(select(User))

    for user in result.scalars().all():
        await session.delete(user)
        counts["users"] += 1

    # 6. Delete all tenants (except production user's tenant)
    if production_tenant_id:
        result = await session.execute(
            select(Tenant).where(Tenant.id != production_tenant_id)
        )
    else:
        result = await session.execute(select(Tenant))

    for tenant in result.scalars().all():
        await session.delete(tenant)
        counts["tenants"] += 1

    return counts


async def run_cleanup(dry_run: bool = True, force: bool = False):
    """Main cleanup function"""
    print("=" * 80)
    print(
        "DRY RUN MODE - No changes will be made"
        if dry_run
        else "⚠️  ACTUAL DELETION MODE"
    )
    print("=" * 80)
    print(f"\nProduction user (will be KEPT): {PRODUCTION_USER_EMAIL}")
    print("Production data preserved:")
    print("  - User account")
    print("  - User's tenant (if exists)")
    print("  - User's companies (if exists)")
    print("  - User's locations (if exists)")
    print("  - User's refresh tokens")
    print("\nALL other data will be DELETED!")

    async with AsyncSession(async_engine) as session:
        try:
            # Count records before
            print("\n📊 Scanning database...")
            before = await count_all_records(session)
            for table, count in before.items():
                print(f"  {table}: {count} records")

            if dry_run:
                print("\n[DRY RUN] Would delete ALL data except production user")
                print("Run with --confirm to actually delete.")
            else:
                # Actual deletion
                if not force:
                    print(
                        f"\n⚠️  About to delete EVERYTHING except {PRODUCTION_USER_EMAIL}!"
                    )
                    confirm = input("\nType 'DELETE ALL' to confirm: ")
                    if confirm != "DELETE ALL":
                        print("Deletion cancelled.")
                        sys.exit(0)

                print("\n🗑️  Deleting ALL test data...")
                counts = await cleanup_everything_except_production(session)
                await session.commit()

                print("\n✅ Deletion complete!")
                print(f"  Deleted: {counts['locations']} locations")
                print(f"  Deleted: {counts['companies']} companies")
                print(f"  Deleted: {counts['user_invitations']} invitations")
                print(f"  Deleted: {counts['refresh_tokens']} tokens")
                print(f"  Deleted: {counts['users']} users")
                print(f"  Deleted: {counts['tenants']} tenants")

                # Show final counts
                after = await count_all_records(session)
                print("\n📊 Final database statistics:")
                for table, count in after.items():
                    deleted = before[table] - count
                    print(f"  {table}: {count} (deleted {deleted})")

        except Exception as e:
            await session.rollback()
            print(f"\n❌ Error: {e}")
            raise


def main():
    parser = argparse.ArgumentParser(
        description="Nuclear cleanup - keep ONLY production user",
        epilog="""
Examples:
  # DRY RUN (safe - see what would be deleted)
  python cleanup_keep_only_production.py --dry-run

  # ACTUAL DELETION
  python cleanup_keep_only_production.py --confirm

  # Force (skip confirmation - DANGEROUS!)
  python cleanup_keep_only_production.py --confirm --force
        """,
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        default=True,
        help="Preview what would be deleted (default)",
    )
    parser.add_argument(
        "--confirm", action="store_true", help="Actually delete (disables dry-run)"
    )
    parser.add_argument(
        "--force", action="store_true", help="Skip confirmation (DANGEROUS!)"
    )

    args = parser.parse_args()
    dry_run = not args.confirm

    asyncio.run(run_cleanup(dry_run=dry_run, force=args.force))


if __name__ == "__main__":
    main()
