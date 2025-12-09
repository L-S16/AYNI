#!/usr/bin/env python3
"""
Setup Test Company A in Production

Creates a single test company with sample transaction data for dashboard smoke testing.
This script is SAFE - it only creates new records, never deletes existing data.

Usage:
    # Dry run (see what would be created)
    python scripts/setup_test_company_production.py --dry-run

    # Create the test company
    python scripts/setup_test_company_production.py

    # Create with custom user email
    python scripts/setup_test_company_production.py --user-email khujta@gmail.com

    # Clean up only Test Company A (if needed)
    python scripts/setup_test_company_production.py --cleanup

Environment:
    DATABASE_URL: Production database connection string

What it creates:
    - 1 Company: "Test Company A" (RUT: 76.123.456-7)
    - 3 Locations: Casa Matriz (primary), Sucursal Las Condes, Sucursal Ñuñoa
    - ~4000 Transactions: 90 days of Chilean restaurant data
    - Aggregates: Daily, Monthly, Yearly for dashboard display
"""

import argparse
import asyncio
import os
import sys
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

# Add backend directory to Python path
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))


async def check_existing_test_company(session) -> dict | None:
    """Check if Test Company A already exists."""
    from sqlalchemy import select
    from app.models import Company

    result = await session.execute(
        select(Company).where(Company.identifier == "76.123.456-7")
    )
    company = result.scalar_one_or_none()

    if company:
        return {
            "id": company.id,
            "name": company.name,
            "tenant_id": company.tenant_id,
        }
    return None


async def get_user_by_email(session, email: str) -> dict | None:
    """Get user by email."""
    from sqlalchemy import select
    from app.models import User

    result = await session.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()

    if user:
        return {
            "id": user.id,
            "email": user.email,
            "tenant_id": user.tenant_id,
        }
    return None


async def create_test_company(session, tenant_id: int, dry_run: bool = False) -> dict:
    """Create Test Company A with 3 locations."""
    from app.models import Company, Location

    company_data = {
        "name": "Test Company A",
        "identifier": "76.123.456-7",
        "industry": "Restaurant",
        "country": "CL",
        "timezone": "America/Santiago",
        "currency": "CLP",
        "fiscal_year_start": 1,
        "opt_in_benchmarking": False,
        "is_demo": False,  # Real test company, not demo
    }

    locations_data = [
        {
            "name": "Casa Matriz",
            "address": "Av. Providencia 1234, Providencia",
            "is_primary": True,
        },
        {
            "name": "Sucursal Las Condes",
            "address": "Av. Apoquindo 5678, Las Condes",
            "is_primary": False,
        },
        {
            "name": "Sucursal Ñuñoa",
            "address": "Av. Irarrázaval 910, Ñuñoa",
            "is_primary": False,
        },
    ]

    if dry_run:
        print(f"\n  [DRY RUN] Would create company: {company_data['name']}")
        for loc in locations_data:
            print(
                f"  [DRY RUN] Would create location: {loc['name']} (primary={loc['is_primary']})"
            )
        return {"company_id": None, "location_ids": []}

    # Create company
    company = Company(tenant_id=tenant_id, **company_data)
    session.add(company)
    await session.flush()

    print(f"  ✅ Created company: {company.name} (ID: {company.id})")

    # Create locations
    location_ids = []
    for loc_data in locations_data:
        location = Location(company_id=company.id, **loc_data)
        session.add(location)
        await session.flush()
        location_ids.append(location.id)
        print(f"  ✅ Created location: {location.name} (ID: {location.id})")

    return {"company_id": company.id, "location_ids": location_ids}


async def create_sample_transactions(
    session, company_id: int, location_ids: list[int], dry_run: bool = False
) -> int:
    """Create 90 days of sample transaction data."""
    import random
    from app.models import Transaction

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

    # Transaction patterns per location
    location_patterns = [
        {"weight": 0.50, "txn_per_day": (15, 25), "growth": 0.15},  # Casa Matriz
        {"weight": 0.30, "txn_per_day": (10, 18), "growth": 0.08},  # Las Condes
        {"weight": 0.20, "txn_per_day": (5, 12), "growth": -0.05},  # Ñuñoa
    ]

    today = date.today()
    start_date = today - timedelta(days=90)

    if dry_run:
        # Estimate transaction count
        estimated = sum(
            (90 * 0.9) * ((p["txn_per_day"][0] + p["txn_per_day"][1]) / 2)
            for p in location_patterns
        )
        print(f"\n  [DRY RUN] Would create ~{int(estimated)} transactions over 90 days")
        return 0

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
            if random.random() < 0.1:
                current_date += timedelta(days=1)
                continue

            # Number of transactions for this day
            min_txn, max_txn = pattern["txn_per_day"]
            num_transactions = random.randint(min_txn, max_txn)

            for _ in range(num_transactions):
                product_name, base_price = random.choice(products)
                quantity = random.randint(1, 5)
                unit_price = base_price * Decimal(str(random.uniform(0.95, 1.05)))

                hour = random.randint(11, 21)
                minute = random.randint(0, 59)
                txn_datetime = datetime.combine(
                    current_date, datetime.min.time().replace(hour=hour, minute=minute)
                )

                txn_id = f"TXN-{location_id}-{current_date.strftime('%Y%m%d')}-{transaction_count:06d}"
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

        # Flush per location
        await session.flush()

    print(
        f"  ✅ Created {transaction_count} transactions across {len(location_ids)} locations"
    )
    return transaction_count


async def create_aggregates(
    session, company_id: int, location_ids: list[int], dry_run: bool = False
) -> dict:
    """Generate aggregates for the sample data."""
    from sqlalchemy import func as sqlfunc, select
    from app.models import Transaction

    try:
        from app.models import AggregateDaily, AggregateMonthly, AggregateYearly
    except ImportError:
        print("  ⚠️  Aggregate models not available - skipping")
        return {"daily": 0, "monthly": 0, "yearly": 0}

    if dry_run:
        print("\n  [DRY RUN] Would generate daily, monthly, and yearly aggregates")
        return {"daily": 0, "monthly": 0, "yearly": 0}

    counts = {"daily": 0, "monthly": 0, "yearly": 0}

    # Daily aggregates
    for location_id in location_ids:
        result = await session.execute(
            select(
                sqlfunc.date(Transaction.transaction_dt).label("txn_date"),
                sqlfunc.count(Transaction.id).label("txn_count"),
                sqlfunc.sum(Transaction.price_total).label("total_revenue"),
                sqlfunc.sum(Transaction.quantity).label("total_quantity"),
            )
            .where(Transaction.company_id == company_id)
            .where(Transaction.location_id == location_id)
            .group_by(sqlfunc.date(Transaction.transaction_dt))
        )

        for row in result.all():
            txn_date, txn_count, total_revenue, total_quantity = row
            if txn_date is None:
                continue

            avg_value = float(total_revenue / txn_count) if txn_count > 0 else 0.0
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
            counts["daily"] += 1

        await session.flush()

    # Monthly aggregates
    for location_id in location_ids:
        result = await session.execute(
            select(
                sqlfunc.extract("year", Transaction.transaction_dt).label("year"),
                sqlfunc.extract("month", Transaction.transaction_dt).label("month"),
                sqlfunc.count(Transaction.id).label("txn_count"),
                sqlfunc.sum(Transaction.price_total).label("total_revenue"),
                sqlfunc.sum(Transaction.quantity).label("total_quantity"),
            )
            .where(Transaction.company_id == company_id)
            .where(Transaction.location_id == location_id)
            .group_by(
                sqlfunc.extract("year", Transaction.transaction_dt),
                sqlfunc.extract("month", Transaction.transaction_dt),
            )
        )

        for row in result.all():
            year, month, txn_count, total_revenue, total_quantity = row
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
            counts["monthly"] += 1

        await session.flush()

    # Yearly aggregates
    for location_id in location_ids:
        result = await session.execute(
            select(
                sqlfunc.extract("year", Transaction.transaction_dt).label("year"),
                sqlfunc.count(Transaction.id).label("txn_count"),
                sqlfunc.sum(Transaction.price_total).label("total_revenue"),
                sqlfunc.sum(Transaction.quantity).label("total_quantity"),
            )
            .where(Transaction.company_id == company_id)
            .where(Transaction.location_id == location_id)
            .group_by(sqlfunc.extract("year", Transaction.transaction_dt))
        )

        for row in result.all():
            year, txn_count, total_revenue, total_quantity = row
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
            counts["yearly"] += 1

        await session.flush()

    print(
        f"  ✅ Created aggregates: {counts['daily']} daily, {counts['monthly']} monthly, {counts['yearly']} yearly"
    )
    return counts


async def link_user_to_company(
    session, user_id: int, company_id: int, dry_run: bool = False
):
    """Link user to the test company with owner role."""
    from app.models import UserCompany, UserRole

    if dry_run:
        print(
            f"\n  [DRY RUN] Would link user {user_id} to company {company_id} as owner"
        )
        return

    user_company = UserCompany(
        user_id=user_id,
        company_id=company_id,
        role=UserRole.OWNER,
    )
    session.add(user_company)
    await session.flush()
    print("  ✅ Linked user to company as owner")


async def cleanup_test_company(session, dry_run: bool = False) -> dict:
    """Remove Test Company A and all its data."""
    from sqlalchemy import select
    from app.models import Company, Location, Transaction, UserCompany

    try:
        from app.models import AggregateDaily, AggregateMonthly, AggregateYearly

        has_aggregates = True
    except ImportError:
        has_aggregates = False

    counts = {
        "aggregates": 0,
        "transactions": 0,
        "locations": 0,
        "companies": 0,
        "user_links": 0,
    }

    # Find the test company
    result = await session.execute(
        select(Company).where(Company.identifier == "76.123.456-7")
    )
    company = result.scalar_one_or_none()

    if not company:
        print("\n  ℹ️  Test Company A not found - nothing to clean up")
        return counts

    company_id = company.id
    print(f"\n  Found Test Company A (ID: {company_id})")

    if dry_run:
        print(f"  [DRY RUN] Would delete company {company_id} and all its data")
        return counts

    # Delete aggregates
    if has_aggregates:
        for AggModel in [AggregateYearly, AggregateMonthly, AggregateDaily]:
            result = await session.execute(
                select(AggModel).where(AggModel.company_id == company_id)
            )
            for agg in result.scalars().all():
                await session.delete(agg)
                counts["aggregates"] += 1

    # Delete transactions
    result = await session.execute(
        select(Transaction).where(Transaction.company_id == company_id)
    )
    for txn in result.scalars().all():
        await session.delete(txn)
        counts["transactions"] += 1

    # Delete user-company links
    result = await session.execute(
        select(UserCompany).where(UserCompany.company_id == company_id)
    )
    for uc in result.scalars().all():
        await session.delete(uc)
        counts["user_links"] += 1

    # Delete locations
    result = await session.execute(
        select(Location).where(Location.company_id == company_id)
    )
    for loc in result.scalars().all():
        await session.delete(loc)
        counts["locations"] += 1

    # Delete company
    await session.delete(company)
    counts["companies"] += 1

    await session.flush()

    print(
        f"  ✅ Deleted: {counts['aggregates']} aggregates, {counts['transactions']} transactions"
    )
    print(
        f"  ✅ Deleted: {counts['locations']} locations, {counts['companies']} company, {counts['user_links']} user links"
    )

    return counts


async def main():
    parser = argparse.ArgumentParser(
        description="Setup Test Company A in production for dashboard smoke testing"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be created without making changes",
    )
    parser.add_argument(
        "--user-email",
        type=str,
        default="khujta@gmail.com",
        help="Email of user to link to the test company (default: khujta@gmail.com)",
    )
    parser.add_argument(
        "--cleanup",
        action="store_true",
        help="Remove Test Company A instead of creating it",
    )
    args = parser.parse_args()

    print("\n" + "=" * 60)
    print("  Setup Test Company A in Production")
    print("=" * 60)

    if args.dry_run:
        print("\n  🔍 DRY RUN MODE - No changes will be made\n")

    # Import database components
    from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

    # Use DATABASE_URL from environment if set, otherwise use app config
    database_url = os.environ.get("DATABASE_URL")
    if database_url:
        print(f"  📍 Using DATABASE_URL: {database_url[:50]}...")
        engine = create_async_engine(database_url, echo=False)
    else:
        from app.core.db import async_engine as engine

        print("  📍 Using app.core.db engine (local config)")

    async with AsyncSession(engine) as session:
        try:
            # Handle cleanup mode
            if args.cleanup:
                print("\n📋 Cleanup Mode - Removing Test Company A")
                await cleanup_test_company(session, args.dry_run)
                if not args.dry_run:
                    await session.commit()
                    print("\n✅ Cleanup complete!")
                return

            # Check if company already exists
            existing = await check_existing_test_company(session)
            if existing:
                print(f"\n⚠️  Test Company A already exists (ID: {existing['id']})")
                print("   Use --cleanup first to remove it, then run again.")
                return

            # Get user to link
            user = await get_user_by_email(session, args.user_email)
            if not user:
                print(f"\n❌ User not found: {args.user_email}")
                print("   Please specify a valid user email with --user-email")
                return

            print(
                f"\n👤 User: {user['email']} (ID: {user['id']}, Tenant: {user['tenant_id']})"
            )

            # Create company and locations
            print("\n📋 Creating Test Company A...")
            result = await create_test_company(session, user["tenant_id"], args.dry_run)

            if args.dry_run:
                company_id = 999  # Placeholder for dry run
                location_ids = [1, 2, 3]
            else:
                company_id = result["company_id"]
                location_ids = result["location_ids"]

            # Link user to company
            if not args.dry_run:
                await link_user_to_company(
                    session, user["id"], company_id, args.dry_run
                )

            # Create transactions
            print("\n📊 Creating sample transactions...")
            await create_sample_transactions(
                session, company_id, location_ids, args.dry_run
            )

            # Create aggregates
            print("\n📈 Generating aggregates...")
            await create_aggregates(session, company_id, location_ids, args.dry_run)

            if not args.dry_run:
                await session.commit()
                print("\n" + "=" * 60)
                print("  ✅ Test Company A setup complete!")
                print("=" * 60)
                print(f"\n  Company ID: {company_id}")
                print(f"  Locations: {location_ids}")
                print(f"  User: {args.user_email}")
                print("\n  You can now test the dashboard at:")
                print("  https://ayni-frontend.onrender.com")
            else:
                print("\n" + "=" * 60)
                print("  DRY RUN complete - no changes made")
                print("=" * 60)

        except Exception as e:
            print(f"\n❌ Error: {e}")
            await session.rollback()
            raise


if __name__ == "__main__":
    asyncio.run(main())
