#!/usr/bin/env python3
"""
Database Cleanup Script for Test Data

This script safely removes test data from the database including:
- Test user accounts (email pattern matching)
- Orphaned refresh tokens and verification tokens
- Test companies and locations
- Invalid or duplicate invitation records

Safety features:
- Dry-run mode by default (--dry-run)
- Transaction-based with rollback on errors
- Safety threshold prevents mass deletion (>50% of users)
- Detailed cleanup report generation
"""

import argparse
import asyncio
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Add backend directory to Python path
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import async_engine
from app.models import Company, Location, RefreshToken, Tenant, User, UserInvitation

# NOTE: This script uses PATTERN-BASED deletion, not whitelisting
# It deletes users whose emails match the specified patterns (test, example.com, demo, localhost)
# Default patterns are chosen to match test data only, but if you provide custom patterns,
# ensure they don't match production emails (e.g., don't use pattern "gmail" if you have khujta@gmail.com)


class CleanupReport:
    """Tracks cleanup statistics and generates reports"""

    def __init__(self):
        self.start_time = datetime.now(timezone.utc)
        self.matched_emails: list[str] = []
        self.deletion_counts: dict[str, int] = {
            "users": 0,
            "refresh_tokens": 0,
            "user_invitations": 0,
            "companies": 0,
            "locations": 0,
        }
        self.patterns_used: list[str] = []
        self.dry_run = True
        self.total_users_before = 0

    def add_matched_email(self, email: str):
        """Add an email that matched the test patterns"""
        self.matched_emails.append(email)

    def add_deletion_count(self, table: str, count: int):
        """Record number of records to delete for a table"""
        if table in self.deletion_counts:
            self.deletion_counts[table] = count

    def generate_report(self) -> str:
        """Generate formatted cleanup report"""
        end_time = datetime.now(timezone.utc)
        duration = (end_time - self.start_time).total_seconds()

        report = []
        report.append("=" * 60)
        report.append("DATABASE CLEANUP REPORT")
        report.append("=" * 60)
        report.append(f"Timestamp: {self.start_time.strftime('%Y-%m-%d %H:%M:%S UTC')}")
        report.append(f"Mode: {'DRY RUN' if self.dry_run else 'ACTUAL DELETION'}")
        report.append(f"Duration: {duration:.2f} seconds")
        report.append("")

        # Email patterns
        report.append("Email Patterns Matched:")
        for pattern in self.patterns_used:
            report.append(f"  - {pattern}")
        report.append("")

        # Matched emails
        report.append(f"Matched Emails ({len(self.matched_emails)}):")
        for email in self.matched_emails[:20]:  # Show first 20
            report.append(f"  - {email}")
        if len(self.matched_emails) > 20:
            report.append(f"  ... and {len(self.matched_emails) - 20} more")
        report.append("")

        # Deletion counts
        report.append("Records to Delete:")
        total_deletions = sum(self.deletion_counts.values())
        for table, count in self.deletion_counts.items():
            report.append(f"  {table:20s}: {count:5d}")
        report.append(f"  {'TOTAL':20s}: {total_deletions:5d}")
        report.append("")

        # Safety check
        if self.total_users_before > 0:
            percent = (self.deletion_counts["users"] / self.total_users_before) * 100
            report.append(f"Safety Check: {percent:.1f}% of total users")
            if percent > 50:
                report.append(
                    "  ⚠️  WARNING: More than 50% of users would be deleted!"
                )
        report.append("")
        report.append("=" * 60)

        return "\n".join(report)

    def save_report(self, report_dir: Path):
        """Save report to file"""
        report_dir.mkdir(parents=True, exist_ok=True)
        timestamp = self.start_time.strftime("%Y%m%d_%H%M%S")
        filename = report_dir / f"cleanup_{timestamp}.txt"
        filename.write_text(self.generate_report())
        return filename


async def count_total_users(session: AsyncSession) -> int:
    """Count total users in database"""
    result = await session.execute(select(func.count()).select_from(User))
    return result.scalar_one()


async def find_test_users(
    session: AsyncSession, patterns: list[str]
) -> list[tuple[Any, str]]:
    """
    Find test users based on email patterns

    PATTERN-BASED DELETION: Matches emails containing ANY of the specified patterns.
    Default patterns (test, example.com, demo, localhost) are safe for test data cleanup.

    WARNING: If you provide custom patterns, ensure they match ONLY test data!
    For example, don't use "gmail" if you have production users like khujta@gmail.com

    Returns list of (user_id, email) tuples
    """
    test_users = []

    for pattern in patterns:
        result = await session.execute(
            select(User.id, User.email).where(User.email.ilike(f"%{pattern}%"))
        )
        users = result.all()
        test_users.extend(users)

    # Remove duplicates while preserving order
    seen = set()
    unique_users = []
    for user_id, email in test_users:
        if user_id not in seen:
            seen.add(user_id)
            unique_users.append((user_id, email))

    return unique_users


async def find_cascade_records(
    session: AsyncSession, user_ids: list[Any]
) -> dict[str, int]:
    """
    Find all records that should be cascade-deleted with test users

    Returns counts for each table
    """
    counts = {
        "refresh_tokens": 0,
        "user_invitations": 0,
        "companies": 0,
        "locations": 0,
    }

    if not user_ids:
        return counts

    # Refresh tokens
    result = await session.execute(
        select(func.count())
        .select_from(RefreshToken)
        .where(RefreshToken.user_id.in_(user_ids))
    )
    counts["refresh_tokens"] = result.scalar_one()

    # User invitations (invited_by or tenant_id based)
    # Get tenant_ids for test users
    result = await session.execute(
        select(User.tenant_id).where(User.id.in_(user_ids)).distinct()
    )
    tenant_ids = [row[0] for row in result.all() if row[0] is not None]

    conditions = []
    if user_ids:
        conditions.append(UserInvitation.invited_by.in_(user_ids))
    if tenant_ids:
        conditions.append(UserInvitation.tenant_id.in_(tenant_ids))

    if conditions:
        from sqlalchemy import or_
        result = await session.execute(
            select(func.count())
            .select_from(UserInvitation)
            .where(or_(*conditions))
        )
        counts["user_invitations"] = result.scalar_one()

    # Companies (owned by test users via tenant_id)
    # Get tenant_ids for test users
    result = await session.execute(
        select(User.tenant_id).where(User.id.in_(user_ids)).distinct()
    )
    tenant_ids = [row[0] for row in result.all()]

    if tenant_ids:
        result = await session.execute(
            select(func.count())
            .select_from(Company)
            .where(Company.tenant_id.in_(tenant_ids))
        )
        counts["companies"] = result.scalar_one()

        # Locations (for test companies)
        result = await session.execute(
            select(Company.id).where(Company.tenant_id.in_(tenant_ids))
        )
        company_ids = [row[0] for row in result.all()]

        if company_ids:
            result = await session.execute(
                select(func.count())
                .select_from(Location)
                .where(Location.company_id.in_(company_ids))
            )
            counts["locations"] = result.scalar_one()

    return counts


async def delete_test_data(
    session: AsyncSession, user_ids: list[Any], test_emails: list[str]
) -> dict[str, int]:
    """
    Delete test data in correct order (respecting foreign keys)

    Returns actual deletion counts
    """
    counts = {
        "locations": 0,
        "companies": 0,
        "user_invitations": 0,
        "refresh_tokens": 0,
        "users": 0,
    }

    if not user_ids:
        return counts

    # Get tenant_ids and company_ids first
    result = await session.execute(
        select(User.tenant_id).where(User.id.in_(user_ids)).distinct()
    )
    tenant_ids = [row[0] for row in result.all()]

    company_ids = []
    if tenant_ids:
        result = await session.execute(
            select(Company.id).where(Company.tenant_id.in_(tenant_ids))
        )
        company_ids = [row[0] for row in result.all()]

    # 1. Delete locations first (child of companies)
    if company_ids:
        result = await session.execute(
            select(Location).where(Location.company_id.in_(company_ids))
        )
        locations = result.scalars().all()
        for location in locations:
            await session.delete(location)
        counts["locations"] = len(locations)

    # 2. Delete companies
    if tenant_ids:
        result = await session.execute(
            select(Company).where(Company.tenant_id.in_(tenant_ids))
        )
        companies = result.scalars().all()
        for company in companies:
            await session.delete(company)
        counts["companies"] = len(companies)

    # 3. Delete user invitations
    conditions = []
    if user_ids:
        conditions.append(UserInvitation.invited_by.in_(user_ids))
    if tenant_ids:
        conditions.append(UserInvitation.tenant_id.in_(tenant_ids))

    if conditions:
        from sqlalchemy import or_
        result = await session.execute(
            select(UserInvitation).where(or_(*conditions))
        )
        invitations = result.scalars().all()
        for invitation in invitations:
            await session.delete(invitation)
        counts["user_invitations"] = len(invitations)

    # 4. Delete refresh tokens
    result = await session.execute(
        select(RefreshToken).where(RefreshToken.user_id.in_(user_ids))
    )
    tokens = result.scalars().all()
    for token in tokens:
        await session.delete(token)
    counts["refresh_tokens"] = len(tokens)

    # 5. Delete users last
    result = await session.execute(select(User).where(User.id.in_(user_ids)))
    users = result.scalars().all()
    for user in users:
        await session.delete(user)
    counts["users"] = len(users)

    return counts


async def cleanup_database(
    patterns: list[str], dry_run: bool = True, force: bool = False
) -> CleanupReport:
    """
    Main cleanup function

    Args:
        patterns: Email patterns to match (e.g., ['test', 'example.com'])
        dry_run: If True, only report what would be deleted
        force: If True, skip confirmation prompts
    """
    report = CleanupReport()
    report.dry_run = dry_run
    report.patterns_used = patterns

    async with AsyncSession(async_engine) as session:
        try:
            # Count total users for safety check
            total_users = await count_total_users(session)
            report.total_users_before = total_users
            print(f"\nTotal users in database: {total_users}")

            # Find test users
            print(f"\nSearching for test users with patterns: {patterns}")
            test_users = await find_test_users(session, patterns)
            user_ids = [user_id for user_id, _ in test_users]
            test_emails = [email for _, email in test_users]

            for _, email in test_users:
                report.add_matched_email(email)

            print(f"Found {len(test_users)} test user(s)")

            if not test_users:
                print("No test users found. Exiting.")
                return report

            # Safety check: prevent mass deletion
            percent = (len(test_users) / total_users * 100) if total_users > 0 else 0
            if percent > 50 and not force:
                print(
                    f"\n⚠️  ERROR: {percent:.1f}% of users match test patterns (>{len(test_users)} users)"
                )
                print(
                    "This exceeds the 50% safety threshold to prevent accidental mass deletion."
                )
                print("If you're certain, re-run with explicit confirmation.")
                sys.exit(1)

            # Find cascade records
            print("\nAnalyzing cascade deletions...")
            cascade_counts = await find_cascade_records(session, user_ids)

            # Update report
            report.add_deletion_count("users", len(test_users))
            for table, count in cascade_counts.items():
                report.add_deletion_count(table, count)

            # Print preview
            print("\n" + report.generate_report())

            # Confirmation for actual deletion
            if not dry_run:
                if not force and len(test_users) > 100:
                    print(
                        f"\n⚠️  You are about to delete {len(test_users)} users and all related data."
                    )
                    confirm = input("Type 'DELETE' to confirm: ")
                    if confirm != "DELETE":
                        print("Deletion cancelled.")
                        sys.exit(0)

                print("\nDeleting test data...")
                actual_counts = await delete_test_data(session, user_ids, test_emails)

                # Verify counts match
                for table, count in actual_counts.items():
                    if count != report.deletion_counts[table]:
                        print(
                            f"⚠️  Warning: {table} count mismatch (expected {report.deletion_counts[table]}, deleted {count})"
                        )

                await session.commit()
                print("✓ All deletions committed successfully")
            else:
                print("\n[DRY RUN] No changes made to database")

        except Exception as e:
            await session.rollback()
            print(f"\n❌ Error during cleanup: {e}")
            raise

    return report


def main():
    parser = argparse.ArgumentParser(
        description="Clean up test data from database",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Dry run with default patterns (safe, no changes)
  python cleanup_test_data.py --dry-run

  # Actual deletion with default patterns
  python cleanup_test_data.py --confirm

  # Custom patterns
  python cleanup_test_data.py --pattern "staging" --pattern "qa" --confirm

  # Force deletion without prompts (use with caution!)
  python cleanup_test_data.py --confirm --force
        """,
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        default=True,
        help="Show what would be deleted without actually deleting (default: True)",
    )
    parser.add_argument(
        "--confirm",
        action="store_true",
        help="Actually execute deletions (disables dry-run)",
    )
    parser.add_argument(
        "--pattern",
        action="append",
        help="Email pattern to match (can be specified multiple times). Default: test, example.com, demo, localhost",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Skip confirmation prompts (use with extreme caution!)",
    )

    args = parser.parse_args()

    # Default patterns if none specified
    patterns = args.pattern or ["test", "example.com", "demo", "localhost"]

    # Determine dry_run mode
    dry_run = not args.confirm

    if dry_run:
        print("=" * 60)
        print("DRY RUN MODE - No changes will be made")
        print("=" * 60)
    else:
        print("=" * 60)
        print("⚠️  ACTUAL DELETION MODE")
        print("=" * 60)

    # Run cleanup
    report = asyncio.run(cleanup_database(patterns, dry_run=dry_run, force=args.force))

    # Save report
    report_dir = Path(__file__).parent / "cleanup_reports"
    report_file = report.save_report(report_dir)
    print(f"\n✓ Report saved to: {report_file}")


if __name__ == "__main__":
    main()
