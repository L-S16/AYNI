#!/usr/bin/env python3
"""
Cleanup Performance Index test data from production.

This script safely removes all test data created by setup_performance_index_test_data.py:
1. Removes performance scores for test companies and smoke test company (for test sector)
2. Removes sector averages for test sector
3. Removes test companies and their tenants
4. Resets smoke test company's sector_id to NULL
5. Removes the test sector

Run with: DATABASE_URL="your-connection-string" python scripts/cleanup_performance_index_test_data.py

SAFETY: This script ONLY removes data tagged with PERF_TEST_* identifiers.
It will NOT affect any real production data.
"""
import os
import sys

# Require DATABASE_URL from environment - never hardcode credentials
if "DATABASE_URL" not in os.environ:
    print("ERROR: DATABASE_URL environment variable is required")
    print(
        "Usage: DATABASE_URL='postgresql+psycopg://...' python scripts/cleanup_performance_index_test_data.py"
    )
    sys.exit(1)

DATABASE_URL = os.environ["DATABASE_URL"]

# ruff: noqa: E402
from sqlalchemy import create_engine, text

# Constants - MUST match setup script
TEST_SECTOR_CODE = "PERF_TEST_SECTOR"
TEST_COMPANY_PREFIX = "PERF_TEST_CO_"
SMOKE_TEST_EMAIL = "smoketest@masmecrece.com"


def get_smoke_test_company_id(conn) -> int | None:
    """Get the smoke test user's company ID."""
    result = conn.execute(
        text(
            """
            SELECT c.id
            FROM companies c
            JOIN tenants t ON c.tenant_id = t.id
            JOIN "user" u ON u.tenant_id = t.id
            WHERE u.email = :email
            AND c.deleted_at IS NULL
            LIMIT 1
        """
        ),
        {"email": SMOKE_TEST_EMAIL},
    )
    row = result.fetchone()
    return row[0] if row else None


def cleanup_performance_index_test_data(dry_run: bool = False):
    """Remove all Performance Index test data."""
    engine = create_engine(DATABASE_URL)

    mode = "DRY RUN" if dry_run else "LIVE"
    print("=" * 60)
    print(f"Cleaning up Performance Index test data [{mode}]")
    print("=" * 60)

    with engine.begin() as conn:
        # Step 1: Get test sector ID
        result = conn.execute(
            text("SELECT id FROM sectors WHERE code = :code"),
            {"code": TEST_SECTOR_CODE},
        )
        sector_row = result.fetchone()

        if not sector_row:
            print(f"Test sector '{TEST_SECTOR_CODE}' not found. Nothing to clean up.")
            return

        sector_id = sector_row[0]
        print(f"Found test sector: id={sector_id}")

        # Step 2: Get smoke test company ID
        smoke_test_company_id = get_smoke_test_company_id(conn)
        if smoke_test_company_id:
            print(f"Found smoke test company: id={smoke_test_company_id}")

        # Step 3: Get test company IDs and their tenant IDs
        result = conn.execute(
            text(
                """
                SELECT id, tenant_id, name
                FROM companies
                WHERE name LIKE :prefix
                AND deleted_at IS NULL
            """
            ),
            {"prefix": f"{TEST_COMPANY_PREFIX}%"},
        )
        test_companies = result.fetchall()
        test_company_ids = [row[0] for row in test_companies]
        test_tenant_ids = [row[1] for row in test_companies]

        print(f"Found {len(test_companies)} test companies:")
        for cid, tid, name in test_companies:
            print(f"  - {name} (id={cid}, tenant={tid})")

        # Step 4: Delete performance scores for test sector
        result = conn.execute(
            text(
                "SELECT COUNT(*) FROM performance_scores WHERE sector_id = :sector_id"
            ),
            {"sector_id": sector_id},
        )
        score_count = result.fetchone()[0]
        print(f"\nPerformance scores to delete: {score_count}")

        if not dry_run and score_count > 0:
            conn.execute(
                text("DELETE FROM performance_scores WHERE sector_id = :sector_id"),
                {"sector_id": sector_id},
            )
            print(f"  Deleted {score_count} performance scores")

        # Step 5: Delete sector averages
        result = conn.execute(
            text("SELECT COUNT(*) FROM sector_averages WHERE sector_id = :sector_id"),
            {"sector_id": sector_id},
        )
        avg_count = result.fetchone()[0]
        print(f"Sector averages to delete: {avg_count}")

        if not dry_run and avg_count > 0:
            conn.execute(
                text("DELETE FROM sector_averages WHERE sector_id = :sector_id"),
                {"sector_id": sector_id},
            )
            print(f"  Deleted {avg_count} sector averages")

        # Step 6: Reset smoke test company's sector
        if smoke_test_company_id:
            result = conn.execute(
                text("SELECT sector_id FROM companies WHERE id = :id"),
                {"id": smoke_test_company_id},
            )
            current_sector = result.fetchone()

            if current_sector and current_sector[0] == sector_id:
                print(f"Smoke test company sector to reset: {sector_id} -> NULL")

                if not dry_run:
                    conn.execute(
                        text(
                            """
                            UPDATE companies
                            SET sector_id = NULL, updated_at = NOW()
                            WHERE id = :id
                        """
                        ),
                        {"id": smoke_test_company_id},
                    )
                    print("  Reset smoke test company sector to NULL")
            else:
                print(
                    f"Smoke test company not using test sector (current: {current_sector[0] if current_sector else 'NULL'})"
                )

        # Step 7: Delete test companies
        if test_company_ids:
            print(f"Test companies to delete: {len(test_company_ids)}")

            if not dry_run:
                # Delete companies first (due to FK constraints)
                for cid in test_company_ids:
                    conn.execute(
                        text("DELETE FROM companies WHERE id = :id"), {"id": cid}
                    )
                print(f"  Deleted {len(test_company_ids)} test companies")

        # Step 8: Delete test tenants (only those created for test companies)
        if test_tenant_ids:
            print(f"Test tenants to delete: {len(test_tenant_ids)}")

            if not dry_run:
                for tid in test_tenant_ids:
                    # Only delete if no other users/companies reference this tenant
                    result = conn.execute(
                        text(
                            """
                            SELECT COUNT(*) FROM (
                                SELECT 1 FROM "user" WHERE tenant_id = :tid
                                UNION ALL
                                SELECT 1 FROM companies WHERE tenant_id = :tid AND deleted_at IS NULL
                            ) AS refs
                        """
                        ),
                        {"tid": tid},
                    )
                    ref_count = result.fetchone()[0]

                    if ref_count == 0:
                        conn.execute(
                            text("DELETE FROM tenants WHERE id = :id"), {"id": tid}
                        )
                        print(f"    Deleted tenant {tid}")
                    else:
                        print(
                            f"    Skipped tenant {tid} (still has {ref_count} references)"
                        )

        # Step 9: Delete test sector
        print(f"Test sector to delete: {TEST_SECTOR_CODE} (id={sector_id})")

        if not dry_run:
            # Check no companies still reference this sector
            result = conn.execute(
                text(
                    "SELECT COUNT(*) FROM companies WHERE sector_id = :sector_id AND deleted_at IS NULL"
                ),
                {"sector_id": sector_id},
            )
            company_refs = result.fetchone()[0]

            if company_refs > 0:
                print(
                    f"  WARNING: {company_refs} companies still reference test sector"
                )
                print("  Sector NOT deleted")
            else:
                conn.execute(
                    text("DELETE FROM sectors WHERE id = :id"), {"id": sector_id}
                )
                print("  Deleted test sector")

    print("\n" + "=" * 60)
    if dry_run:
        print("DRY RUN complete - no changes made")
        print("Run without --dry-run to actually delete data")
    else:
        print("Performance Index test data cleanup complete!")
    print("=" * 60)


if __name__ == "__main__":
    # Check for flags
    dry_run = "--dry-run" in sys.argv or "-n" in sys.argv
    skip_confirm = "--yes" in sys.argv or "-y" in sys.argv

    if not dry_run and not skip_confirm:
        print("WARNING: This will permanently delete test data from production!")
        print("Run with --dry-run or -n to preview changes first.")
        response = input("Are you sure you want to continue? (yes/no): ")
        if response.lower() != "yes":
            print("Aborted.")
            sys.exit(0)

    cleanup_performance_index_test_data(dry_run=dry_run)
