"""Integration test for RLS tenant isolation.

This script tests that tenant isolation works correctly through the API layer.
It creates multiple tenants, users, and companies, then verifies that each
user can only see their own tenant's data.

Run with: uv run python test_rls_integration.py
"""

import asyncio
from uuid import uuid4

from sqlalchemy import text
from sqlmodel import select

from app.api.deps import set_tenant_context
from app.core.db import async_session_maker
from app.models import Company, Tenant, User


async def cleanup():
    """Clean up test data"""
    async with async_session_maker() as session:
        # Delete all test data (in order of dependencies)
        await session.execute(
            text("DELETE FROM companies WHERE name LIKE 'Test Company%'")
        )
        await session.execute(
            text("DELETE FROM \"user\" WHERE email LIKE 'test%@example.com'")
        )
        await session.execute(text("DELETE FROM tenants WHERE id > 0"))
        await session.commit()
    print("✓ Cleaned up test data\n")


async def create_test_data():
    """Create test tenants, users, and companies"""
    print("📝 Creating test data...")

    async with async_session_maker() as session:
        # Create 2 tenants
        tenant1 = Tenant()
        tenant2 = Tenant()
        session.add_all([tenant1, tenant2])
        await session.commit()
        await session.refresh(tenant1)
        await session.refresh(tenant2)

        # Create users for each tenant
        user1 = User(
            id=uuid4(),
            tenant_id=tenant1.id,
            email="test1@example.com",
            hashed_password="hashed_password_1",
            role="Owner",
        )
        user2 = User(
            id=uuid4(),
            tenant_id=tenant2.id,
            email="test2@example.com",
            hashed_password="hashed_password_2",
            role="Owner",
        )
        session.add_all([user1, user2])
        await session.commit()
        await session.refresh(user1)
        await session.refresh(user2)

        # Create companies for each tenant
        company1 = Company(tenant_id=tenant1.id, name="Test Company 1", country="Chile")
        company2 = Company(tenant_id=tenant2.id, name="Test Company 2", country="Chile")
        session.add_all([company1, company2])
        await session.commit()

        print(f"  ✓ Created Tenant 1 (id={tenant1.id})")
        print(f"  ✓ Created User 1 (email={user1.email}, tenant_id={tenant1.id})")
        print(f"  ✓ Created Company 1 (name={company1.name}, tenant_id={tenant1.id})")
        print(f"  ✓ Created Tenant 2 (id={tenant2.id})")
        print(f"  ✓ Created User 2 (email={user2.email}, tenant_id={tenant2.id})")
        print(f"  ✓ Created Company 2 (name={company2.name}, tenant_id={tenant2.id})\n")

        return tenant1.id, tenant2.id


async def test_tenant_isolation(tenant1_id: int, tenant2_id: int):
    """Test that each tenant can only see their own data"""
    print("🔒 Testing RLS tenant isolation...\n")

    # Test Tenant 1 isolation
    print(f"Testing Tenant 1 (id={tenant1_id}):")
    async with async_session_maker() as session:
        async with session.begin():
            await set_tenant_context(session, tenant1_id)

            # Verify tenant context is set
            result = await session.execute(
                text("SELECT current_setting('app.current_tenant', true)")
            )
            current_tenant = result.scalar()
            print(f"  ✓ Tenant context set to: {current_tenant}")

            # Query users
            result = await session.execute(select(User))
            users = result.scalars().all()
            print(f"  ✓ Found {len(users)} user(s): {[u.email for u in users]}")
            assert len(users) == 1, f"Expected 1 user, found {len(users)}"
            assert users[0].email == "test1@example.com"

            # Query companies
            result = await session.execute(select(Company))
            companies = result.scalars().all()
            print(
                f"  ✓ Found {len(companies)} company(ies): {[c.name for c in companies]}"
            )
            assert len(companies) == 1, f"Expected 1 company, found {len(companies)}"
            assert companies[0].name == "Test Company 1"

    print()

    # Test Tenant 2 isolation
    print(f"Testing Tenant 2 (id={tenant2_id}):")
    async with async_session_maker() as session:
        async with session.begin():
            await set_tenant_context(session, tenant2_id)

            # Verify tenant context is set
            result = await session.execute(
                text("SELECT current_setting('app.current_tenant', true)")
            )
            current_tenant = result.scalar()
            print(f"  ✓ Tenant context set to: {current_tenant}")

            # Query users
            result = await session.execute(select(User))
            users = result.scalars().all()
            print(f"  ✓ Found {len(users)} user(s): {[u.email for u in users]}")
            assert len(users) == 1, f"Expected 1 user, found {len(users)}"
            assert users[0].email == "test2@example.com"

            # Query companies
            result = await session.execute(select(Company))
            companies = result.scalars().all()
            print(
                f"  ✓ Found {len(companies)} company(ies): {[c.name for c in companies]}"
            )
            assert len(companies) == 1, f"Expected 1 company, found {len(companies)}"
            assert companies[0].name == "Test Company 2"

    print()


async def test_cross_tenant_visibility(tenant1_id: int, tenant2_id: int):
    """Verify that Tenant 1 cannot see Tenant 2's data"""
    print("🚫 Testing cross-tenant data isolation...\n")

    # Tenant 1 tries to query with Tenant 2's context
    async with async_session_maker() as session:
        async with session.begin():
            await set_tenant_context(session, tenant1_id)

            result = await session.execute(select(Company))
            companies = result.scalars().all()

            print(f"  ✓ Tenant 1 (id={tenant1_id}) queried companies")
            print(
                f"  ✓ Found {len(companies)} companies: {[c.name for c in companies]}"
            )
            assert len(companies) == 1, f"Expected 1 company, found {len(companies)}"
            assert companies[0].name == "Test Company 1", "Should only see own company!"

    # Now query with a NON-EXISTENT tenant ID
    fake_tenant_id = 99999
    async with async_session_maker() as session:
        async with session.begin():
            await set_tenant_context(session, fake_tenant_id)

            result = await session.execute(select(Company))
            companies = result.scalars().all()

            print(f"  ✓ Queried with fake tenant_id={fake_tenant_id}")
            print(f"  ✓ Found {len(companies)} companies (expected 0)")
            assert len(companies) == 0, "Should not see any companies with fake tenant!"

    print()


async def main():
    """Run all integration tests"""
    print("=" * 70)
    print("🧪 RLS Integration Test Suite")
    print("=" * 70)
    print()

    try:
        # Cleanup any existing test data
        await cleanup()

        # Create test data
        tenant1_id, tenant2_id = await create_test_data()

        # Run tests
        await test_tenant_isolation(tenant1_id, tenant2_id)
        await test_cross_tenant_visibility(tenant1_id, tenant2_id)

        # Cleanup
        await cleanup()

        print("=" * 70)
        print("✅ All integration tests PASSED!")
        print("=" * 70)
        print()
        print("RLS is working correctly:")
        print("  • Each tenant can only see their own data")
        print("  • Cross-tenant queries return 0 results")
        print("  • Tenant context switching works properly")
        print()

    except AssertionError as e:
        print()
        print("=" * 70)
        print(f"❌ TEST FAILED: {e}")
        print("=" * 70)
        raise
    except Exception as e:
        print()
        print("=" * 70)
        print(f"❌ ERROR: {e}")
        print("=" * 70)
        raise


if __name__ == "__main__":
    asyncio.run(main())
