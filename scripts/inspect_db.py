#!/usr/bin/env python3
"""Quick database inspection to see what's left"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.db import async_engine
from app.models import User, Tenant, Company, Location


async def inspect():
    async with AsyncSession(async_engine) as session:
        # Users
        result = await session.execute(select(User.email, User.tenant_id))
        users = result.all()
        print(f"\n=== USERS ({len(users)}) ===")
        for email, tenant_id in users:
            print(f"  {email} (tenant: {tenant_id})")

        # Companies (first 30)
        result = await session.execute(
            select(Company.id, Company.name, Company.tenant_id)
        )
        companies = result.all()
        print(f"\n=== COMPANIES ({len(companies)}) - First 30 ===")
        for comp_id, name, tenant_id in companies[:30]:
            print(f"  [{comp_id}] {name} (tenant: {tenant_id})")

        # Locations
        result = await session.execute(
            select(Location.id, Location.name, Location.company_id)
        )
        locations = result.all()
        print(f"\n=== LOCATIONS ({len(locations)}) ===")
        for loc_id, name, company_id in locations:
            print(f"  [{loc_id}] {name} (company: {company_id})")

        # Tenant count
        result = await session.execute(select(Tenant.id))
        tenants = result.all()
        print(f"\n=== TENANTS ({len(tenants)}) ===")
        print(f"  IDs: {[t[0] for t in tenants[:20]]}")
        if len(tenants) > 20:
            print(f"  ... and {len(tenants) - 20} more")


asyncio.run(inspect())
