"""
E2E Tests for Story 3.2: Demo Company Auto-Creation Flow

Tests the complete user journey from login to demo company creation,
including frontend components, API endpoints, and database state.
"""

import asyncio

import pytest
from playwright.async_api import Page, expect
from sqlmodel import select

from app.models import Company, Transaction, User


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_first_time_user_sees_industry_modal(
    async_client,
    async_db,
    page: Page,
):
    """
    AC#1: First-time users with no companies see industry selection modal on dashboard.

    Flow:
    1. Create new user (no companies)
    2. Login
    3. Navigate to dashboard
    4. Verify industry modal appears automatically
    """
    # Create a fresh user with no companies
    from app.core.security import get_password_hash
    from app.models import Tenant

    async with async_db as session:
        # Create tenant
        tenant = Tenant()
        session.add(tenant)
        await session.commit()
        await session.refresh(tenant)

        # Create user without demo_created flag
        user = User(
            email="test_first_time@example.com",
            hashed_password=get_password_hash("testpass123"),
            full_name="Test User",
            is_verified=True,
            is_active=True,
            tenant_id=tenant.id,
            demo_created=False,
        )
        session.add(user)
        await session.commit()

    # Navigate to app
    await page.goto("http://localhost:5173/login")

    # Login
    await page.fill('input[type="email"]', "test_first_time@example.com")
    await page.fill('input[type="password"]', "testpass123")
    await page.click('button[type="submit"]')

    # Wait for redirect to dashboard
    await page.wait_for_url("**/dashboard", timeout=5000)

    # Verify industry modal appears
    modal = page.locator('[role="dialog"]', has_text="Bienvenido a MasMeCrece")
    await expect(modal).to_be_visible(timeout=3000)

    # Verify all 5 industries are shown
    await expect(page.get_by_text("Restaurante")).to_be_visible()
    await expect(page.get_by_text("Distribuidor")).to_be_visible()
    await expect(page.get_by_text("Vestuario")).to_be_visible()
    await expect(page.get_by_text("Electrónica")).to_be_visible()
    await expect(page.get_by_text("Salud")).to_be_visible()

    # Verify submit button is disabled
    submit_button = page.get_by_text("Crear Empresa Demo")
    await expect(submit_button).to_be_disabled()


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_create_demo_company_flow(
    async_client,
    async_db,
    page: Page,
):
    """
    AC#2: Users can create demo company by selecting an industry.
    AC#3: Demo company is marked with is_demo=TRUE.
    AC#4: 10,000 synthetic transactions are generated.

    Flow:
    1. User sees industry modal
    2. Selects "Restaurant"
    3. Clicks "Create Demo Company"
    4. Verify success toast
    5. Verify modal closes
    6. Verify demo company created in DB
    7. Verify transactions generated
    """
    # Setup: Create first-time user
    from app.core.security import get_password_hash
    from app.models import Tenant

    async with async_db as session:
        tenant = Tenant()
        session.add(tenant)
        await session.commit()
        await session.refresh(tenant)

        user = User(
            email="test_demo_creator@example.com",
            hashed_password=get_password_hash("testpass123"),
            full_name="Demo Creator",
            is_verified=True,
            is_active=True,
            tenant_id=tenant.id,
            demo_created=False,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        user_id = user.id

    # Login and navigate to dashboard
    await page.goto("http://localhost:5173/login")
    await page.fill('input[type="email"]', "test_demo_creator@example.com")
    await page.fill('input[type="password"]', "testpass123")
    await page.click('button[type="submit"]')
    await page.wait_for_url("**/dashboard", timeout=5000)

    # Wait for modal
    modal = page.locator('[role="dialog"]')
    await expect(modal).to_be_visible(timeout=3000)

    # Select Restaurant industry
    restaurant_button = page.get_by_text("Restaurante").locator("..")
    await restaurant_button.click()

    # Verify button is now enabled
    submit_button = page.get_by_text("Crear Empresa Demo")
    await expect(submit_button).to_be_enabled()

    # Click create
    await submit_button.click()

    # Verify success toast appears
    toast = page.locator('[role="alert"]', has_text="exitosamente")
    await expect(toast).to_be_visible(timeout=5000)

    # Verify modal closes
    await expect(modal).not_to_be_visible(timeout=3000)

    # Wait a bit for background processing
    await asyncio.sleep(2)

    # Verify database state
    async with async_db as session:
        # Check user.demo_created flag
        user = await session.get(User, user_id)
        assert user.demo_created, "User demo_created flag not set"

        # Check demo company exists
        result = await session.execute(
            select(Company).where(
                Company.tenant_id == user.tenant_id, Company.is_demo.is_(True)
            )
        )
        company = result.scalar_one_or_none()
        assert company is not None, "Demo company not created"
        assert company.industry == "Restaurant", f"Wrong industry: {company.industry}"
        assert company.is_demo is True, "Company not marked as demo"

        # Check transactions generated (might take a moment for Celery)
        # Give it up to 10 seconds for background task
        for _ in range(10):
            result = await session.execute(
                select(Transaction).where(Transaction.company_id == company.id)
            )
            transactions = result.scalars().all()
            if len(transactions) >= 10000:
                break
            await asyncio.sleep(1)

        assert (
            len(transactions) >= 9000
        ), f"Not enough transactions: {len(transactions)}/10000"


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_demo_banner_appears_and_dismisses(
    async_client,
    async_db,
    page: Page,
):
    """
    AC#6: Demo banner appears for demo companies with dismissal functionality.

    Flow:
    1. Login as user with demo company
    2. Verify banner visible at top
    3. Verify company name in banner
    4. Click dismiss button
    5. Verify banner hidden
    6. Reload page
    7. Verify banner reappears (sessionStorage)
    """
    # Setup: User with demo company
    from app.core.security import get_password_hash
    from app.models import Location, Tenant

    async with async_db as session:
        tenant = Tenant()
        session.add(tenant)
        await session.commit()
        await session.refresh(tenant)

        user = User(
            email="test_banner@example.com",
            hashed_password=get_password_hash("testpass123"),
            full_name="Banner Test",
            is_verified=True,
            is_active=True,
            tenant_id=tenant.id,
            demo_created=True,
        )
        session.add(user)
        await session.commit()

        company = Company(
            name="Demo - Test Restaurant",
            tenant_id=tenant.id,
            country="CL",
            industry="Restaurant",
            is_demo=True,
        )
        session.add(company)
        await session.commit()
        await session.refresh(company)

        location = Location(
            name=f"{company.name} - Casa Matriz",
            company_id=company.id,
            is_primary=True,
        )
        session.add(location)
        await session.commit()

    # Login
    await page.goto("http://localhost:5173/login")
    await page.fill('input[type="email"]', "test_banner@example.com")
    await page.fill('input[type="password"]', "testpass123")
    await page.click('button[type="submit"]')
    await page.wait_for_url("**/dashboard", timeout=5000)

    # Verify banner appears
    banner = page.locator('[role="banner"]', has_text="demostración")
    await expect(banner).to_be_visible(timeout=3000)

    # Verify company name in banner
    await expect(banner).to_contain_text("Demo - Test Restaurant")

    # Verify link to create real company
    create_link = banner.locator('a[href="/company/create"]')
    await expect(create_link).to_be_visible()

    # Click dismiss button
    dismiss_button = banner.locator('button[aria-label*="Cerrar"]')
    await dismiss_button.click()

    # Verify banner hidden
    await expect(banner).not_to_be_visible()

    # Reload page
    await page.reload()
    await page.wait_for_load_state("networkidle")

    # Banner should reappear (sessionStorage clears on reload)
    await expect(banner).to_be_visible(timeout=3000)


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_demo_badge_visible(
    async_client,
    async_db,
    page: Page,
):
    """
    AC#8: Demo company indicator (badge) appears next to company name.

    Flow:
    1. Login as user with demo company
    2. Navigate to dashboard
    3. Verify yellow "DEMO" badge visible
    """
    # Setup: reuse same user from banner test
    from app.core.security import get_password_hash
    from app.models import Location, Tenant

    async with async_db as session:
        tenant = Tenant()
        session.add(tenant)
        await session.commit()
        await session.refresh(tenant)

        user = User(
            email="test_badge@example.com",
            hashed_password=get_password_hash("testpass123"),
            full_name="Badge Test",
            is_verified=True,
            is_active=True,
            tenant_id=tenant.id,
            demo_created=True,
        )
        session.add(user)
        await session.commit()

        company = Company(
            name="Demo - Badge Test",
            tenant_id=tenant.id,
            country="CL",
            industry="Distributor",
            is_demo=True,
        )
        session.add(company)
        await session.commit()
        await session.refresh(company)

        location = Location(
            name=f"{company.name} - Casa Matriz",
            company_id=company.id,
            is_primary=True,
        )
        session.add(location)
        await session.commit()

    # Login
    await page.goto("http://localhost:5173/login")
    await page.fill('input[type="email"]', "test_badge@example.com")
    await page.fill('input[type="password"]', "testpass123")
    await page.click('button[type="submit"]')
    await page.wait_for_url("**/dashboard", timeout=5000)

    # Verify demo badge exists
    badge = page.locator("span", has_text="DEMO")
    await expect(badge).to_be_visible(timeout=3000)

    # Verify badge has yellow styling (check class or style)
    badge_classes = await badge.get_attribute("class")
    assert "yellow" in badge_classes.lower(), f"Badge not yellow: {badge_classes}"


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_upload_page_restricted_for_demo(
    async_client,
    async_db,
    page: Page,
):
    """
    AC#7: CSV upload is disabled for demo companies with clear messaging.

    Flow:
    1. Login as user with demo company
    2. Navigate to /upload
    3. Verify upload area is disabled
    4. Verify restriction message visible
    5. Verify link to create real company
    """
    # Setup: User with demo company
    from app.core.security import get_password_hash
    from app.models import Location, Tenant

    async with async_db as session:
        tenant = Tenant()
        session.add(tenant)
        await session.commit()
        await session.refresh(tenant)

        user = User(
            email="test_upload@example.com",
            hashed_password=get_password_hash("testpass123"),
            full_name="Upload Test",
            is_verified=True,
            is_active=True,
            tenant_id=tenant.id,
            demo_created=True,
        )
        session.add(user)
        await session.commit()

        company = Company(
            name="Demo - Upload Test",
            tenant_id=tenant.id,
            country="CL",
            industry="Electronics",
            is_demo=True,
        )
        session.add(company)
        await session.commit()
        await session.refresh(company)

        location = Location(
            name=f"{company.name} - Casa Matriz",
            company_id=company.id,
            is_primary=True,
        )
        session.add(location)
        await session.commit()

    # Login
    await page.goto("http://localhost:5173/login")
    await page.fill('input[type="email"]', "test_upload@example.com")
    await page.fill('input[type="password"]', "testpass123")
    await page.click('button[type="submit"]')
    await page.wait_for_url("**/dashboard", timeout=5000)

    # Navigate to upload page
    await page.goto("http://localhost:5173/upload")
    await page.wait_for_load_state("networkidle")

    # Verify restriction message
    restriction_text = page.locator("text=/cuenta de demostración/i")
    await expect(restriction_text).to_be_visible(timeout=3000)

    # Verify link to create real company
    create_link = page.locator('a[href="/company/create"]')
    await expect(create_link).to_be_visible()

    # Verify upload area is disabled/grayed out
    # (Implementation may vary - check for disabled attribute or aria-disabled)
    upload_area = page.locator('[class*="upload"]').first
    is_disabled = await upload_area.evaluate(
        "el => el.hasAttribute('disabled') || el.getAttribute('aria-disabled') === 'true'"
    )
    assert is_disabled, "Upload area should be disabled for demo companies"


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_existing_company_no_modal(
    async_client,
    async_db,
    page: Page,
):
    """
    Users with existing companies should NOT see the industry modal.

    Flow:
    1. Login as user with existing REAL company
    2. Navigate to dashboard
    3. Verify no modal appears
    4. Verify no demo banner
    5. Verify no demo badge
    """
    # Setup: User with real company
    from app.core.security import get_password_hash
    from app.models import Location, Tenant

    async with async_db as session:
        tenant = Tenant()
        session.add(tenant)
        await session.commit()
        await session.refresh(tenant)

        user = User(
            email="test_real_company@example.com",
            hashed_password=get_password_hash("testpass123"),
            full_name="Real Company User",
            is_verified=True,
            is_active=True,
            tenant_id=tenant.id,
            demo_created=False,
        )
        session.add(user)
        await session.commit()

        company = Company(
            name="Real Company Inc",
            tenant_id=tenant.id,
            country="CL",
            industry="Medical",
            is_demo=False,  # NOT a demo
        )
        session.add(company)
        await session.commit()
        await session.refresh(company)

        location = Location(
            name=f"{company.name} - Oficina Principal",
            company_id=company.id,
            is_primary=True,
        )
        session.add(location)
        await session.commit()

    # Login
    await page.goto("http://localhost:5173/login")
    await page.fill('input[type="email"]', "test_real_company@example.com")
    await page.fill('input[type="password"]', "testpass123")
    await page.click('button[type="submit"]')
    await page.wait_for_url("**/dashboard", timeout=5000)

    # Wait a moment for any modals to potentially appear
    await asyncio.sleep(1)

    # Verify NO industry modal
    modal = page.locator('[role="dialog"]', has_text="Bienvenido")
    await expect(modal).not_to_be_visible()

    # Verify NO demo banner
    banner = page.locator('[role="banner"]', has_text="demostración")
    await expect(banner).not_to_be_visible()

    # Verify NO demo badge
    badge = page.locator("span", has_text="DEMO")
    await expect(badge).not_to_be_visible()

    # Verify company name is shown
    await expect(page.locator("text=Real Company Inc")).to_be_visible()
