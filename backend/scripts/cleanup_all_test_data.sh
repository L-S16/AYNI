#!/bin/bash
# Clean up all test data before running tests locally
#
# Usage:
#   ./scripts/cleanup_all_test_data.sh
#
# This script:
# 1. Cleans @example.com test users and their data
# 2. Cleans E2E test companies (named "E2E" or "Duplicate Test")
# 3. Cleans orphaned tenants/companies/locations
# 4. Reinitializes the database with just the superuser

set -e

echo "🧹 Cleaning up test data..."

# Step 1: Clean @example.com users
echo ""
echo "Step 1: Deleting @example.com test users..."
echo "DELETE TEST DATA" | .venv/bin/python ../scripts/cleanup_test_suite_data.py --confirm 2>&1 | grep -v "UserWarning" || true

# Step 2: Clean E2E test companies
echo ""
echo "Step 2: Deleting E2E test companies..."
.venv/bin/python -c "
import asyncio
from app.core.db import async_session_maker
from sqlalchemy import select, delete, or_
from app.models import Company, Location, Transaction

async def cleanup_e2e_companies():
    async with async_session_maker() as session:
        # Find E2E test companies by name pattern
        result = await session.execute(
            select(Company.id, Company.name).where(
                or_(
                    Company.name.ilike('%E2E%'),
                    Company.name == 'Duplicate Test',
                    Company.name == 'Test Company',
                )
            )
        )
        e2e_companies = result.all()

        if e2e_companies:
            company_ids = [row[0] for row in e2e_companies]
            print(f'  Found {len(company_ids)} E2E test companies')

            # Get locations for these companies
            result = await session.execute(
                select(Location.id).where(Location.company_id.in_(company_ids))
            )
            location_ids = [row[0] for row in result.all()]

            # Delete transactions first (FK constraint: transactions -> locations)
            if location_ids:
                result = await session.execute(
                    delete(Transaction).where(Transaction.location_id.in_(location_ids))
                )
                print(f'  Deleted {result.rowcount} transactions')

            # Delete locations
            result = await session.execute(
                delete(Location).where(Location.company_id.in_(company_ids))
            )
            print(f'  Deleted {result.rowcount} locations')

            # Delete companies
            result = await session.execute(
                delete(Company).where(Company.id.in_(company_ids))
            )
            print(f'  Deleted {result.rowcount} companies')

            await session.commit()
        else:
            print('  No E2E test companies found')

asyncio.run(cleanup_e2e_companies())
" 2>&1 | grep -v "UserWarning"

# Step 3: Clean orphaned tenants/companies/locations
echo ""
echo "Step 3: Deleting orphaned tenants, companies, and locations..."
.venv/bin/python -c "
import asyncio
from app.core.db import async_session_maker
from sqlalchemy import select, func, delete
from app.models import Company, Location, Tenant, User, Transaction

async def cleanup_orphans():
    async with async_session_maker() as session:
        # Find all tenants with no users
        result = await session.execute(
            select(Tenant.id)
            .outerjoin(User, User.tenant_id == Tenant.id)
            .group_by(Tenant.id)
            .having(func.count(User.id) == 0)
        )
        orphan_tenant_ids = [row[0] for row in result.all()]

        if orphan_tenant_ids:
            # Get companies for these tenants
            result = await session.execute(
                select(Company.id).where(Company.tenant_id.in_(orphan_tenant_ids))
            )
            company_ids = [row[0] for row in result.all()]

            if company_ids:
                # Get locations for these companies
                result = await session.execute(
                    select(Location.id).where(Location.company_id.in_(company_ids))
                )
                location_ids = [row[0] for row in result.all()]

                # Delete transactions first (FK constraint: transactions -> locations)
                if location_ids:
                    result = await session.execute(
                        delete(Transaction).where(Transaction.location_id.in_(location_ids))
                    )
                    print(f'  Deleted {result.rowcount} transactions')

                # Delete locations
                result = await session.execute(
                    delete(Location).where(Location.company_id.in_(company_ids))
                )
                print(f'  Deleted {result.rowcount} locations')

            # Delete companies
            result = await session.execute(
                delete(Company).where(Company.tenant_id.in_(orphan_tenant_ids))
            )
            print(f'  Deleted {result.rowcount} companies')

            # Delete orphaned tenants
            result = await session.execute(
                delete(Tenant).where(Tenant.id.in_(orphan_tenant_ids))
            )
            print(f'  Deleted {result.rowcount} tenants')

            await session.commit()
        else:
            print('  No orphaned data found')

asyncio.run(cleanup_orphans())
" 2>&1 | grep -v "UserWarning"

# Step 4: Reset demo_created flag for dev user (khujta@gmail.com)
echo ""
echo "Step 4: Resetting demo_created flag for dev user..."
.venv/bin/python -c "
import asyncio
from app.core.db import async_session_maker
from sqlalchemy import update
from app.models import User

async def reset_demo_flag():
    async with async_session_maker() as session:
        # Reset demo_created for khujta@gmail.com so demo option shows again
        result = await session.execute(
            update(User)
            .where(User.email == 'khujta@gmail.com')
            .values(demo_created=False)
            .returning(User.email)
        )
        updated = result.fetchone()
        if updated:
            print(f'  Reset demo_created=False for {updated[0]}')
        else:
            print('  Dev user khujta@gmail.com not found (this is OK)')
        await session.commit()

asyncio.run(reset_demo_flag())
" 2>&1 | grep -v "UserWarning"

echo ""
echo "✅ Cleanup complete! Database is ready for testing."
echo ""
echo "You can now run tests with:"
echo "  .venv/bin/python -m pytest tests/"
