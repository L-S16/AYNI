"""Debug test to verify RLS policies are applied and context is set correctly."""

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.asyncio
async def test_verify_rls_policies_exist(async_db: AsyncSession):
    """Verify that RLS policies exist in the database."""
    print("\n🔍 Checking if RLS policies exist...")

    # Check if policies exist for tables
    # Note: User table is named "user" (singular), not "users"
    result = await async_db.execute(
        text(
            """
            SELECT
                tablename,
                policyname,
                permissive,
                roles,
                cmd,
                qual
            FROM pg_policies
            WHERE tablename IN ('user', 'companies', 'locations')
            ORDER BY tablename, policyname
        """
        )
    )
    policies = result.fetchall()

    print(f"\n📋 Found {len(policies)} RLS policies:")
    for policy in policies:
        print(f"  - Table: {policy[0]}, Policy: {policy[1]}, Cmd: {policy[4]}")
        print(f"    Qual: {policy[5]}")

    assert len(policies) >= 3, f"Expected at least 3 policies, found {len(policies)}"

    # Check if RLS is enabled and FORCED
    # Note: User table is named "user" (singular), not "users"
    result = await async_db.execute(
        text(
            """
            SELECT
                c.relname as table_name,
                c.relrowsecurity as rls_enabled,
                c.relforcerowsecurity as rls_forced
            FROM pg_class c
            WHERE c.relname IN ('user', 'companies', 'locations')
              AND c.relkind = 'r'
            ORDER BY c.relname
        """
        )
    )
    tables = result.fetchall()

    print("\n🔒 RLS Status:")
    for table in tables:
        print(f"  - Table: {table[0]}, RLS Enabled: {table[1]}, FORCE: {table[2]}")

    # Verify all tables have RLS enabled AND forced
    for table in tables:
        assert table[1] is True, f"RLS not enabled on {table[0]}"
        assert table[2] is True, f"RLS FORCE not enabled on {table[0]}"

    print("\n✅ All RLS policies and FORCE settings verified!")


@pytest.mark.asyncio
async def test_verify_current_setting_persists(
    async_db: AsyncSession, create_test_companies, set_rls_context
):
    """Test that current_setting persists across queries."""
    print("\n🔍 Testing if current_setting persists...")

    company_a, company_b = create_test_companies

    # Set RLS context to Tenant A
    print(f"\n1. Setting RLS context to Tenant {company_a.tenant_id}...")
    await set_rls_context(async_db, tenant_id=company_a.tenant_id)

    # Immediately check if setting is there
    print("\n2. Checking current_setting immediately after set_config...")
    result = await async_db.execute(
        text("SELECT current_setting('app.current_tenant', true)")
    )
    current_tenant = result.scalar()
    print(f"   Current tenant setting: {current_tenant}")
    assert current_tenant == str(
        company_a.tenant_id
    ), f"Expected {company_a.tenant_id}, got {current_tenant}"

    # Check if setting persists after another query
    print("\n3. Checking current_setting after executing another query...")
    result = await async_db.execute(text("SELECT 1"))
    result.scalar()

    result = await async_db.execute(
        text("SELECT current_setting('app.current_tenant', true)")
    )
    current_tenant = result.scalar()
    print(f"   Current tenant setting: {current_tenant}")
    assert current_tenant == str(
        company_a.tenant_id
    ), f"Setting lost! Expected {company_a.tenant_id}, got {current_tenant}"

    print("\n✅ current_setting persists across queries!")


@pytest.mark.asyncio
async def test_rls_policy_evaluation(
    async_db: AsyncSession, create_test_companies, set_rls_context
):
    """Test RLS policy evaluation step by step."""
    print("\n🔍 Testing RLS policy evaluation...")

    company_a, company_b = create_test_companies

    # Set RLS context to Tenant A
    print(f"\n1. Setting RLS context to Tenant {company_a.tenant_id}...")
    await set_rls_context(async_db, tenant_id=company_a.tenant_id)

    # Verify context is set
    result = await async_db.execute(
        text("SELECT current_setting('app.current_tenant', true)")
    )
    current_tenant = result.scalar()
    print(f"   ✓ Context set to: {current_tenant}")

    # Query companies table with EXPLAIN to see if RLS policy is applied
    print("\n2. Running EXPLAIN on SELECT query to see RLS policy application...")
    result = await async_db.execute(
        text(
            "EXPLAIN (FORMAT JSON, VERBOSE) SELECT * FROM companies WHERE id = :company_id"
        ),
        {"company_id": company_b.id},
    )
    explain_output = result.scalar()
    print(f"   Explain output: {explain_output}")

    # Try to query Company B's data
    print(
        f"\n3. Attempting to query Company {company_b.id} (Tenant {company_b.tenant_id})..."
    )
    result = await async_db.execute(
        text("SELECT * FROM companies WHERE id = :company_id"),
        {"company_id": company_b.id},
    )
    companies = result.fetchall()
    print(f"   Result: {len(companies)} companies found")

    if len(companies) > 0:
        print(
            f"   ❌ RLS VIOLATION: Found company {companies[0][0]} belonging to tenant {companies[0][1]}"
        )
    else:
        print("   ✓ RLS working: No companies returned (as expected)")

    assert (
        len(companies) == 0
    ), f"RLS policy not working! Found {len(companies)} companies when expecting 0"


@pytest.mark.asyncio
async def test_connection_pool_issue(async_db: AsyncSession, create_test_companies):
    """Test if connection pooling is causing RLS context to be lost."""
    from sqlalchemy import text

    print("\n🔍 Testing connection pool behavior...")

    company_a, company_b = create_test_companies

    # Get connection ID before setting context
    result = await async_db.execute(text("SELECT pg_backend_pid()"))
    pid_before = result.scalar()
    print(f"\n1. Connection PID before set_config: {pid_before}")

    # Set context with is_local=true (transaction-local)
    await async_db.execute(
        text("SELECT set_config('app.current_tenant', :tenant_id, true)"),
        {"tenant_id": str(company_a.tenant_id)},
    )

    # Get connection ID after setting context
    result = await async_db.execute(text("SELECT pg_backend_pid()"))
    pid_after = result.scalar()
    print(f"2. Connection PID after set_config: {pid_after}")

    if pid_before != pid_after:
        print(
            "   ⚠️ WARNING: Connection changed! This explains why RLS context is lost."
        )
    else:
        print("   ✓ Same connection used")

    # Check if setting persists on same connection
    result = await async_db.execute(
        text("SELECT current_setting('app.current_tenant', true)")
    )
    current_tenant = result.scalar()
    print(f"3. Current tenant setting: {current_tenant}")

    # Query to see if RLS applies
    result = await async_db.execute(
        text("SELECT * FROM companies WHERE id = :company_id"),
        {"company_id": company_b.id},
    )
    companies = result.fetchall()
    print(f"4. Query result: {len(companies)} companies found (expecting 0)")

    assert pid_before == pid_after, "Connection pooling is causing context loss!"
    assert current_tenant == str(
        company_a.tenant_id
    ), f"Context lost! Expected {company_a.tenant_id}, got {current_tenant}"
    assert (
        len(companies) == 0
    ), f"RLS not working despite same connection! Found {len(companies)} companies"
