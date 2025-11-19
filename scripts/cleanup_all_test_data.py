#!/usr/bin/env python3
"""
Comprehensive Database Cleanup Script - Clean ALL Test Data

This script removes ALL test data from the database by:
1. Finding test users by email patterns
2. Finding their tenants
3. Deleting ALL data for those tenants (complete cascade)

IMPORTANT: This will clean up EVERYTHING associated with test users!
Use with caution and always run --dry-run first!

Default behavior:
- Finds users matching: test, example.com, demo, localhost, @test.
- Deletes their tenants and ALL associated data
- This will clean up 400+ tenants and 200+ users
"""

import argparse
import asyncio
import sys
from pathlib import Path
from typing import Any

# Add backend directory to Python path
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import async_engine
from app.models import Company, Location, RefreshToken, Tenant, User, UserInvitation

# NOTE: This script uses PATTERN-BASED deletion, not whitelisting
# It deletes users whose emails match the specified patterns
# Default patterns: test, example.com, demo, localhost, @test., staging, tmp
# These patterns are chosen to match test data only, but if you provide custom patterns,
# ensure they don't match production emails (e.g., don't use pattern "gmail" if you have khujta@gmail.com)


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


async def find_test_users(
    session: AsyncSession, patterns: list[str]
) -> list[tuple[Any, str, Any]]:
    """
    Find test users by email patterns. Returns (user_id, email, tenant_id) tuples

    PATTERN-BASED DELETION: Matches emails containing ANY of the specified patterns.
    Default patterns are safe for test data cleanup, but custom patterns could match production data!

    WARNING: If you provide custom patterns via --pattern flag, ensure they match ONLY test data!
    For example, don't use "gmail" if you have production users like khujta@gmail.com
    """
    test_users = []
    for pattern in patterns:
        result = await session.execute(
            select(User.id, User.email, User.tenant_id).where(
                User.email.ilike(f"%{pattern}%")
            )
        )
        users = result.all()
        test_users.extend(users)

    # Remove duplicates
    seen = set()
    unique_users = []
    for user_id, email, tenant_id in test_users:
        if user_id not in seen:
            seen.add(user_id)
            unique_users.append((user_id, email, tenant_id))

    return unique_users


async def cleanup_comprehensive(
    session: AsyncSession, user_ids: list[Any], tenant_ids: list[Any]
) -> dict[str, int]:
    """Delete all test data. Returns deletion counts."""
    counts = {
        "locations": 0,
        "companies": 0,
        "user_invitations": 0,
        "refresh_tokens": 0,
        "users": 0,
        "tenants": 0,
    }

    if not user_ids and not tenant_ids:
        return counts

    # Get company_ids for cascade
    company_ids = []
    if tenant_ids:
        result = await session.execute(
            select(Company.id).where(Company.tenant_id.in_(tenant_ids))
        )
        company_ids = [row[0] for row in result.all()]

    # 1. Delete locations
    if company_ids:
        result = await session.execute(
            select(Location).where(Location.company_id.in_(company_ids))
        )
        for loc in result.scalars().all():
            await session.delete(loc)
            counts["locations"] += 1

    # 2. Delete companies
    if tenant_ids:
        result = await session.execute(
            select(Company).where(Company.tenant_id.in_(tenant_ids))
        )
        for company in result.scalars().all():
            await session.delete(company)
            counts["companies"] += 1

    # 3. Delete user invitations
    if user_ids or tenant_ids:
        from sqlalchemy import or_

        conditions = []
        if user_ids:
            conditions.append(UserInvitation.invited_by.in_(user_ids))
        if tenant_ids:
            # Also delete invitations for the tenant (by email or tenant_id)
            conditions.append(UserInvitation.tenant_id.in_(tenant_ids))

        if conditions:
            result = await session.execute(
                select(UserInvitation).where(or_(*conditions))
            )
            for inv in result.scalars().all():
                await session.delete(inv)
                counts["user_invitations"] += 1

    # 4. Delete refresh tokens
    if user_ids:
        result = await session.execute(
            select(RefreshToken).where(RefreshToken.user_id.in_(user_ids))
        )
        for token in result.scalars().all():
            await session.delete(token)
            counts["refresh_tokens"] += 1

    # 5. Delete users
    if tenant_ids:
        result = await session.execute(
            select(User).where(User.tenant_id.in_(tenant_ids))
        )
        for user in result.scalars().all():
            await session.delete(user)
            counts["users"] += 1

    # 6. Delete tenants
    if tenant_ids:
        result = await session.execute(select(Tenant).where(Tenant.id.in_(tenant_ids)))
        for tenant in result.scalars().all():
            await session.delete(tenant)
            counts["tenants"] += 1

    return counts


async def run_cleanup(patterns: list[str], dry_run: bool = True, force: bool = False):
    """Main cleanup function"""
    print("=" * 80)
    print(
        "DRY RUN MODE - No changes will be made"
        if dry_run
        else "⚠️  ACTUAL DELETION MODE"
    )
    print("=" * 80)

    async with AsyncSession(async_engine) as session:
        try:
            # Count records before
            print("\n📊 Scanning database...")
            before = await count_all_records(session)
            for table, count in before.items():
                print(f"  {table}: {count} records")

            # Find test users
            print(f"\n🔍 Searching for test users with patterns: {patterns}")
            test_users = await find_test_users(session, patterns)
            user_ids = [uid for uid, _, _ in test_users]
            tenant_ids = list(set([tid for _, _, tid in test_users if tid is not None]))

            print(f"  Found {len(test_users)} test user(s)")
            print(f"  Found {len(tenant_ids)} test tenant(s)")

            if not test_users:
                print("\n✓ No test data found. Database is clean!")
                return

            # Safety check
            user_percent = (
                (len(test_users) / before["users"] * 100) if before["users"] > 0 else 0
            )
            tenant_percent = (
                (len(tenant_ids) / before["tenants"] * 100)
                if before["tenants"] > 0
                else 0
            )

            print("\n📊 Impact Analysis:")
            print(f"  Users: {len(test_users)}/{before['users']} ({user_percent:.1f}%)")
            print(
                f"  Tenants: {len(tenant_ids)}/{before['tenants']} ({tenant_percent:.1f}%)"
            )

            if (user_percent > 50 or tenant_percent > 50) and not force:
                print("\n⚠️  ERROR: Safety threshold exceeded (>50%)!")
                print("  If you're certain, re-run with --force flag.")
                sys.exit(1)

            # Preview deletions
            if dry_run:
                print("\n[DRY RUN] Would delete:")
                for _, email, tenant_id in test_users[:20]:
                    print(f"  - {email} (tenant: {tenant_id})")
                if len(test_users) > 20:
                    print(f"  ... and {len(test_users) - 20} more users")
                print("\nRun with --confirm to actually delete.")
            else:
                # Actual deletion
                total_to_delete = len(test_users) + len(tenant_ids)
                if not force:
                    print(
                        f"\n⚠️  About to delete {total_to_delete} users/tenants and ALL their data!"
                    )
                    confirm = input("\nType 'DELETE ALL' to confirm: ")
                    if confirm != "DELETE ALL":
                        print("Deletion cancelled.")
                        sys.exit(0)

                print("\n🗑️  Deleting test data...")
                counts = await cleanup_comprehensive(session, user_ids, tenant_ids)
                await session.commit()

                print("\n✅ Deletion complete!")
                print(
                    f"  Deleted: {counts['locations']} locations, {counts['companies']} companies"
                )
                print(
                    f"  Deleted: {counts['user_invitations']} invitations, {counts['refresh_tokens']} tokens"
                )
                print(
                    f"  Deleted: {counts['users']} users, {counts['tenants']} tenants"
                )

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
        description="Comprehensive database cleanup - removes ALL test data",
        epilog="""
Examples:
  # DRY RUN (safe - see what would be deleted)
  python cleanup_all_test_data.py --dry-run

  # ACTUAL DELETION
  python cleanup_all_test_data.py --confirm

  # Custom email patterns
  python cleanup_all_test_data.py --pattern "test" --pattern "staging" --confirm

  # Force (skip safety checks - DANGEROUS!)
  python cleanup_all_test_data.py --confirm --force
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
        "--pattern",
        action="append",
        dest="patterns",
        help="Email pattern to match (repeatable)",
    )
    parser.add_argument(
        "--force", action="store_true", help="Skip safety checks (DANGEROUS!)"
    )

    args = parser.parse_args()

    # Default patterns - very comprehensive!
    patterns = args.patterns or [
        "test",
        "example.com",
        "demo",
        "localhost",
        "@test.",
        "staging",
        "tmp",
    ]
    dry_run = not args.confirm

    asyncio.run(run_cleanup(patterns, dry_run=dry_run, force=args.force))


if __name__ == "__main__":
    main()
