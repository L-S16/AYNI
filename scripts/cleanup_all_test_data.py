#!/usr/bin/env python3
"""
Comprehensive Database Cleanup Script - Clean ALL Test Data

Story 4-0-2: Updated for Epic 4 models (transactions, aggregates, uploads, mapping_templates)
Source: Epic 3 Retrospective Action Item #2

This script removes ALL test data from the database by:
1. Finding test users by email patterns
2. Finding their tenants
3. Deleting ALL data for those tenants (complete cascade)

Tables Cleaned (in cascade order):
  Epic 4 Tables:
    - aggregates_yearly → aggregates_quarterly → aggregates_monthly
    - aggregates_weekly → aggregates_daily → aggregates_hourly
    - transactions → uploads → mapping_templates

  Core Tables:
    - locations → companies → user_invitations
    - refresh_tokens → users → tenants

Cascade Order Rationale (AC#2):
  1. Aggregates depend on transactions → delete aggregates first
  2. Transactions depend on uploads → delete transactions before uploads
  3. Uploads depend on mapping_templates → delete uploads before templates
  4. All Epic 4 tables depend on companies → delete Epic 4 data before company data

IMPORTANT: This will clean up EVERYTHING associated with test users!
Use with caution and always run --dry-run first!

Default behavior:
- Finds users matching: test, example.com, demo, localhost, @test.
- Deletes their tenants and ALL associated data
- Resets test users (khujta@gmail.com, brownbullforest@gmail.com) to baseline state

Graceful Degradation (AC#6):
- If Epic 4 models don't exist yet, the script continues with a warning
- This ensures CI/CD compatibility before Epic 4 feature stories are implemented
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
from app.models import (
    Company,
    CompanyRateLimit,  # Story 4.4: Per-company rate limiting
    Location,
    RefreshToken,
    Tenant,
    Transaction,  # Story 3.2: Already exists
    User,
    UserCompany,
    UserInvitation,
    UserRole,
)

# Epic 4 Models - Graceful import with fallback (AC#6: handle missing models)
# These models will be created in Epic 4 feature stories.
# The cleanup script must work before they exist (for CI/CD compatibility).
EPIC4_MODELS_AVAILABLE = True
EPIC4_MODELS_WARNING = ""
try:
    from app.models import (
        Upload,
        MappingTemplate,
        AggregateHourly,
        AggregateDaily,
        AggregateWeekly,
        AggregateMonthly,
        AggregateQuarterly,
        AggregateYearly,
    )
except ImportError as e:
    EPIC4_MODELS_AVAILABLE = False
    EPIC4_MODELS_WARNING = f"Epic 4 models not yet created: {e}"
    # Define placeholder classes so the script doesn't crash on references
    Upload = None  # type: ignore
    MappingTemplate = None  # type: ignore
    AggregateHourly = None  # type: ignore
    AggregateDaily = None  # type: ignore
    AggregateWeekly = None  # type: ignore
    AggregateMonthly = None  # type: ignore
    AggregateQuarterly = None  # type: ignore
    AggregateYearly = None  # type: ignore

# NOTE: This script uses PATTERN-BASED deletion, not whitelisting
# It deletes users whose emails match the specified patterns
# Default patterns: test, example.com, demo, localhost, @test., staging, tmp
# These patterns are chosen to match test data only, but if you provide custom patterns,
# ensure they don't match production emails (e.g., don't use pattern "gmail" if you have khujta@gmail.com)


async def count_all_records(session: AsyncSession) -> dict[str, int]:
    """Count all records in key tables including Epic 4 tables when available"""
    counts = {}

    # Core tables (always available)
    core_models = [
        (Tenant, "tenants"),
        (User, "users"),
        (Company, "companies"),
        (Location, "locations"),
        (RefreshToken, "refresh_tokens"),
        (UserInvitation, "user_invitations"),
        (Transaction, "transactions"),  # Story 3.2: Already exists
    ]

    for model, name in core_models:
        result = await session.execute(select(func.count()).select_from(model))
        counts[name] = result.scalar_one()

    # Epic 4 tables - only count if models exist (AC#4, AC#6)
    if EPIC4_MODELS_AVAILABLE:
        epic4_models = [
            (Upload, "uploads"),
            (MappingTemplate, "mapping_templates"),
            (AggregateHourly, "aggregates_hourly"),
            (AggregateDaily, "aggregates_daily"),
            (AggregateWeekly, "aggregates_weekly"),
            (AggregateMonthly, "aggregates_monthly"),
            (AggregateQuarterly, "aggregates_quarterly"),
            (AggregateYearly, "aggregates_yearly"),
        ]
        for model, name in epic4_models:
            try:
                result = await session.execute(select(func.count()).select_from(model))
                counts[name] = result.scalar_one()
            except Exception:
                # Table doesn't exist yet in database
                counts[name] = 0
    else:
        # Models not imported - show 0 with indication
        epic4_table_names = [
            "uploads",
            "mapping_templates",
            "aggregates_hourly",
            "aggregates_daily",
            "aggregates_weekly",
            "aggregates_monthly",
            "aggregates_quarterly",
            "aggregates_yearly",
        ]
        for name in epic4_table_names:
            counts[name] = 0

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
    """Delete all test data including Epic 4 tables. Returns deletion counts.

    Cascade Order (AC#2 - reverse dependency order):
    1. Epic 4 Aggregates: yearly → quarterly → monthly → weekly → daily → hourly
    2. Epic 4 Transactions (depends on aggregates being calculated)
    3. Epic 4 Uploads (transactions reference uploads)
    4. Epic 4 MappingTemplates (uploads may reference templates)
    5. Core: Locations → Companies → Invitations → Tokens → Users → Tenants
    """
    counts = {
        "locations": 0,
        "companies": 0,
        "user_invitations": 0,
        "refresh_tokens": 0,
        "users": 0,
        "tenants": 0,
        # Epic 4 tables (Story 4-0-2)
        "transactions": 0,
        "uploads": 0,
        "mapping_templates": 0,
        "aggregates_hourly": 0,
        "aggregates_daily": 0,
        "aggregates_weekly": 0,
        "aggregates_monthly": 0,
        "aggregates_quarterly": 0,
        "aggregates_yearly": 0,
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

    # ========================================================================
    # EPIC 4 DATA DELETION (AC#1, AC#2 - cascade order)
    # Delete in reverse dependency order: aggregates → transactions → uploads → templates
    # ========================================================================

    if company_ids:
        # E4.1: Delete aggregates_yearly first (reverse cascade - AC#2)
        if EPIC4_MODELS_AVAILABLE and AggregateYearly is not None:
            try:
                result = await session.execute(
                    select(AggregateYearly).where(
                        AggregateYearly.company_id.in_(company_ids)
                    )
                )
                for agg in result.scalars().all():
                    await session.delete(agg)
                    counts["aggregates_yearly"] += 1
            except Exception:
                pass  # Table doesn't exist yet

        # E4.2: Delete aggregates_quarterly
        if EPIC4_MODELS_AVAILABLE and AggregateQuarterly is not None:
            try:
                result = await session.execute(
                    select(AggregateQuarterly).where(
                        AggregateQuarterly.company_id.in_(company_ids)
                    )
                )
                for agg in result.scalars().all():
                    await session.delete(agg)
                    counts["aggregates_quarterly"] += 1
            except Exception:
                pass

        # E4.3: Delete aggregates_monthly
        if EPIC4_MODELS_AVAILABLE and AggregateMonthly is not None:
            try:
                result = await session.execute(
                    select(AggregateMonthly).where(
                        AggregateMonthly.company_id.in_(company_ids)
                    )
                )
                for agg in result.scalars().all():
                    await session.delete(agg)
                    counts["aggregates_monthly"] += 1
            except Exception:
                pass

        # E4.4: Delete aggregates_weekly
        if EPIC4_MODELS_AVAILABLE and AggregateWeekly is not None:
            try:
                result = await session.execute(
                    select(AggregateWeekly).where(
                        AggregateWeekly.company_id.in_(company_ids)
                    )
                )
                for agg in result.scalars().all():
                    await session.delete(agg)
                    counts["aggregates_weekly"] += 1
            except Exception:
                pass

        # E4.5: Delete aggregates_daily
        if EPIC4_MODELS_AVAILABLE and AggregateDaily is not None:
            try:
                result = await session.execute(
                    select(AggregateDaily).where(
                        AggregateDaily.company_id.in_(company_ids)
                    )
                )
                for agg in result.scalars().all():
                    await session.delete(agg)
                    counts["aggregates_daily"] += 1
            except Exception:
                pass

        # E4.6: Delete aggregates_hourly
        if EPIC4_MODELS_AVAILABLE and AggregateHourly is not None:
            try:
                result = await session.execute(
                    select(AggregateHourly).where(
                        AggregateHourly.company_id.in_(company_ids)
                    )
                )
                for agg in result.scalars().all():
                    await session.delete(agg)
                    counts["aggregates_hourly"] += 1
            except Exception:
                pass

        # E4.7: Delete transactions (after aggregates) - Transaction model exists from Story 3.2
        try:
            result = await session.execute(
                select(Transaction).where(Transaction.company_id.in_(company_ids))
            )
            for txn in result.scalars().all():
                await session.delete(txn)
                counts["transactions"] += 1
        except Exception:
            pass

        # E4.8: Delete uploads (after transactions)
        if EPIC4_MODELS_AVAILABLE and Upload is not None:
            try:
                result = await session.execute(
                    select(Upload).where(Upload.company_id.in_(company_ids))
                )
                for upload in result.scalars().all():
                    await session.delete(upload)
                    counts["uploads"] += 1
            except Exception:
                pass

        # E4.9: Delete mapping_templates (after uploads)
        if EPIC4_MODELS_AVAILABLE and MappingTemplate is not None:
            try:
                result = await session.execute(
                    select(MappingTemplate).where(
                        MappingTemplate.company_id.in_(company_ids)
                    )
                )
                for template in result.scalars().all():
                    await session.delete(template)
                    counts["mapping_templates"] += 1
            except Exception:
                pass

    # ========================================================================
    # CORE DATA DELETION (original logic)
    # ========================================================================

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

    # 2.5. Delete RLS test companies (Story 3-8)
    # These are created by test fixtures with 'rls-test-' identifier prefix
    result = await session.execute(
        select(Company).where(Company.identifier.like("rls-test-%"))
    )
    rls_test_companies = result.scalars().all()
    rls_tenant_ids = [c.tenant_id for c in rls_test_companies if c.tenant_id]

    for company in rls_test_companies:
        await session.delete(company)
        counts["companies"] += 1

    # 2.6. Delete orphaned tenants from RLS tests
    if rls_tenant_ids:
        for tenant_id in rls_tenant_ids:
            # Check if tenant has other companies
            company_count_result = await session.execute(
                select(func.count(Company.id)).where(Company.tenant_id == tenant_id)
            )
            if company_count_result.scalar_one() == 0:
                # No companies left, safe to delete tenant
                result = await session.execute(
                    select(Tenant).where(Tenant.id == tenant_id)
                )
                tenant = result.scalar_one_or_none()
                if tenant:
                    await session.delete(tenant)
                    counts["tenants"] += 1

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

    # 5. Delete users (by user_id OR tenant_id)
    if user_ids:
        result = await session.execute(select(User).where(User.id.in_(user_ids)))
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


async def cleanup_orphan_tenants(session: AsyncSession) -> dict[str, int]:
    """Delete orphaned tenants (tenants with no users). Returns deletion counts."""
    counts = {"tenants": 0}

    # Find tenants with no users
    result = await session.execute(
        select(Tenant.id).select_from(Tenant).outerjoin(User).where(User.id.is_(None))
    )
    orphan_tenant_ids = [row[0] for row in result.all()]

    if orphan_tenant_ids:
        for tenant_id in orphan_tenant_ids:
            result = await session.execute(select(Tenant).where(Tenant.id == tenant_id))
            tenant = result.scalar_one_or_none()
            if tenant:
                await session.delete(tenant)
                counts["tenants"] += 1

    return counts


async def reset_test_users_to_baseline(session: AsyncSession) -> None:
    """
    Reset test users (khujta@gmail.com, brownbullforest@gmail.com) to baseline state.

    This ensures both test users always have the SAME baseline setup (AC#3):
    - A verified account
    - One tenant each (separate tenants for isolation testing)
    - One company each named "Test Company A/B"
    - One primary location each
    - Owner role for their company
    - **NO** transactions, uploads, mapping_templates, or aggregates (AC#3)

    Strategy: Delete all existing data for these users, then recreate baseline.
    This is simpler than trying to update/merge existing data.

    Epic 4 Cascade Order (AC#3):
    1. Aggregates → Transactions → Uploads → MappingTemplates
    2. Then core data: Locations → Companies → Tenant → User
    """
    from app.core.security import get_password_hash

    print("\n🔧 Resetting test users to baseline state...")

    # STEP 0: Delete any orphaned test companies by identifier
    test_identifiers = ["76.123.456-7", "77.234.567-8"]
    for identifier in test_identifiers:
        result = await session.execute(
            select(Company).where(Company.identifier == identifier)
        )
        for company in result.scalars().all():
            await session.delete(company)
    await session.flush()

    # STEP 1: Delete ALL existing data for both test users
    test_emails = ["khujta@gmail.com", "brownbullforest@gmail.com"]

    for email in test_emails:
        result = await session.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()

        if user:
            # First, get all company_ids for this user's tenant (for Epic 4 deletion)
            company_ids = []
            if user.tenant_id:
                result = await session.execute(
                    select(Company.id).where(Company.tenant_id == user.tenant_id)
                )
                company_ids = [row[0] for row in result.all()]

            # ============================================================
            # EPIC 4 DATA DELETION (AC#3, Task 4.1-4.4)
            # Delete in reverse dependency order before company deletion
            # ============================================================
            if company_ids:
                # E4.4: Delete aggregates for test users' tenants
                if EPIC4_MODELS_AVAILABLE:
                    for agg_model in [
                        AggregateYearly,
                        AggregateQuarterly,
                        AggregateMonthly,
                        AggregateWeekly,
                        AggregateDaily,
                        AggregateHourly,
                    ]:
                        if agg_model is not None:
                            try:
                                result = await session.execute(
                                    select(agg_model).where(
                                        agg_model.company_id.in_(company_ids)
                                    )
                                )
                                for agg in result.scalars().all():
                                    await session.delete(agg)
                            except Exception:
                                pass  # Table doesn't exist yet

                # E4.3: Delete transactions for test users' tenants
                try:
                    result = await session.execute(
                        select(Transaction).where(
                            Transaction.company_id.in_(company_ids)
                        )
                    )
                    for txn in result.scalars().all():
                        await session.delete(txn)
                except Exception:
                    pass

                # E4.2: Delete uploads for test users' tenants
                if EPIC4_MODELS_AVAILABLE and Upload is not None:
                    try:
                        result = await session.execute(
                            select(Upload).where(Upload.company_id.in_(company_ids))
                        )
                        for upload in result.scalars().all():
                            await session.delete(upload)
                    except Exception:
                        pass

                # E4.1: Delete mapping_templates for test users' tenants
                if EPIC4_MODELS_AVAILABLE and MappingTemplate is not None:
                    try:
                        result = await session.execute(
                            select(MappingTemplate).where(
                                MappingTemplate.company_id.in_(company_ids)
                            )
                        )
                        for template in result.scalars().all():
                            await session.delete(template)
                    except Exception:
                        pass

                # Story 4.4: Delete rate limits for test users' companies
                try:
                    result = await session.execute(
                        select(CompanyRateLimit).where(
                            CompanyRateLimit.company_id.in_(company_ids)
                        )
                    )
                    for rate_limit in result.scalars().all():
                        await session.delete(rate_limit)
                except Exception:
                    pass

            await session.flush()  # Flush Epic 4 deletions before core deletions

            # ============================================================
            # CORE DATA DELETION (original logic)
            # ============================================================
            # Delete user's companies (cascade will delete locations, UserCompany links)
            if user.tenant_id:
                result = await session.execute(
                    select(Company).where(Company.tenant_id == user.tenant_id)
                )
                for company in result.scalars().all():
                    await session.delete(company)

                # Delete tenant
                result = await session.execute(
                    select(Tenant).where(Tenant.id == user.tenant_id)
                )
                tenant = result.scalar_one_or_none()
                if tenant:
                    await session.delete(tenant)

            # Delete the user
            await session.delete(user)
            print(f"  🗑️  Deleted existing data for {email}")

    await session.flush()

    # STEP 2: Create baseline for both users
    users_baseline = [
        {
            "email": "khujta@gmail.com",
            "full_name": "Test User A",
            "company_name": "Test Company A",
            "company_identifier": "76.123.456-7",
        },
        {
            "email": "brownbullforest@gmail.com",
            "full_name": "Test User B",
            "company_name": "Test Company B",
            "company_identifier": "77.234.567-8",
        },
    ]

    for user_data in users_baseline:
        # Create tenant
        tenant = Tenant()
        session.add(tenant)
        await session.flush()

        # Create user
        user = User(
            email=user_data["email"],
            hashed_password=get_password_hash("password.123"),
            full_name=user_data["full_name"],
            is_verified=True,
            tenant_id=tenant.id,
        )
        session.add(user)
        await session.flush()

        # Create company
        company = Company(
            tenant_id=tenant.id,
            name=user_data["company_name"],
            country="CL",
            identifier=user_data["company_identifier"],
            industry="Restaurant",
            timezone="America/Santiago",
            currency="CLP",
            fiscal_year_start=1,
            opt_in_benchmarking=False,
            is_demo=False,
        )
        session.add(company)
        await session.flush()

        # Create primary location
        location = Location(
            company_id=company.id,
            name="Casa Matriz",
            address="Av. Test 123, Santiago",
            is_primary=True,
        )
        session.add(location)
        await session.flush()

        # Create user-company association
        user_company = UserCompany(
            user_id=user.id,
            company_id=company.id,
            role=UserRole.OWNER,
        )
        session.add(user_company)
        await session.flush()

        # Story 4.4: Create enterprise tier rate limits for data endpoints
        # This allows test users to have high rate limits for development/testing
        data_endpoints = [
            "data/preview",
            "data/detect-format",
            "data/validate",
            "data/rejected-rows",
        ]
        for endpoint in data_endpoints:
            rate_limit = CompanyRateLimit(
                company_id=company.id,
                endpoint=endpoint,
                requests_per_hour=500,
                requests_per_day=2000,
                tier="enterprise",
            )
            session.add(rate_limit)
        await session.flush()

        print(
            f"  ✅ Reset {user_data['email']} to baseline (1 company, 1 location, enterprise tier)"
        )

    await session.commit()
    print("  ✅ Test users baseline reset complete!")


async def run_cleanup(patterns: list[str], dry_run: bool = True, force: bool = False):
    """Main cleanup function"""
    print("=" * 80)
    print(
        "DRY RUN MODE - No changes will be made"
        if dry_run
        else "⚠️  ACTUAL DELETION MODE"
    )
    print("=" * 80)

    # Epic 4 model availability warning (AC#6)
    if not EPIC4_MODELS_AVAILABLE:
        print(f"\n⚠️  Note: {EPIC4_MODELS_WARNING}")
        print(
            "    Epic 4 tables (uploads, mapping_templates, aggregates) will be skipped."
        )
        print("    This is expected until Epic 4 feature stories are implemented.\n")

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

            # Safety check (only if there are test users to delete)
            if test_users:
                user_percent = (
                    (len(test_users) / before["users"] * 100)
                    if before["users"] > 0
                    else 0
                )
                tenant_percent = (
                    (len(tenant_ids) / before["tenants"] * 100)
                    if before["tenants"] > 0
                    else 0
                )

                print("\n📊 Impact Analysis:")
                print(
                    f"  Users: {len(test_users)}/{before['users']} ({user_percent:.1f}%)"
                )
                print(
                    f"  Tenants: {len(tenant_ids)}/{before['tenants']} ({tenant_percent:.1f}%)"
                )

                if (user_percent > 50 or tenant_percent > 50) and not force:
                    print("\n⚠️  ERROR: Safety threshold exceeded (>50%)!")
                    print("  If you're certain, re-run with --force flag.")
                    sys.exit(1)

            # Preview deletions
            if dry_run:
                if test_users:
                    print("\n[DRY RUN] Would delete:")
                    for _, email, tenant_id in test_users[:20]:
                        print(f"  - {email} (tenant: {tenant_id})")
                    if len(test_users) > 20:
                        print(f"  ... and {len(test_users) - 20} more users")
                else:
                    print("\n✓ No pattern-matched test data found.")
                print("\nRun with --confirm to actually delete.")
            else:
                # Actual deletion
                if test_users:
                    total_to_delete = len(test_users) + len(tenant_ids)
                    if not force:
                        print(
                            f"\n⚠️  About to delete {total_to_delete} users/tenants and ALL their data!"
                        )
                        confirm = input("\nType 'DELETE ALL' to confirm: ")
                        if confirm != "DELETE ALL":
                            print("Deletion cancelled.")
                            sys.exit(0)

                    print("\n🗑️  Deleting pattern-matched test data...")
                    counts = await cleanup_comprehensive(session, user_ids, tenant_ids)
                    await session.commit()

                    print("\n✅ Pattern-matched deletion complete!")
                    # Epic 4 tables (Story 4-0-2)
                    epic4_total = (
                        counts["transactions"]
                        + counts["uploads"]
                        + counts["mapping_templates"]
                        + counts["aggregates_hourly"]
                        + counts["aggregates_daily"]
                        + counts["aggregates_weekly"]
                        + counts["aggregates_monthly"]
                        + counts["aggregates_quarterly"]
                        + counts["aggregates_yearly"]
                    )
                    if epic4_total > 0:
                        print(f"  Deleted Epic 4 data: {epic4_total} records")
                        print(
                            f"    - transactions: {counts['transactions']}, uploads: {counts['uploads']}, mapping_templates: {counts['mapping_templates']}"
                        )
                        print(
                            f"    - aggregates: hourly={counts['aggregates_hourly']}, daily={counts['aggregates_daily']}, "
                            f"weekly={counts['aggregates_weekly']}, monthly={counts['aggregates_monthly']}, "
                            f"quarterly={counts['aggregates_quarterly']}, yearly={counts['aggregates_yearly']}"
                        )
                    # Core tables
                    print(
                        f"  Deleted: {counts['locations']} locations, {counts['companies']} companies"
                    )
                    print(
                        f"  Deleted: {counts['user_invitations']} invitations, {counts['refresh_tokens']} tokens"
                    )
                    print(
                        f"  Deleted: {counts['users']} users, {counts['tenants']} tenants"
                    )
                else:
                    print("\n✓ No pattern-matched test data found.")

                # ALWAYS clean up orphan tenants and reset test users
                print("\n🧹 Cleaning up orphan tenants...")
                orphan_counts = await cleanup_orphan_tenants(session)
                await session.commit()
                print(f"  Deleted: {orphan_counts['tenants']} orphan tenants")

                # Show final counts
                after = await count_all_records(session)
                print("\n📊 Final database statistics:")
                for table, count in after.items():
                    deleted = before[table] - count
                    print(f"  {table}: {count} (deleted {deleted})")

                # Set up E2E test user after cleanup
                await reset_test_users_to_baseline(session)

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
