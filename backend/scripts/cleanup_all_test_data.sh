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

# Step 2: Clean E2E and unit test companies
echo ""
echo "Step 2: Deleting test companies (E2E, unit tests)..."
.venv/bin/python -c "
import asyncio
from app.core.db import async_session_maker
from sqlalchemy import select, delete, or_
from app.models import Company, Location, Transaction

async def cleanup_e2e_companies():
    async with async_session_maker() as session:
        # Find test companies by name pattern (E2E tests, unit tests, etc.)
        # NOTE: Be careful not to match real dev companies like 'Test Company A'
        result = await session.execute(
            select(Company.id, Company.name).where(
                or_(
                    Company.name.ilike('%E2E%'),
                    Company.name.ilike('%Test Company for%'),  # 'Test Company for Deletion', etc.
                    Company.name.ilike('%Audit Test%'),
                    Company.name.ilike('%History Test%'),
                    Company.name == 'Duplicate Test',
                    Company.name == 'Test Company',  # Exact match only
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

# Step 4: Consolidate dev user tenants and optionally create dev companies
echo ""
echo "Step 4: Consolidating tenants and setting up dev users..."
.venv/bin/python -c "
import asyncio
from datetime import datetime
from app.core.db import async_session_maker
from sqlalchemy import select, update, or_
from app.models import User, Tenant, Company, Location, UserCompany

# Dev user company configurations (only created if user has NO companies)
DEV_USERS = {
    'khujta@gmail.com': {
        'company_name': 'Dev Restaurant A',
        'industry': 'Restaurant',
    },
    'brownbullforest@gmail.com': {
        'company_name': 'Dev Distributor B',
        'industry': 'Distributor',
    },
}

async def setup_dev_companies():
    async with async_session_maker() as session:
        # Get dev users
        result = await session.execute(
            select(User).where(
                or_(
                    User.email == 'khujta@gmail.com',
                    User.email == 'brownbullforest@gmail.com'
                )
            )
        )
        dev_users = result.scalars().all()

        if not dev_users:
            print('  No dev users found (this is OK)')
            return

        for user in dev_users:
            config = DEV_USERS.get(user.email)
            if not config:
                continue

            # Check if user already has companies via user_companies table
            result = await session.execute(
                select(UserCompany.company_id)
                .where(UserCompany.user_id == user.id)
            )
            existing_company_ids = [row[0] for row in result.all()]

            if existing_company_ids:
                # User already has companies - consolidate tenants
                # Get the first company's tenant_id and use it for all
                result = await session.execute(
                    select(Company.tenant_id)
                    .where(Company.id == existing_company_ids[0])
                )
                target_tenant_id = result.scalar_one()

                # Update user's tenant_id to match
                if user.tenant_id != target_tenant_id:
                    print(f'  Updating {user.email} tenant_id from {user.tenant_id} to {target_tenant_id}')
                    user.tenant_id = target_tenant_id
                    session.add(user)

                # Update ALL user's companies to use the same tenant
                # AND ensure each company has at least 2 locations for testing
                for company_id in existing_company_ids:
                    result = await session.execute(
                        select(Company).where(Company.id == company_id)
                    )
                    company = result.scalar_one_or_none()
                    if company and company.tenant_id != target_tenant_id:
                        print(f'  Consolidating company {company.name} (id={company.id}) to tenant {target_tenant_id}')
                        company.tenant_id = target_tenant_id
                        session.add(company)

                    # Ensure company has at least 2 locations for multi-location testing
                    if company:
                        result = await session.execute(
                            select(Location).where(Location.company_id == company.id)
                        )
                        locations = result.scalars().all()
                        if len(locations) < 2:
                            # Add a second location
                            new_location = Location(
                                company_id=company.id,
                                name=f'{company.name} - Sucursal Centro',
                                address='Av. Libertador Bernardo O\\'Higgins 1234, Santiago',
                                is_primary=False,
                            )
                            session.add(new_location)
                            print(f'  Added second location to {company.name}')

                print(f'  {user.email} has {len(existing_company_ids)} existing companies (tenant={target_tenant_id})')
            else:
                # User has NO companies - create new tenant and dev company
                tenant = Tenant()
                session.add(tenant)
                await session.flush()

                # Create company
                company = Company(
                    tenant_id=tenant.id,
                    name=config['company_name'],
                    country='CL',
                    identifier=f'DEV-{user.email.split(\"@\")[0].upper()}',
                    industry=config['industry'],
                    timezone='America/Santiago',
                    is_demo=False,
                )
                session.add(company)
                await session.flush()

                # Create 2 locations
                location_1 = Location(
                    company_id=company.id,
                    name=f'{config[\"company_name\"]} - Casa Matriz',
                    address='Av. Providencia 123, Santiago',
                    is_primary=True,
                )
                location_2 = Location(
                    company_id=company.id,
                    name=f'{config[\"company_name\"]} - Sucursal 1',
                    address='Av. Las Condes 456, Las Condes',
                    is_primary=False,
                )
                session.add_all([location_1, location_2])
                await session.flush()

                # Create UserCompany record
                user_company = UserCompany(
                    user_id=user.id,
                    company_id=company.id,
                    role='owner',
                )
                session.add(user_company)

                # Update user
                user.tenant_id = tenant.id
                user.demo_created = True  # Mark as done so demo modal doesn't show
                session.add(user)

                print(f'  Created {config[\"company_name\"]} for {user.email} (tenant={tenant.id}, company={company.id})')

        await session.commit()

asyncio.run(setup_dev_companies())
" 2>&1 | grep -v "UserWarning"

# Step 5: Set up default mapping templates for dev users
echo ""
echo "Step 5: Setting up default mapping templates for dev users..."
.venv/bin/python -c "
import asyncio
import json
from app.core.db import async_session_maker
from sqlalchemy import select, or_
from app.models import User, Company, Location, UserCompany, MappingTemplate

# Default mapping configuration for Chilean POS data
# This maps common CSV column names to system fields
DEFAULT_MAPPING_CONFIG = {
    'in_dt': 'in_dt',
    'in_trans_id': 'in_trans_id',
    'in_product_id': 'in_product_id',
    'in_quantity': 'in_quantity',
    'in_price_total': 'in_price_total',
    'in_trans_type': 'in_trans_type',
    'in_customer_id': 'in_customer_id',
    'in_description': 'in_description',
    'in_price_unit': 'in_price_unit',
    'in_cost_unit': 'in_cost_unit',
    'in_cost_total': 'in_cost_total',
    'in_discount_total': 'in_discount_total',
    'in_margin': 'in_margin',
    'in_stock': 'in_stock',
    'in_category': 'in_category',
    'in_unit_type': 'in_unit_type',
    'in_commission_total': 'in_commission_total',
}

# Default format configuration for Chilean data (DD/MM/YYYY dates, US number format)
DEFAULT_FORMAT_CONFIG = {
    'date_format': 'DD/MM/YYYY',
    'number_format': 'us',
}

async def setup_mapping_templates():
    async with async_session_maker() as session:
        # Get dev users
        result = await session.execute(
            select(User).where(
                or_(
                    User.email == 'khujta@gmail.com',
                    User.email == 'brownbullforest@gmail.com'
                )
            )
        )
        dev_users = result.scalars().all()

        if not dev_users:
            print('  No dev users found')
            return

        for user in dev_users:
            # Get user's companies
            result = await session.execute(
                select(Company)
                .join(UserCompany, UserCompany.company_id == Company.id)
                .where(UserCompany.user_id == user.id)
            )
            companies = result.scalars().all()

            for company in companies:
                # Get locations for this company
                result = await session.execute(
                    select(Location).where(Location.company_id == company.id)
                )
                locations = result.scalars().all()

                for location in locations:
                    # Check if mapping template already exists
                    result = await session.execute(
                        select(MappingTemplate).where(
                            MappingTemplate.location_id == location.id,
                            MappingTemplate.is_default == True
                        )
                    )
                    existing = result.scalar_one_or_none()

                    if existing:
                        print(f'  Template already exists for {location.name} (id={existing.id})')
                    else:
                        # Create default mapping template
                        template = MappingTemplate(
                            company_id=company.id,
                            location_id=location.id,
                            name=f'Plantilla Default - {location.name}',
                            mapping_config=DEFAULT_MAPPING_CONFIG,
                            format_config=DEFAULT_FORMAT_CONFIG,
                            is_default=True,
                        )
                        session.add(template)
                        print(f'  Created default template for {location.name}')

        await session.commit()

asyncio.run(setup_mapping_templates())
" 2>&1 | grep -v "UserWarning"

echo ""
echo "✅ Cleanup complete! Database is ready for testing."
echo ""
echo "Dev users now have companies:"
echo "  - khujta@gmail.com: Dev Restaurant A + Test Company A"
echo "  - brownbullforest@gmail.com: Dev Distributor B"
echo ""
echo "Each location has a default mapping template configured."
echo ""
echo "You can now run tests with:"
echo "  .venv/bin/python -m pytest tests/"
