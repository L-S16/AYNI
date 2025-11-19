#!/bin/bash
# Clean up all test data before running tests locally
#
# Usage:
#   ./scripts/cleanup_all_test_data.sh
#
# This script:
# 1. Cleans @example.com test users and their data
# 2. Cleans orphaned tenants/companies/locations
# 3. Reinitializes the database with just the superuser

set -e

echo "🧹 Cleaning up test data..."

# Step 1: Clean @example.com users
echo ""
echo "Step 1: Deleting @example.com test users..."
echo "DELETE TEST DATA" | .venv/bin/python ../scripts/cleanup_test_suite_data.py --confirm 2>&1 | grep -v "UserWarning" || true

# Step 2: Clean orphaned tenants/companies/locations
echo ""
echo "Step 2: Deleting orphaned tenants, companies, and locations..."
.venv/bin/python -c "
import asyncio
from app.core.db import async_session_maker
from sqlalchemy import select, func, delete
from app.models import Company, Location, Tenant, User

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

            # Delete locations first
            if company_ids:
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

echo ""
echo "✅ Cleanup complete! Database is ready for testing."
echo ""
echo "You can now run tests with:"
echo "  .venv/bin/python -m pytest tests/"
