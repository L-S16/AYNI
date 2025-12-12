#!/usr/bin/env python3
"""
Setup smoke test account in production database.

Story 6-0.2: Production Test Credentials Setup

Usage:
    DATABASE_URL="postgresql+psycopg://..." python scripts/setup_smoke_test_account.py

This script:
1. Creates a test user (smoketest@masmecrece.com)
2. Associates with demo company as viewer
3. Outputs password (SAVE TO GITHUB SECRETS!)

WARNING: Only run once per environment. Script will fail if account already exists.

Security Notes:
- Test account uses email/password auth (not Google OAuth)
- Viewer role = read-only access (cannot modify data)
- Associated with demo company only
- is_verified=True so login works without email verification
"""
from __future__ import annotations

import asyncio
import os
import secrets
import sys

# Add backend to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from app.core.security import get_password_hash
from app.models import Company, Tenant, User, UserCompany, UserRole


def get_database_url() -> str:
    """Get database URL from environment."""
    db_url = os.environ.get("DATABASE_URL")
    if not db_url:
        print("ERROR: DATABASE_URL environment variable required")
        print("")
        print("Usage:")
        print(
            '  DATABASE_URL="postgresql+psycopg://user:pass@host:port/db" python scripts/setup_smoke_test_account.py'
        )
        sys.exit(1)

    # Convert to async URL if needed
    if db_url.startswith("postgresql://"):
        db_url = db_url.replace("postgresql://", "postgresql+asyncpg://")
    elif db_url.startswith("postgresql+psycopg://"):
        db_url = db_url.replace("postgresql+psycopg://", "postgresql+asyncpg://")

    return db_url


async def create_smoke_test_account() -> None:
    """Create smoke test account in database."""
    db_url = get_database_url()

    engine = create_async_engine(db_url)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        # 1. Check if account already exists
        result = await session.execute(
            select(User).where(User.email == "smoketest@masmecrece.com")
        )
        existing = result.scalar_one_or_none()
        if existing:
            print("ERROR: Smoke test account already exists!")
            print(f"  User ID: {existing.id}")
            print(f"  Email: {existing.email}")
            print("")
            print("If you need to reset the account, delete it manually first:")
            print("  DELETE FROM user_companies WHERE user_id = '<user_id>';")
            print("  DELETE FROM \"user\" WHERE email = 'smoketest@masmecrece.com';")
            return

        # 2. Find demo company
        result = await session.execute(
            select(Company).where(Company.is_demo == True)  # noqa: E712
        )
        demo_company = result.scalar_one_or_none()

        if not demo_company:
            print("ERROR: No demo company found in database!")
            print("")
            print("Demo company is required for smoke test account.")
            print("Please ensure a company with is_demo=true exists.")
            return

        print(f"Found demo company: {demo_company.name} (id={demo_company.id})")

        # 3. Generate strong password (32+ characters)
        password = secrets.token_urlsafe(32)

        # 4. Create tenant for the user (if needed)
        # Note: Smoke test user gets its own tenant but only accesses demo company
        tenant = Tenant()
        session.add(tenant)
        await session.flush()
        print(f"Created tenant: id={tenant.id}")

        # 5. Create user
        user = User(
            email="smoketest@masmecrece.com",
            hashed_password=get_password_hash(password),
            full_name="Smoke Test Account",
            is_verified=True,  # Skip email verification
            is_active=True,
            is_superuser=False,
            tenant_id=tenant.id,
            role=UserRole.VIEWER,  # Read-only access
        )
        session.add(user)
        await session.flush()
        print(f"Created user: {user.email} (id={user.id})")

        # 6. Associate with demo company as viewer
        user_company = UserCompany(
            user_id=user.id,
            company_id=demo_company.id,
            role="viewer",
        )
        session.add(user_company)
        print(f"Associated with company: {demo_company.name} (role=viewer)")

        # 7. Set user's tenant_id to demo company's tenant for RLS
        # This ensures the user can query data in the demo company
        user.tenant_id = demo_company.tenant_id
        session.add(user)
        print(f"Set tenant_id to: {demo_company.tenant_id}")

        await session.commit()

        # Output results
        print("")
        print("=" * 70)
        print("SMOKE TEST ACCOUNT CREATED SUCCESSFULLY")
        print("=" * 70)
        print("")
        print("Account Details:")
        print("  Email:    smoketest@masmecrece.com")
        print(f"  Password: {password}")
        print("  Role:     viewer (read-only)")
        print(f"  Company:  {demo_company.name}")
        print("")
        print("GitHub Secrets to Configure:")
        print("  ┌─────────────────────────────────────────────────────────────┐")
        print("  │ SMOKE_TEST_EMAIL:    smoketest@masmecrece.com               │")
        print(f"  │ SMOKE_TEST_PASSWORD: {password} │")
        print("  └─────────────────────────────────────────────────────────────┘")
        print("")
        print("⚠️  IMPORTANT: Save the password above to GitHub Secrets!")
        print("   - Go to: Settings → Secrets and variables → Actions")
        print("   - Add 'SMOKE_TEST_EMAIL' with value: smoketest@masmecrece.com")
        print("   - Add 'SMOKE_TEST_PASSWORD' with value: (password above)")
        print("")
        print("=" * 70)


async def delete_smoke_test_account() -> None:
    """Delete smoke test account (for cleanup/reset)."""
    db_url = get_database_url()

    engine = create_async_engine(db_url)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as session:
        # Find user
        result = await session.execute(
            select(User).where(User.email == "smoketest@masmecrece.com")
        )
        user = result.scalar_one_or_none()

        if not user:
            print("No smoke test account found.")
            return

        print(f"Found smoke test account: {user.email} (id={user.id})")

        # Delete user_companies entries
        await session.execute(
            text("DELETE FROM user_companies WHERE user_id = :user_id"),
            {"user_id": str(user.id)},
        )
        print("Deleted user_companies associations")

        # Delete user
        await session.delete(user)
        await session.commit()
        print("Deleted user")
        print("")
        print("Smoke test account deleted successfully.")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--delete":
        print("Deleting smoke test account...")
        asyncio.run(delete_smoke_test_account())
    else:
        print("Creating smoke test account...")
        print("")
        asyncio.run(create_smoke_test_account())
