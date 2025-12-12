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

# Epic 6 Models - Performance Index
# These models are used for benchmarking test data
EPIC6_MODELS_AVAILABLE = True
EPIC6_MODELS_WARNING = ""
try:
    from app.models import (
        Sector,
        SectorAverage,
        PerformanceScore,
    )
except ImportError as e:
    EPIC6_MODELS_AVAILABLE = False
    EPIC6_MODELS_WARNING = f"Epic 6 models not yet created: {e}"
    Sector = None  # type: ignore
    SectorAverage = None  # type: ignore
    PerformanceScore = None  # type: ignore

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
            # Flush transactions before uploads (FK constraint: transaction.upload_id)
            await session.flush()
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
    """Delete orphaned tenants (tenants with no users) and their cascade data.

    This handles the case where a tenant exists without users but still has
    companies, locations, transactions, uploads, and aggregates that need
    to be deleted in the correct FK order.
    """
    counts = {
        "tenants": 0,
        "companies": 0,
        "locations": 0,
        "transactions": 0,
        "uploads": 0,
        "aggregates": 0,
    }

    # Find tenants with no users
    result = await session.execute(
        select(Tenant.id).select_from(Tenant).outerjoin(User).where(User.id.is_(None))
    )
    orphan_tenant_ids = [row[0] for row in result.all()]

    if orphan_tenant_ids:
        # Get company_ids for orphan tenants
        result = await session.execute(
            select(Company.id).where(Company.tenant_id.in_(orphan_tenant_ids))
        )
        orphan_company_ids = [row[0] for row in result.all()]

        if orphan_company_ids:
            # Delete aggregates for orphan companies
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
                                agg_model.company_id.in_(orphan_company_ids)
                            )
                        )
                        for agg in result.scalars().all():
                            await session.delete(agg)
                            counts["aggregates"] += 1
                    except Exception:
                        pass

            # Delete transactions (BEFORE uploads due to FK)
            try:
                result = await session.execute(
                    select(Transaction).where(
                        Transaction.company_id.in_(orphan_company_ids)
                    )
                )
                for txn in result.scalars().all():
                    await session.delete(txn)
                    counts["transactions"] += 1
                await session.flush()  # Flush before uploads
            except Exception:
                pass

            # Delete uploads (AFTER transactions)
            if EPIC4_MODELS_AVAILABLE and Upload is not None:
                try:
                    result = await session.execute(
                        select(Upload).where(Upload.company_id.in_(orphan_company_ids))
                    )
                    for upload in result.scalars().all():
                        await session.delete(upload)
                        counts["uploads"] += 1
                except Exception:
                    pass

            # Delete mapping templates
            if EPIC4_MODELS_AVAILABLE and MappingTemplate is not None:
                try:
                    result = await session.execute(
                        select(MappingTemplate).where(
                            MappingTemplate.company_id.in_(orphan_company_ids)
                        )
                    )
                    for template in result.scalars().all():
                        await session.delete(template)
                except Exception:
                    pass

            # Delete locations
            try:
                result = await session.execute(
                    select(Location).where(Location.company_id.in_(orphan_company_ids))
                )
                for loc in result.scalars().all():
                    await session.delete(loc)
                    counts["locations"] += 1
            except Exception:
                pass

            # Delete companies
            result = await session.execute(
                select(Company).where(Company.id.in_(orphan_company_ids))
            )
            for company in result.scalars().all():
                await session.delete(company)
                counts["companies"] += 1

            await session.flush()

        # Now delete orphan tenants
        for tenant_id in orphan_tenant_ids:
            result = await session.execute(select(Tenant).where(Tenant.id == tenant_id))
            tenant = result.scalar_one_or_none()
            if tenant:
                await session.delete(tenant)
                counts["tenants"] += 1

    return counts


async def load_sample_transactions(
    session: AsyncSession,
    company_id: int,
    location_ids: list[int],
) -> None:
    """
    Load sample transaction data for multi-location dashboard testing.

    Creates realistic transaction data for Test Company A across 3 locations:
    - Casa Matriz (primary): ~50% of revenue, positive growth
    - Sucursal Las Condes: ~30% of revenue, moderate growth
    - Sucursal Ñuñoa: ~20% of revenue, slight decline (for testing alert colors)

    Data covers the last 3 months to enable annual and monthly dashboard views.
    """
    from datetime import date, datetime, timedelta
    from decimal import Decimal
    import random

    print("\n  📊 Loading sample transaction data for dashboard testing...")

    # Product catalog (Chilean restaurant items)
    products = [
        ("Empanada de Pino", Decimal("2500")),
        ("Pastel de Choclo", Decimal("8500")),
        ("Cazuela de Vacuno", Decimal("9500")),
        ("Lomo a lo Pobre", Decimal("12500")),
        ("Completo Italiano", Decimal("3500")),
        ("Churrasco Chacarero", Decimal("6500")),
        ("Caldillo de Congrio", Decimal("11500")),
        ("Curanto", Decimal("15500")),
        ("Sopaipillas", Decimal("1500")),
        ("Mote con Huesillo", Decimal("2000")),
        ("Pisco Sour", Decimal("4500")),
        ("Cerveza Artesanal", Decimal("3500")),
        ("Vino Carmenere Copa", Decimal("5000")),
        ("Agua Mineral", Decimal("1500")),
        ("Café Cortado", Decimal("2000")),
    ]

    # Transaction patterns per location (transactions per day, revenue weight)
    # Casa Matriz: High volume, 50% revenue
    # Las Condes: Medium volume, 30% revenue
    # Ñuñoa: Lower volume, 20% revenue
    location_patterns = [
        {"weight": 0.50, "txn_per_day": (15, 25), "growth": 0.15},  # Casa Matriz
        {"weight": 0.30, "txn_per_day": (10, 18), "growth": 0.08},  # Las Condes
        {
            "weight": 0.20,
            "txn_per_day": (5, 12),
            "growth": -0.05,
        },  # Ñuñoa (negative for testing)
    ]

    # Generate transactions for the last 90 days (3 months)
    today = date.today()
    start_date = today - timedelta(days=90)

    transaction_count = 0
    random.seed(42)  # Reproducible data

    for loc_idx, location_id in enumerate(location_ids):
        pattern = (
            location_patterns[loc_idx]
            if loc_idx < len(location_patterns)
            else location_patterns[-1]
        )

        current_date = start_date
        while current_date <= today:
            # Skip some days randomly (closed days)
            if random.random() < 0.1:  # 10% chance of no transactions
                current_date += timedelta(days=1)
                continue

            # Number of transactions for this day
            min_txn, max_txn = pattern["txn_per_day"]
            num_transactions = random.randint(min_txn, max_txn)

            for _ in range(num_transactions):
                # Random product
                product_name, base_price = random.choice(products)

                # Random quantity (1-5 items)
                quantity = random.randint(1, 5)

                # Price with some variation
                unit_price = base_price * Decimal(str(random.uniform(0.95, 1.05)))

                # Random time during business hours (11:00 - 22:00)
                hour = random.randint(11, 21)
                minute = random.randint(0, 59)
                txn_datetime = datetime.combine(
                    current_date, datetime.min.time().replace(hour=hour, minute=minute)
                )

                # Generate unique transaction ID
                txn_id = f"TXN-{location_id}-{current_date.strftime('%Y%m%d')}-{transaction_count:06d}"

                # Generate product_id from product name
                prod_id = product_name.replace(" ", "-").upper()[:20]

                transaction = Transaction(
                    company_id=company_id,
                    location_id=location_id,
                    transaction_dt=txn_datetime,
                    transaction_id=txn_id,
                    product_id=prod_id,
                    quantity=float(quantity),
                    price_total=float(
                        (unit_price * quantity).quantize(Decimal("0.01"))
                    ),
                    price_unit=float(unit_price.quantize(Decimal("0.01"))),
                    description=product_name,
                    category="Comida" if base_price >= Decimal("5000") else "Bebida",
                )
                session.add(transaction)
                transaction_count += 1

            current_date += timedelta(days=1)

        # Flush per location to avoid memory issues
        await session.flush()

    await session.commit()
    print(
        f"  ✅ Loaded {transaction_count} sample transactions across {len(location_ids)} locations"
    )

    # Trigger aggregation for the sample data
    await trigger_sample_data_aggregation(session, company_id, location_ids)


async def trigger_sample_data_aggregation(
    session: AsyncSession,
    company_id: int,
    location_ids: list[int],
) -> None:
    """
    Trigger aggregation for the sample transaction data.

    This creates aggregate records (daily, monthly, yearly) so the dashboard
    can display meaningful data without waiting for Celery tasks.
    """
    from datetime import datetime
    from sqlalchemy import func as sqlfunc

    print("  🔄 Generating aggregates for sample data...")

    if not EPIC4_MODELS_AVAILABLE:
        print("  ⚠️  Skipping aggregation - Epic 4 models not available")
        return

    # Generate daily aggregates (query all transactions for the company)
    daily_count = 0
    for location_id in location_ids:
        # Query transactions grouped by date
        result = await session.execute(
            select(
                sqlfunc.date(Transaction.transaction_dt).label("txn_date"),
                sqlfunc.count(Transaction.id).label("txn_count"),
                sqlfunc.sum(Transaction.price_total).label("total_revenue"),
                sqlfunc.sum(Transaction.quantity).label("total_quantity"),
                sqlfunc.count(sqlfunc.distinct(Transaction.product_id)).label(
                    "unique_products"
                ),
            )
            .where(Transaction.company_id == company_id)
            .where(Transaction.location_id == location_id)
            .group_by(sqlfunc.date(Transaction.transaction_dt))
        )
        daily_data = result.all()

        for row in daily_data:
            txn_date, txn_count, total_revenue, total_quantity, unique_products = row
            if txn_date is None:
                continue  # Skip rows with no date
            avg_value = float(total_revenue / txn_count) if txn_count > 0 else 0.0

            # Convert date to datetime for period_start
            period_start = datetime.combine(txn_date, datetime.min.time())

            aggregate = AggregateDaily(
                company_id=company_id,
                location_id=location_id,
                period_start=period_start,
                revenue_sum=float(total_revenue or 0),
                transaction_count=int(txn_count or 0),
                avg_transaction_value=avg_value,
                quantity_sum=float(total_quantity or 0),
            )
            session.add(aggregate)
            daily_count += 1

        await session.flush()

    # Generate monthly aggregates
    monthly_count = 0
    for location_id in location_ids:
        result = await session.execute(
            select(
                sqlfunc.extract("year", Transaction.transaction_dt).label("year"),
                sqlfunc.extract("month", Transaction.transaction_dt).label("month"),
                sqlfunc.count(Transaction.id).label("txn_count"),
                sqlfunc.sum(Transaction.price_total).label("total_revenue"),
                sqlfunc.sum(Transaction.quantity).label("total_quantity"),
                sqlfunc.count(sqlfunc.distinct(Transaction.product_id)).label(
                    "unique_products"
                ),
            )
            .where(Transaction.company_id == company_id)
            .where(Transaction.location_id == location_id)
            .group_by(
                sqlfunc.extract("year", Transaction.transaction_dt),
                sqlfunc.extract("month", Transaction.transaction_dt),
            )
        )
        monthly_data = result.all()

        for row in monthly_data:
            year, month, txn_count, total_revenue, total_quantity, unique_products = row
            if year is None or month is None:
                continue
            avg_value = float(total_revenue / txn_count) if txn_count > 0 else 0.0
            period_start = datetime(int(year), int(month), 1)

            aggregate = AggregateMonthly(
                company_id=company_id,
                location_id=location_id,
                period_start=period_start,
                revenue_sum=float(total_revenue or 0),
                transaction_count=int(txn_count or 0),
                avg_transaction_value=avg_value,
                quantity_sum=float(total_quantity or 0),
            )
            session.add(aggregate)
            monthly_count += 1

        await session.flush()

    # Generate yearly aggregates
    yearly_count = 0
    for location_id in location_ids:
        result = await session.execute(
            select(
                sqlfunc.extract("year", Transaction.transaction_dt).label("year"),
                sqlfunc.count(Transaction.id).label("txn_count"),
                sqlfunc.sum(Transaction.price_total).label("total_revenue"),
                sqlfunc.sum(Transaction.quantity).label("total_quantity"),
                sqlfunc.count(sqlfunc.distinct(Transaction.product_id)).label(
                    "unique_products"
                ),
            )
            .where(Transaction.company_id == company_id)
            .where(Transaction.location_id == location_id)
            .group_by(sqlfunc.extract("year", Transaction.transaction_dt))
        )
        yearly_data = result.all()

        for row in yearly_data:
            year, txn_count, total_revenue, total_quantity, unique_products = row
            if year is None:
                continue
            avg_value = float(total_revenue / txn_count) if txn_count > 0 else 0.0
            period_start = datetime(int(year), 1, 1)

            aggregate = AggregateYearly(
                company_id=company_id,
                location_id=location_id,
                period_start=period_start,
                revenue_sum=float(total_revenue or 0),
                transaction_count=int(txn_count or 0),
                avg_transaction_value=avg_value,
                quantity_sum=float(total_quantity or 0),
            )
            session.add(aggregate)
            yearly_count += 1

        await session.flush()

    await session.commit()
    print(
        f"  ✅ Generated {daily_count} daily, {monthly_count} monthly, {yearly_count} yearly aggregates"
    )


# ==============================================================================
# BENCHMARK TEST DATA FOR PERFORMANCE INDEX (Epic 6)
# ==============================================================================
# This data enables the Performance Index KPI calculation by creating:
# - 4 benchmark companies in the Food Service sector (total 5+ for k-anonymity)
# - 12 months of sector averages
# - Performance scores for Test Company A and benchmark companies
# ==============================================================================

# Benchmark company profiles for Food Service sector
BENCHMARK_COMPANIES = [
    {
        "name": "Benchmark Restaurant 1",
        "identifier": "71.111.111-1",
        "monthly_revenue": 12_000_000,  # 12M CLP - slightly above average
    },
    {
        "name": "Benchmark Restaurant 2",
        "identifier": "72.222.222-2",
        "monthly_revenue": 8_000_000,  # 8M CLP - below average
    },
    {
        "name": "Benchmark Restaurant 3",
        "identifier": "73.333.333-3",
        "monthly_revenue": 15_000_000,  # 15M CLP - strong performer
    },
    {
        "name": "Benchmark Restaurant 4",
        "identifier": "74.444.444-4",
        "monthly_revenue": 6_000_000,  # 6M CLP - needs improvement
    },
]


async def seed_benchmark_data(
    session: AsyncSession,
    test_company_id: int,
) -> None:
    """
    Seed benchmark data for Performance Index testing (Story 6-4).

    Creates:
    1. 4 benchmark companies in Food Service sector (for k≥5 anonymity)
    2. SectorAverage records for 12 months
    3. PerformanceScore records for Test Company A and benchmark companies

    Args:
        session: Database session
        test_company_id: ID of Test Company A (khujta@gmail.com's company)
    """
    if not EPIC6_MODELS_AVAILABLE:
        print(f"  ⚠️  Skipping benchmark data: {EPIC6_MODELS_WARNING}")
        return

    from datetime import date
    from dateutil.relativedelta import relativedelta

    print("\n🏆 Seeding benchmark data for Performance Index testing...")

    # STEP 1: Get the Food Service sector (try multiple possible codes)
    sector = None
    for code in ["food_service", "food_test", "restaurant", "gastronomia"]:
        result = await session.execute(select(Sector).where(Sector.code == code))
        sector = result.scalar_one_or_none()
        if sector:
            break

    # If no food sector found, create one
    if not sector:
        print("  📦 Creating Food Service sector...")
        sector = Sector(
            code="food_service",
            name_es="Gastronomía",
            name_en="Food Service",
        )
        session.add(sector)
        await session.flush()
        print(f"  ✅ Created sector: {sector.name_es} (id={sector.id})")
    else:
        print(f"  📊 Using sector: {sector.name_es} (id={sector.id})")

    # STEP 2: Delete any existing benchmark companies and their data
    benchmark_identifiers = [c["identifier"] for c in BENCHMARK_COMPANIES]

    # First, delete performance scores for benchmark companies
    result = await session.execute(
        select(Company.id).where(Company.identifier.in_(benchmark_identifiers))
    )
    existing_benchmark_ids = [row[0] for row in result.all()]

    if existing_benchmark_ids:
        # Delete performance scores
        result = await session.execute(
            select(PerformanceScore).where(
                PerformanceScore.company_id.in_(existing_benchmark_ids)
            )
        )
        for score in result.scalars().all():
            await session.delete(score)

        # Delete the companies themselves
        result = await session.execute(
            select(Company).where(Company.identifier.in_(benchmark_identifiers))
        )
        for company in result.scalars().all():
            await session.delete(company)
        await session.flush()
        print(
            f"  🗑️  Cleaned up {len(existing_benchmark_ids)} existing benchmark companies"
        )

    # STEP 3: Delete any existing performance scores for Test Company A
    result = await session.execute(
        select(PerformanceScore).where(PerformanceScore.company_id == test_company_id)
    )
    for score in result.scalars().all():
        await session.delete(score)
    await session.flush()

    # STEP 4: Delete any existing sector averages for Food Service
    result = await session.execute(
        select(SectorAverage).where(SectorAverage.sector_id == sector.id)
    )
    for avg in result.scalars().all():
        await session.delete(avg)
    await session.flush()
    print("  🗑️  Cleaned up existing sector averages")

    # STEP 5: Update Test Company A to use Food Service sector and opt-in
    result = await session.execute(select(Company).where(Company.id == test_company_id))
    test_company = result.scalar_one_or_none()
    if test_company:
        test_company.sector_id = sector.id
        test_company.opt_in_benchmarking = True
        session.add(test_company)
        await session.flush()
        print(f"  ✅ Updated Test Company A: sector_id={sector.id}, opt_in=True")

    # STEP 6: Create a "benchmark tenant" for benchmark companies
    # (Benchmark companies need a tenant but don't need real users)
    benchmark_tenant = Tenant()
    session.add(benchmark_tenant)
    await session.flush()
    print(f"  📁 Created benchmark tenant (id={benchmark_tenant.id})")

    # STEP 7: Create benchmark companies
    benchmark_company_ids = []
    for company_data in BENCHMARK_COMPANIES:
        company = Company(
            tenant_id=benchmark_tenant.id,
            name=company_data["name"],
            identifier=company_data["identifier"],
            country="CL",
            industry="Restaurant",
            timezone="America/Santiago",
            currency="CLP",
            fiscal_year_start=1,
            sector_id=sector.id,
            opt_in_benchmarking=True,
            is_demo=True,  # Mark as demo data
        )
        session.add(company)
        await session.flush()
        benchmark_company_ids.append((company.id, company_data["monthly_revenue"]))
        print(f"  ✅ Created: {company.name} (id={company.id})")

    # STEP 8: Calculate sector average and create 12 months of history
    # Test Company A revenue from sample transactions (approximate 10M CLP/month)
    test_company_monthly_revenue = 10_000_000

    # Calculate total monthly revenues for all 5 companies
    all_revenues = [test_company_monthly_revenue] + [
        c["monthly_revenue"] for c in BENCHMARK_COMPANIES
    ]
    total_revenue = sum(all_revenues)
    avg_monthly_revenue = total_revenue / len(all_revenues)
    companies_count = len(all_revenues)

    print(
        f"  📈 Sector average: {avg_monthly_revenue:,.0f} CLP ({companies_count} companies)"
    )

    # Create 12 months of sector averages (oldest to newest)
    today = date.today()
    current_month_start = date(today.year, today.month, 1)

    sector_averages_created = 0
    for i in range(12, 0, -1):  # 12 months ago to current month
        period_month = current_month_start - relativedelta(months=i - 1)

        # Slight variation to make data realistic (±5%)
        variation = 1 + ((i % 5) - 2) * 0.02  # ±2-4% variation
        adjusted_avg = avg_monthly_revenue * variation
        adjusted_total = total_revenue * variation

        sector_avg = SectorAverage(
            sector_id=sector.id,
            period_month=period_month,
            avg_monthly_revenue=adjusted_avg,
            companies_in_calculation=companies_count,
            total_revenue_sum=adjusted_total,
        )
        session.add(sector_avg)
        sector_averages_created += 1

    await session.flush()
    print(f"  ✅ Created {sector_averages_created} sector average records (12 months)")

    # STEP 9: Create performance scores for all 5 companies (12 months each)
    # Tier thresholds match PerformanceTier enum: top_10 (90+), top_25 (75-89), top_50 (50-74), rest (<50)
    def get_tier(score: float) -> str:
        if score >= 90:
            return "top_10"
        elif score >= 75:
            return "top_25"
        elif score >= 50:
            return "top_50"
        else:
            return "rest"

    scores_created = 0
    all_companies = [
        (test_company_id, test_company_monthly_revenue)
    ] + benchmark_company_ids

    for company_id, monthly_revenue in all_companies:
        for i in range(12, 0, -1):
            period_month = current_month_start - relativedelta(months=i - 1)

            # Slight variation in company revenue (±10%)
            variation = 1 + ((i + company_id) % 7 - 3) * 0.03
            company_revenue = monthly_revenue * variation

            # Get the sector avg for this period
            sector_avg_variation = 1 + ((i % 5) - 2) * 0.02
            period_sector_avg = avg_monthly_revenue * sector_avg_variation

            # Calculate score: (company_avg / sector_avg) * 100
            score = (company_revenue / period_sector_avg) * 100
            tier = get_tier(score)

            perf_score = PerformanceScore(
                company_id=company_id,
                sector_id=sector.id,
                period_month=period_month,
                company_avg_revenue=company_revenue,
                sector_avg_revenue=period_sector_avg,
                score=score,
                companies_in_sector=companies_count,
                tier=tier,
            )
            session.add(perf_score)
            scores_created += 1

    await session.flush()
    await session.commit()

    # Summary
    test_score = (test_company_monthly_revenue / avg_monthly_revenue) * 100
    test_tier = get_tier(test_score)
    print(f"  ✅ Created {scores_created} performance score records")
    print(f"  🎯 Test Company A: score={test_score:.1f}, tier={test_tier}")
    print("  ✅ Benchmark data seeding complete!")


async def reset_test_users_to_baseline(session: AsyncSession) -> None:
    """
    Reset test users (khujta@gmail.com, brownbullforest@gmail.com) to baseline state.

    This ensures both test users always have the SAME baseline setup (AC#3):
    - A verified account
    - One tenant each (separate tenants for isolation testing)
    - One company each named "Test Company A/B"
    - Test Company A (khujta): 3 locations for multi-location testing
    - Test Company B (brownbullforest): 1 location (single-location testing)
    - Owner role for their company
    - Sample transactions for dashboard testing (Test Company A only)

    Strategy: Delete all existing data for these users, then recreate baseline.
    This is simpler than trying to update/merge existing data.

    Epic 4 Cascade Order (AC#3):
    1. Aggregates → Transactions → Uploads → MappingTemplates
    2. Then core data: Locations → Companies → Tenant → User
    """
    from app.core.security import get_password_hash

    print("\n🔧 Resetting test users to baseline state...")

    # STEP 0: Delete any orphaned test companies by identifier
    # First delete all data that references these companies (FK order)
    test_identifiers = ["76.123.456-7", "77.234.567-8"]

    # Get company IDs for these identifiers
    result = await session.execute(
        select(Company.id).where(Company.identifier.in_(test_identifiers))
    )
    orphan_company_ids = [row[0] for row in result.all()]

    if orphan_company_ids:
        # Delete aggregates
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
                                agg_model.company_id.in_(orphan_company_ids)
                            )
                        )
                        for agg in result.scalars().all():
                            await session.delete(agg)
                    except Exception:
                        pass

        # Delete transactions (before locations due to FK)
        try:
            result = await session.execute(
                select(Transaction).where(
                    Transaction.company_id.in_(orphan_company_ids)
                )
            )
            for txn in result.scalars().all():
                await session.delete(txn)
            await session.flush()
        except Exception:
            pass

        # Delete uploads
        if EPIC4_MODELS_AVAILABLE and Upload is not None:
            try:
                result = await session.execute(
                    select(Upload).where(Upload.company_id.in_(orphan_company_ids))
                )
                for upload in result.scalars().all():
                    await session.delete(upload)
            except Exception:
                pass

        # Delete mapping templates
        if EPIC4_MODELS_AVAILABLE and MappingTemplate is not None:
            try:
                result = await session.execute(
                    select(MappingTemplate).where(
                        MappingTemplate.company_id.in_(orphan_company_ids)
                    )
                )
                for template in result.scalars().all():
                    await session.delete(template)
            except Exception:
                pass

        # Delete rate limits
        try:
            result = await session.execute(
                select(CompanyRateLimit).where(
                    CompanyRateLimit.company_id.in_(orphan_company_ids)
                )
            )
            for rate_limit in result.scalars().all():
                await session.delete(rate_limit)
        except Exception:
            pass

        await session.flush()

        # Now delete the companies
        result = await session.execute(
            select(Company).where(Company.identifier.in_(test_identifiers))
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
                    # Flush transactions before uploads (FK constraint: transaction.upload_id)
                    await session.flush()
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
    # Test Company A (khujta@gmail.com): Multi-location setup for Story 5.5 testing
    # Test Company B (brownbullforest@gmail.com): Single-location setup
    users_baseline = [
        {
            "email": "khujta@gmail.com",
            "full_name": "Test User A",
            "company_name": "Test Company A",
            "company_identifier": "76.123.456-7",
            "locations": [
                {
                    "name": "Casa Matriz",
                    "address": "Av. Providencia 1234, Providencia, Santiago",
                    "is_primary": True,
                },
                {
                    "name": "Sucursal Las Condes",
                    "address": "Av. Apoquindo 4500, Las Condes, Santiago",
                    "is_primary": False,
                },
                {
                    "name": "Sucursal Ñuñoa",
                    "address": "Av. Irarrázaval 3500, Ñuñoa, Santiago",
                    "is_primary": False,
                },
            ],
            "load_sample_data": True,  # Load transactions for dashboard testing
        },
        {
            "email": "brownbullforest@gmail.com",
            "full_name": "Test User B",
            "company_name": "Test Company B",
            "company_identifier": "77.234.567-8",
            "locations": [
                {
                    "name": "Casa Matriz",
                    "address": "Av. Test 123, Santiago",
                    "is_primary": True,
                },
            ],
            "load_sample_data": False,
        },
    ]

    created_locations = {}  # Track location IDs for sample data loading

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

        # Create locations (multiple for Test Company A)
        location_ids = []
        for loc_data in user_data["locations"]:
            location = Location(
                company_id=company.id,
                name=loc_data["name"],
                address=loc_data["address"],
                is_primary=loc_data["is_primary"],
            )
            session.add(location)
            await session.flush()
            location_ids.append(location.id)

        # Store for sample data loading
        if user_data["load_sample_data"]:
            created_locations[user_data["email"]] = {
                "company_id": company.id,
                "location_ids": location_ids,
            }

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

        loc_count = len(user_data["locations"])
        print(
            f"  ✅ Reset {user_data['email']} to baseline ({loc_count} location(s), enterprise tier)"
        )

    await session.commit()

    # STEP 3: Load sample transaction data for Test Company A
    if created_locations.get("khujta@gmail.com"):
        await load_sample_transactions(
            session,
            created_locations["khujta@gmail.com"]["company_id"],
            created_locations["khujta@gmail.com"]["location_ids"],
        )

    # STEP 4: Seed benchmark data for Performance Index testing (Epic 6)
    if created_locations.get("khujta@gmail.com"):
        await seed_benchmark_data(
            session,
            created_locations["khujta@gmail.com"]["company_id"],
        )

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
                # First: Clean up orphan tenants (tenants with no users but have data)
                # This must run BEFORE pattern-matched deletion to avoid FK issues
                print("\n🧹 Pre-cleanup: Orphan tenants with cascade data...")
                orphan_counts = await cleanup_orphan_tenants(session)
                await session.commit()
                if orphan_counts["tenants"] > 0:
                    print(f"  Deleted orphan data: {orphan_counts}")
                else:
                    print("  No orphan tenants found")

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

                # Note: Orphan tenants already cleaned up at the start of deletion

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
