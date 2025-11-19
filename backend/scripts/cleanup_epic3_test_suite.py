"""
Clean up Epic 3 test data created during pytest test runs.

This script is optimized for CI/CD integration:
- Fast execution for automated runs
- Silent mode for CI/CD pipelines
- Specifically targets @example.com test users' companies
- Pattern: Companies owned by test users only

Safety features:
- Transaction-wrapped with rollback on error
- Preserves production test user (brownbullforest@gmail.com)

Usage:
    # Normal mode (verbose)
    uv run python scripts/cleanup_epic3_test_suite.py

    # Silent mode for CI/CD
    uv run python scripts/cleanup_epic3_test_suite.py --silent
"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import and_, delete, func, select

from app.core.db import async_session_maker
from app.models import Company, Location, User

# Production test user email to preserve
PRODUCTION_TEST_USER = "brownbullforest@gmail.com"


async def cleanup_test_suite_data(silent: bool = False):
    """Remove companies and locations created during test execution."""
    async with async_session_maker() as session:
        try:
            # Get test user IDs (@example.com, excluding production test user)
            test_user_result = await session.execute(
                select(User.id).where(
                    and_(
                        User.email.like("%@example.com"),
                        User.email != PRODUCTION_TEST_USER,
                    )
                )
            )
            test_user_ids = [row[0] for row in test_user_result.all()]

            if not test_user_ids:
                if not silent:
                    print("✅ No test users found - nothing to clean up")
                return

            # Get tenant IDs of test users
            test_tenant_result = await session.execute(
                select(User.tenant_id).where(User.id.in_(test_user_ids)).distinct()
            )
            test_tenant_ids = [
                row[0] for row in test_tenant_result.all() if row[0] is not None
            ]

            if not test_tenant_ids:
                if not silent:
                    print("✅ No test tenants found - nothing to clean up")
                return

            # Count companies to be deleted
            result = await session.execute(
                select(func.count(Company.id)).where(
                    Company.tenant_id.in_(test_tenant_ids)
                )
            )
            companies_count = result.scalar()

            # Get company IDs for location deletion
            company_result = await session.execute(
                select(Company.id).where(Company.tenant_id.in_(test_tenant_ids))
            )
            company_ids = [row[0] for row in company_result.all()]

            # Count locations to be deleted
            if company_ids:
                result = await session.execute(
                    select(func.count(Location.id)).where(
                        Location.company_id.in_(company_ids)
                    )
                )
                locations_count = result.scalar()
            else:
                locations_count = 0

            if not silent:
                print("🧹 Cleaning up test suite data...")
                print(f"  - Companies to delete: {companies_count}")
                print(f"  - Locations to delete: {locations_count}")

            # Delete locations first (cascade will handle this, but explicit for clarity)
            locations_deleted = 0
            if company_ids:
                result = await session.execute(
                    delete(Location).where(Location.company_id.in_(company_ids))
                )
                locations_deleted = result.rowcount

            # Delete companies
            result = await session.execute(
                delete(Company).where(Company.tenant_id.in_(test_tenant_ids))
            )
            companies_deleted = result.rowcount

            await session.commit()

            if not silent:
                print(f"✅ Deleted {companies_deleted} companies")
                print(f"✅ Deleted {locations_deleted} locations")
                print("✨ Test suite cleanup complete!")

        except Exception as e:
            await session.rollback()
            if not silent:
                print(f"❌ Error during cleanup: {e}")
            raise


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Clean up Epic 3 test data from pytest runs"
    )
    parser.add_argument(
        "--silent",
        action="store_true",
        help="Silent mode for CI/CD (no output unless errors)",
    )
    args = parser.parse_args()

    asyncio.run(cleanup_test_suite_data(silent=args.silent))
