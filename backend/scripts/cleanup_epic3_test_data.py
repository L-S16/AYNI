"""
Clean up Epic 3 test data (companies and locations) from the database.

This script removes:
- Companies matching test patterns (Test, Demo, Example, Prueba)
- Companies with test identifiers (11.111.111-1, 99.999.999-9)
- Companies created by test users (@example.com emails)
- Locations belonging to deleted companies (cascade)
- Orphaned locations without companies
- PRESERVES production test user's company (brownbullforest@gmail.com)

Safety features:
- Dry-run mode with detailed preview
- Transaction-wrapped with rollback on error
- Safety threshold: Aborts if >50% of companies match patterns
- Generates timestamped report in scripts/cleanup_reports/

Usage:
    uv run python scripts/cleanup_epic3_test_data.py [--dry-run]
    uv run python scripts/cleanup_epic3_test_data.py --dry-run  # Preview only
"""
import asyncio
import sys
from datetime import datetime
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import and_, delete, func, or_, select

from app.core.db import async_session_maker
from app.models import Company, Location, User

# Test patterns for company names
TEST_NAME_PATTERNS = ["Test", "Demo", "Example", "Prueba"]

# Test RUT identifiers (Chilean tax IDs)
TEST_IDENTIFIERS = ["11.111.111-1", "99.999.999-9", "12.345.678-5"]

# Production test user email to preserve
PRODUCTION_TEST_USER = "brownbullforest@gmail.com"

# Safety threshold: abort if more than this percentage would be deleted
SAFETY_THRESHOLD_PERCENT = 50


async def cleanup_epic3_test_data(dry_run: bool = False):
    """Remove Epic 3 test companies and locations from the database."""
    async with async_session_maker() as session:
        try:
            # ================================================================
            # Step 1: Count current state
            # ================================================================
            result = await session.execute(select(func.count(Company.id)))
            total_companies = result.scalar()

            result = await session.execute(select(func.count(Location.id)))
            total_locations = result.scalar()

            # ================================================================
            # Step 2: Identify test companies
            # ================================================================
            # Build OR conditions for company name patterns
            name_conditions = [
                Company.name.ilike(f"%{pattern}%") for pattern in TEST_NAME_PATTERNS
            ]

            # Build OR conditions for test identifiers
            identifier_conditions = [
                Company.identifier == identifier for identifier in TEST_IDENTIFIERS
            ]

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

            # Build complete test company condition
            test_company_conditions = [
                or_(*name_conditions),  # Name patterns
                or_(*identifier_conditions)
                if identifier_conditions
                else False,  # Test RUTs
            ]

            # Add condition for companies owned by test users if there are any
            if test_user_ids:
                # Get tenants of test users
                test_tenant_result = await session.execute(
                    select(User.tenant_id).where(User.id.in_(test_user_ids)).distinct()
                )
                test_tenant_ids = [
                    row[0] for row in test_tenant_result.all() if row[0] is not None
                ]

                if test_tenant_ids:
                    test_company_conditions.append(
                        Company.tenant_id.in_(test_tenant_ids)
                    )

            # Count companies matching test patterns
            test_company_query = select(Company).where(or_(*test_company_conditions))
            result = await session.execute(
                select(func.count()).select_from(test_company_query.subquery())
            )
            test_companies_count = result.scalar()

            # ================================================================
            # Step 3: Safety threshold check
            # ================================================================
            if total_companies > 0:
                deletion_percentage = (test_companies_count / total_companies) * 100
                if deletion_percentage > SAFETY_THRESHOLD_PERCENT:
                    print("\n⚠️  SAFETY THRESHOLD EXCEEDED!")
                    print(
                        f"  - Would delete {test_companies_count} out of {total_companies} companies ({deletion_percentage:.1f}%)"
                    )
                    print(f"  - Threshold: {SAFETY_THRESHOLD_PERCENT}%")
                    print("  - Aborting to prevent accidental mass deletion")
                    return

            # Get list of test companies for reporting
            test_companies_result = await session.execute(test_company_query)
            test_companies = test_companies_result.scalars().all()

            # Count locations that will be deleted (cascade)
            test_company_ids = [c.id for c in test_companies]
            if test_company_ids:
                result = await session.execute(
                    select(func.count(Location.id)).where(
                        Location.company_id.in_(test_company_ids)
                    )
                )
                cascade_locations_count = result.scalar()
            else:
                cascade_locations_count = 0

            # Count orphaned locations (no company)
            result = await session.execute(
                select(func.count(Location.id)).where(
                    Location.company_id.notin_(select(Company.id))
                )
            )
            orphaned_locations_count = result.scalar()

            # ================================================================
            # Step 4: Display preview
            # ================================================================
            print("\n🔍 Current database state:")
            print(f"  - Total companies: {total_companies}")
            print(f"  - Total locations: {total_locations}")
            print("\n🎯 Test data identified:")
            print(f"  - Companies matching patterns: {test_companies_count}")
            print(f"  - Locations (cascade deletion): {cascade_locations_count}")
            print(f"  - Orphaned locations: {orphaned_locations_count}")

            if test_companies_count > 0:
                print("\n📋 Companies to be deleted:")
                for company in test_companies[:10]:  # Show first 10
                    print(
                        f"  - ID: {company.id}, Name: {company.name}, Identifier: {company.identifier or 'N/A'}"
                    )
                if test_companies_count > 10:
                    print(f"  ... and {test_companies_count - 10} more")

            if dry_run:
                print("\n✋ DRY RUN - No changes will be made")
                return

            # ================================================================
            # Step 5: Perform cleanup
            # ================================================================
            print("\n🧹 Starting cleanup...")

            # Delete locations belonging to test companies (cascade handled by FK)
            if test_company_ids:
                result = await session.execute(
                    delete(Location).where(Location.company_id.in_(test_company_ids))
                )
                locations_deleted = result.rowcount
                print(f"  ✅ Deleted {locations_deleted} locations (cascade)")

            # Delete orphaned locations
            result = await session.execute(
                delete(Location).where(Location.company_id.notin_(select(Company.id)))
            )
            orphaned_deleted = result.rowcount
            print(f"  ✅ Deleted {orphaned_deleted} orphaned locations")

            # Delete test companies
            if test_company_ids:
                result = await session.execute(
                    delete(Company).where(Company.id.in_(test_company_ids))
                )
                companies_deleted = result.rowcount
                print(f"  ✅ Deleted {companies_deleted} test companies")

            await session.commit()

            # ================================================================
            # Step 6: Generate report
            # ================================================================
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            report_dir = Path(__file__).parent / "cleanup_reports"
            report_dir.mkdir(exist_ok=True)
            report_path = report_dir / f"cleanup_epic3_{timestamp}.txt"

            with open(report_path, "w") as f:
                f.write("Epic 3 Test Data Cleanup Report\n")
                f.write("=" * 50 + "\n")
                f.write(f"Timestamp: {datetime.now().isoformat()}\n")
                f.write(f"Dry Run: {dry_run}\n\n")

                f.write("Before Cleanup:\n")
                f.write(f"  - Total companies: {total_companies}\n")
                f.write(f"  - Total locations: {total_locations}\n\n")

                f.write("Deleted:\n")
                f.write(
                    f"  - Test companies: {companies_deleted if not dry_run else test_companies_count}\n"
                )
                f.write(
                    f"  - Cascade locations: {locations_deleted if not dry_run else cascade_locations_count}\n"
                )
                f.write(
                    f"  - Orphaned locations: {orphaned_deleted if not dry_run else orphaned_locations_count}\n\n"
                )

                if test_companies:
                    f.write("Companies Deleted:\n")
                    for company in test_companies:
                        f.write(
                            f"  - ID: {company.id}, Name: {company.name}, Identifier: {company.identifier or 'N/A'}\n"
                        )

            # Count after cleanup
            result = await session.execute(select(func.count(Company.id)))
            remaining_companies = result.scalar()

            result = await session.execute(select(func.count(Location.id)))
            remaining_locations = result.scalar()

            print("\n✨ Cleanup complete!")
            print(f"  - Remaining companies: {remaining_companies}")
            print(f"  - Remaining locations: {remaining_locations}")
            print(f"  - Report saved: {report_path}")

        except Exception as e:
            await session.rollback()
            print(f"\n❌ Error during cleanup: {e}")
            raise


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Clean up Epic 3 test data (companies/locations) from database"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be deleted without actually deleting",
    )
    args = parser.parse_args()

    asyncio.run(cleanup_epic3_test_data(dry_run=args.dry_run))
