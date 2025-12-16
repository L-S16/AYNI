#!/usr/bin/env python3
"""
Setup Performance Index test data in production.

This script creates the necessary data to test the Performance Index feature:
1. Creates a test sector (PERF_TEST_SECTOR)
2. Creates 6 test companies with tenants (k≥5 for k-anonymity)
3. Creates sector averages for the past 12 months
4. Creates performance scores for the smoke test user's company
5. Updates the smoke test company to use the test sector

Run with: DATABASE_URL="your-connection-string" python scripts/setup_performance_index_test_data.py

To clean up: DATABASE_URL="your-connection-string" python scripts/cleanup_performance_index_test_data.py
"""
import os
import sys
from datetime import datetime

# Require DATABASE_URL from environment - never hardcode credentials
if "DATABASE_URL" not in os.environ:
    print("ERROR: DATABASE_URL environment variable is required")
    print(
        "Usage: DATABASE_URL='postgresql+psycopg://...' python scripts/setup_performance_index_test_data.py"
    )
    sys.exit(1)

DATABASE_URL = os.environ["DATABASE_URL"]

# ruff: noqa: E402
from sqlalchemy import create_engine, text


def subtract_months(dt: datetime, months: int) -> datetime:
    """Subtract months from a datetime, handling year boundaries."""
    year = dt.year
    month = dt.month - months

    while month <= 0:
        month += 12
        year -= 1

    # Handle day overflow (e.g., Jan 31 - 1 month = Dec 31, not Dec 28)
    day = min(dt.day, 28)  # Safe for all months
    return dt.replace(year=year, month=month, day=day)


# Constants for test data identification
TEST_SECTOR_CODE = "PERF_TEST_SECTOR"
TEST_SECTOR_NAME_ES = "Sector de Prueba - Performance Index"
TEST_SECTOR_NAME_EN = "Test Sector - Performance Index"
TEST_COMPANY_PREFIX = "PERF_TEST_CO_"
SMOKE_TEST_EMAIL = "smoketest@masmecrece.com"

# Performance tiers for test companies
# We need 6 companies to ensure k≥5 anonymity threshold
TEST_COMPANIES_CONFIG = [
    # (suffix, score_multiplier, tier) - multiplier affects their revenue vs sector avg
    ("TOP10", 1.5, "top_10"),  # 150% of sector avg -> top 10%
    ("TOP25_A", 1.2, "top_25"),  # 120% of sector avg -> top 25%
    ("TOP25_B", 1.1, "top_25"),  # 110% of sector avg -> top 25%
    ("TOP50_A", 0.9, "top_50"),  # 90% of sector avg -> top 50%
    ("TOP50_B", 0.8, "top_50"),  # 80% of sector avg -> top 50%
    ("REST", 0.5, "rest"),  # 50% of sector avg -> rest
]

# Sector average monthly revenue (base for calculations)
SECTOR_AVG_REVENUE = 10_000_000.0  # $10M CLP


def get_smoke_test_company_id(conn) -> tuple[int, int] | None:
    """Get the smoke test user's company ID and tenant ID."""
    result = conn.execute(
        text(
            """
            SELECT c.id, c.tenant_id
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
    return (row[0], row[1]) if row else None


def setup_performance_index_test_data():
    """Set up all test data for Performance Index verification."""
    engine = create_engine(DATABASE_URL)

    print("=" * 60)
    print("Setting up Performance Index test data")
    print("=" * 60)

    with engine.begin() as conn:
        # Step 1: Get smoke test company
        smoke_test_info = get_smoke_test_company_id(conn)
        if not smoke_test_info:
            print("ERROR: Smoke test user's company not found!")
            print(f"  Make sure {SMOKE_TEST_EMAIL} exists and has a company.")
            sys.exit(1)

        smoke_test_company_id, smoke_test_tenant_id = smoke_test_info
        print(
            f"Found smoke test company: id={smoke_test_company_id}, tenant_id={smoke_test_tenant_id}"
        )

        # Step 2: Check if test sector already exists
        result = conn.execute(
            text("SELECT id FROM sectors WHERE code = :code"),
            {"code": TEST_SECTOR_CODE},
        )
        existing_sector = result.fetchone()

        if existing_sector:
            sector_id = existing_sector[0]
            print(f"Test sector already exists: id={sector_id}")
        else:
            # Create test sector
            result = conn.execute(
                text(
                    """
                    INSERT INTO sectors (code, name_es, name_en, created_at)
                    VALUES (:code, :name_es, :name_en, NOW())
                    RETURNING id
                """
                ),
                {
                    "code": TEST_SECTOR_CODE,
                    "name_es": TEST_SECTOR_NAME_ES,
                    "name_en": TEST_SECTOR_NAME_EN,
                },
            )
            sector_id = result.fetchone()[0]
            print(f"Created test sector: id={sector_id}")

        # Step 3: Create test companies (for k-anonymity)
        test_company_ids = []

        for suffix, multiplier, tier in TEST_COMPANIES_CONFIG:
            company_name = f"{TEST_COMPANY_PREFIX}{suffix}"

            # Check if already exists
            result = conn.execute(
                text(
                    "SELECT id FROM companies WHERE name = :name AND deleted_at IS NULL"
                ),
                {"name": company_name},
            )
            existing = result.fetchone()

            if existing:
                test_company_ids.append(existing[0])
                print(
                    f"  Test company already exists: {company_name} (id={existing[0]})"
                )
                continue

            # Create tenant for this test company
            result = conn.execute(
                text("INSERT INTO tenants (created_at) VALUES (NOW()) RETURNING id")
            )
            tenant_id = result.fetchone()[0]

            # Create test company
            result = conn.execute(
                text(
                    """
                    INSERT INTO companies (
                        tenant_id, name, country, industry, timezone, currency,
                        sector_id, opt_in_benchmarking, is_demo, created_at, updated_at
                    ) VALUES (
                        :tenant_id, :name, 'CL', 'Test', 'America/Santiago', 'CLP',
                        :sector_id, true, false, NOW(), NOW()
                    )
                    RETURNING id
                """
                ),
                {
                    "tenant_id": tenant_id,
                    "name": company_name,
                    "sector_id": sector_id,
                },
            )
            company_id = result.fetchone()[0]
            test_company_ids.append(company_id)
            print(
                f"  Created test company: {company_name} (id={company_id}, tenant={tenant_id})"
            )

        print(f"Total test companies: {len(test_company_ids)}")

        # Step 4: Update smoke test company to use test sector
        conn.execute(
            text(
                """
                UPDATE companies
                SET sector_id = :sector_id, opt_in_benchmarking = true, updated_at = NOW()
                WHERE id = :company_id
            """
            ),
            {"sector_id": sector_id, "company_id": smoke_test_company_id},
        )
        print(
            f"Updated smoke test company (id={smoke_test_company_id}) to use test sector"
        )

        # Step 5: Create sector averages for 12 months
        print("\nCreating sector averages for 12 months...")
        today = datetime.utcnow().replace(
            day=1, hour=0, minute=0, second=0, microsecond=0
        )

        for i in range(12):
            period_month = subtract_months(today, i)

            # Check if already exists
            result = conn.execute(
                text(
                    """
                    SELECT id FROM sector_averages
                    WHERE sector_id = :sector_id AND period_month = :period_month
                """
                ),
                {"sector_id": sector_id, "period_month": period_month},
            )
            if result.fetchone():
                print(
                    f"  Sector average already exists for {period_month.strftime('%Y-%m')}"
                )
                continue

            # Slight variation by month (±10%)
            variation = 1.0 + (i % 3 - 1) * 0.05
            avg_revenue = SECTOR_AVG_REVENUE * variation

            conn.execute(
                text(
                    """
                    INSERT INTO sector_averages (
                        sector_id, period_month, avg_monthly_revenue,
                        companies_in_calculation, total_revenue_sum, created_at
                    ) VALUES (
                        :sector_id, :period_month, :avg_revenue,
                        :companies_count, :total_revenue, NOW()
                    )
                """
                ),
                {
                    "sector_id": sector_id,
                    "period_month": period_month,
                    "avg_revenue": avg_revenue,
                    "companies_count": len(TEST_COMPANIES_CONFIG)
                    + 1,  # +1 for smoke test company
                    "total_revenue": avg_revenue * (len(TEST_COMPANIES_CONFIG) + 1),
                },
            )
            print(
                f"  Created sector average for {period_month.strftime('%Y-%m')}: ${avg_revenue:,.0f}"
            )

        # Step 6: Create performance scores for smoke test company
        # Make it a "top_25" performer with upward trend
        print("\nCreating performance scores for smoke test company...")

        for i in range(12):
            period_month = subtract_months(today, i)

            # Check if already exists
            result = conn.execute(
                text(
                    """
                    SELECT id FROM performance_scores
                    WHERE company_id = :company_id AND period_month = :period_month
                """
                ),
                {"company_id": smoke_test_company_id, "period_month": period_month},
            )
            if result.fetchone():
                print(f"  Score already exists for {period_month.strftime('%Y-%m')}")
                continue

            # Create upward trend: older months lower, recent months higher
            # Range: 65-85 score (top_25 tier)
            base_score = 65 + (12 - i) * 1.5  # Increases from 65 to ~82 over 12 months

            # Determine tier based on score
            if base_score >= 90:
                tier = "top_10"
            elif base_score >= 75:
                tier = "top_25"
            elif base_score >= 50:
                tier = "top_50"
            else:
                tier = "rest"

            # Calculate revenues based on score
            sector_avg = SECTOR_AVG_REVENUE * (1.0 + (i % 3 - 1) * 0.05)
            company_avg = sector_avg * (base_score / 100)

            conn.execute(
                text(
                    """
                    INSERT INTO performance_scores (
                        company_id, sector_id, period_month,
                        company_avg_revenue, sector_avg_revenue, score,
                        companies_in_sector, tier, calculated_at, created_at, updated_at
                    ) VALUES (
                        :company_id, :sector_id, :period_month,
                        :company_avg, :sector_avg, :score,
                        :companies_count, :tier, NOW(), NOW(), NOW()
                    )
                """
                ),
                {
                    "company_id": smoke_test_company_id,
                    "sector_id": sector_id,
                    "period_month": period_month,
                    "company_avg": company_avg,
                    "sector_avg": sector_avg,
                    "score": base_score,
                    "companies_count": len(TEST_COMPANIES_CONFIG) + 1,
                    "tier": tier,
                },
            )
            print(
                f"  Created score for {period_month.strftime('%Y-%m')}: {base_score:.1f} ({tier})"
            )

        # Step 7: Create performance scores for test companies too
        print("\nCreating performance scores for test companies...")

        for idx, (suffix, multiplier, expected_tier) in enumerate(
            TEST_COMPANIES_CONFIG
        ):
            company_id = test_company_ids[idx]

            for i in range(12):
                period_month = subtract_months(today, i)

                # Check if already exists
                result = conn.execute(
                    text(
                        """
                        SELECT id FROM performance_scores
                        WHERE company_id = :company_id AND period_month = :period_month
                    """
                    ),
                    {"company_id": company_id, "period_month": period_month},
                )
                if result.fetchone():
                    continue

                # Score based on multiplier (multiplier * 100 = score when at exact multiplier)
                base_score = multiplier * 100 + (i % 5 - 2) * 2  # Small variation
                base_score = max(0, min(200, base_score))  # Clamp to valid range

                sector_avg = SECTOR_AVG_REVENUE * (1.0 + (i % 3 - 1) * 0.05)
                company_avg = sector_avg * (base_score / 100)

                conn.execute(
                    text(
                        """
                        INSERT INTO performance_scores (
                            company_id, sector_id, period_month,
                            company_avg_revenue, sector_avg_revenue, score,
                            companies_in_sector, tier, calculated_at, created_at, updated_at
                        ) VALUES (
                            :company_id, :sector_id, :period_month,
                            :company_avg, :sector_avg, :score,
                            :companies_count, :tier, NOW(), NOW(), NOW()
                        )
                    """
                    ),
                    {
                        "company_id": company_id,
                        "sector_id": sector_id,
                        "period_month": period_month,
                        "company_avg": company_avg,
                        "sector_avg": sector_avg,
                        "score": base_score,
                        "companies_count": len(TEST_COMPANIES_CONFIG) + 1,
                        "tier": expected_tier,
                    },
                )

            print(f"  Created 12 months of scores for {TEST_COMPANY_PREFIX}{suffix}")

    print("\n" + "=" * 60)
    print("Performance Index test data setup complete!")
    print("=" * 60)
    print(f"\nTest sector: {TEST_SECTOR_CODE} (id={sector_id})")
    print(f"Smoke test company updated: id={smoke_test_company_id}")
    print(f"Test companies created: {len(test_company_ids)}")
    print("\nYou can now:")
    print("1. Login with smoketest@masmecrece.com")
    print("2. Go to Dashboard > Annual Dashboard")
    print("3. See the Performance Index card with score and trend")
    print("\nTo clean up: python scripts/cleanup_performance_index_test_data.py")


if __name__ == "__main__":
    setup_performance_index_test_data()
