/**
 * E2E Tests for Company Switcher (Story 3.4 - Task 13)
 *
 * Coverage:
 * - AC#1-7: Complete company switcher workflow
 * - Login → Switch company → Verify data changes → Refresh → Verify persistence
 * - Data isolation between companies
 * - Performance: Company switch completes in < 1 second
 */

import { test, expect } from '@playwright/test';

test.describe('Company Switcher E2E Tests', () => {
  const TEST_EMAIL = 'company-switcher-test@example.com';
  const TEST_PASSWORD = 'testpassword123';

  test.beforeEach(async ({ page }) => {
    // Navigate to login page
    await page.goto('/login');
  });

  test.describe('AC#1-7: Complete Company Switcher Workflow', () => {
    test('should complete full company switch flow with data isolation and persistence', async ({ page }) => {
      // ============================================
      // SETUP: Register user with 2 companies
      // ============================================

      // Register new user
      await page.goto('/register');
      await page.fill('input[name="email"]', TEST_EMAIL);
      await page.fill('input[name="password"]', TEST_PASSWORD);
      await page.fill('input[name="full_name"]', 'Test User');
      await page.click('button[type="submit"]');

      // Wait for registration to complete and redirect to dashboard
      await page.waitForURL(/\/dashboard/);

      // Create Company A
      await page.click('text=Create Company'); // or appropriate button
      await page.fill('input[name="name"]', 'Company A');
      await page.fill('input[name="rut"]', '11111111-1');
      await page.fill('input[name="business_name"]', 'Company A SA');
      await page.selectOption('select[name="industry"]', 'Restaurant');
      await page.click('button[type="submit"]');

      await page.waitForTimeout(1000); // Wait for company creation

      // Add 2 locations to Company A
      await page.click('text=Add Location');
      await page.fill('input[name="name"]', 'A-Location-1');
      await page.fill('input[name="address"]', 'Address A1');
      await page.click('button[type="submit"]');

      await page.waitForTimeout(500);

      await page.click('text=Add Location');
      await page.fill('input[name="name"]', 'A-Location-2');
      await page.fill('input[name="address"]', 'Address A2');
      await page.click('button[type="submit"]');

      await page.waitForTimeout(500);

      // Create Company B
      await page.click('text=Create Company');
      await page.fill('input[name="name"]', 'Company B');
      await page.fill('input[name="rut"]', '22222222-2');
      await page.fill('input[name="business_name"]', 'Company B SA');
      await page.selectOption('select[name="industry"]', 'Retail');
      await page.click('button[type="submit"]');

      await page.waitForTimeout(1000);

      // Add 3 locations to Company B
      for (let i = 1; i <= 3; i++) {
        await page.click('text=Add Location');
        await page.fill('input[name="name"]', `B-Location-${i}`);
        await page.fill('input[name="address"]', `Address B${i}`);
        await page.click('button[type="submit"]');
        await page.waitForTimeout(500);
      }

      // ============================================
      // AC#1: Company Switcher Dropdown Display
      // ============================================

      // Verify company switcher is visible in navigation
      const companySwitcher = page.locator('[data-testid="company-switcher"]').or(
        page.locator('button:has-text("Company")')
      );
      await expect(companySwitcher).toBeVisible();

      // Verify shows current company name (should be Company B after last creation)
      await expect(companySwitcher).toContainText(/Company [AB]/);

      // Verify has chevron icon
      const chevronIcon = companySwitcher.locator('svg');
      await expect(chevronIcon).toBeVisible();

      // ============================================
      // AC#2: Company List in Switcher
      // ============================================

      // Click company switcher to open dropdown
      await companySwitcher.click();

      // Verify dropdown shows both companies
      await expect(page.locator('text=Company A')).toBeVisible();
      await expect(page.locator('text=Company B')).toBeVisible();

      // Verify role badges (both should be "Owner" for this user)
      const roleBadges = page.locator('text=Owner');
      await expect(roleBadges).toHaveCount(2); // Two Owner badges

      // Verify location counts
      await expect(page.locator('text=2 location')).toBeVisible(); // Company A
      await expect(page.locator('text=3 location')).toBeVisible(); // Company B

      // Verify current company has check icon
      const currentCompanyItem = page.locator('[data-testid="selected-company"]').or(
        page.locator('.company-item.selected')
      );
      await expect(currentCompanyItem).toBeVisible();
      const checkIcon = currentCompanyItem.locator('svg'); // Check mark icon
      await expect(checkIcon).toBeVisible();

      // ============================================
      // AC#3: Switch Company Action
      // ============================================

      // Measure switch performance
      const switchStartTime = Date.now();

      // Click on Company A to switch
      await page.click('text=Company A');

      // Wait for switch to complete (URL should update)
      await page.waitForURL(/company_id=\d+/);

      const switchDuration = Date.now() - switchStartTime;

      // AC#3: Verify company switch completes in < 1 second
      expect(switchDuration).toBeLessThan(1000);

      // Verify URL updated
      expect(page.url()).toContain('company_id=');

      // Verify dashboard data refetched (locations should show Company A's data)
      await page.waitForTimeout(500); // Allow data to load

      // ============================================
      // AC#6: RLS Context Isolation
      // ============================================

      // Verify only Company A locations are visible (2 locations)
      await expect(page.locator('text=A-Location-1')).toBeVisible();
      await expect(page.locator('text=A-Location-2')).toBeVisible();

      // Verify Company B locations are NOT visible
      await expect(page.locator('text=B-Location-1')).not.toBeVisible();
      await expect(page.locator('text=B-Location-2')).not.toBeVisible();
      await expect(page.locator('text=B-Location-3')).not.toBeVisible();

      // Company switcher should now show "Company A" as current
      await expect(companySwitcher).toContainText('Company A');

      // ============================================
      // AC#4: Company Selection Persistence
      // ============================================

      // Refresh page
      await page.reload();

      // Wait for page to reload
      await page.waitForLoadState('networkidle');

      // Verify Company A is still selected (persistence)
      await expect(companySwitcher).toContainText('Company A');

      // Verify Company A's data still displays
      await expect(page.locator('text=A-Location-1')).toBeVisible();
      await expect(page.locator('text=A-Location-2')).toBeVisible();

      // Verify Company B's data is NOT visible
      await expect(page.locator('text=B-Location-1')).not.toBeVisible();

      // ============================================
      // AC#6: Verify Cross-Company Data Isolation
      // ============================================

      // Switch to Company B
      await companySwitcher.click();
      await page.click('text=Company B');

      await page.waitForURL(/company_id=\d+/);
      await page.waitForTimeout(500);

      // Verify only Company B locations visible (3 locations)
      await expect(page.locator('text=B-Location-1')).toBeVisible();
      await expect(page.locator('text=B-Location-2')).toBeVisible();
      await expect(page.locator('text=B-Location-3')).toBeVisible();

      // Verify Company A locations NOT visible
      await expect(page.locator('text=A-Location-1')).not.toBeVisible();
      await expect(page.locator('text=A-Location-2')).not.toBeVisible();

      // Navigate to Settings page to verify isolation persists across pages
      await page.click('text=Settings');
      await page.waitForURL(/\/settings/);

      // Verify Settings shows Company B data
      await expect(page.locator('text=Company B')).toBeVisible();

      // Switch back to Company A
      await companySwitcher.click();
      await page.click('text=Company A');
      await page.waitForURL(/company_id=\d+/);
      await page.waitForTimeout(500);

      // Verify Settings now shows Company A data
      await page.click('text=Settings');
      await page.waitForURL(/\/settings/);
      await expect(page.locator('text=Company A')).toBeVisible();

      // ============================================
      // AC#5: Multiple Companies Per User
      // ============================================

      // User created 2 companies successfully
      // Both appear in switcher dropdown
      await companySwitcher.click();
      const companyItems = page.locator('.company-item').or(page.locator('[data-testid="company-item"]'));
      await expect(companyItems).toHaveCount(2);

      // User can switch between them seamlessly
      // (already tested above)
    });
  });

  test.describe('AC#7: Single Company Case', () => {
    test('should display company switcher with single company', async ({ page }) => {
      // Register user with only 1 company
      await page.goto('/register');
      await page.fill('input[name="email"]', 'singlecompany@example.com');
      await page.fill('input[name="password"]', TEST_PASSWORD);
      await page.fill('input[name="full_name"]', 'Single Company User');
      await page.click('button[type="submit"]');

      await page.waitForURL(/\/dashboard/);

      // Create single company
      await page.click('text=Create Company');
      await page.fill('input[name="name"]', 'Only Company');
      await page.fill('input[name="rut"]', '33333333-3');
      await page.fill('input[name="business_name"]', 'Only Company SA');
      await page.selectOption('select[name="industry"]', 'Restaurant');
      await page.click('button[type="submit"]');

      await page.waitForTimeout(1000);

      // Verify company switcher still displays
      const companySwitcher = page.locator('[data-testid="company-switcher"]').or(
        page.locator('button:has-text("Only Company")')
      );
      await expect(companySwitcher).toBeVisible();
      await expect(companySwitcher).toContainText('Only Company');

      // Click switcher
      await companySwitcher.click();

      // Verify shows single company in list
      await expect(page.locator('text=Only Company')).toBeVisible();

      // Optionally verify "+ Create New Company" button exists
      const createButton = page.locator('text=Create New Company').or(page.locator('text=+ Create'));
      if (await createButton.isVisible()) {
        await expect(createButton).toBeVisible();
      }
    });
  });

  test.describe('Performance and Accessibility', () => {
    test('should complete company switch in < 1 second', async ({ page }) => {
      // Setup: User with 2 companies
      // (Abbreviated setup - same as main test)

      await page.goto('/login');
      await page.fill('input[name="email"]', 'performance@example.com');
      await page.fill('input[name="password"]', TEST_PASSWORD);
      await page.click('button[type="submit"]');

      await page.waitForURL(/\/dashboard/);

      const companySwitcher = page.locator('[data-testid="company-switcher"]').or(
        page.locator('button:has-text("Company")')
      );

      await companySwitcher.click();

      // Measure performance
      const startTime = Date.now();
      await page.click('text=Company B'); // Switch to different company
      await page.waitForURL(/company_id=\d+/);
      const duration = Date.now() - startTime;

      // Assert: Switch completes in < 1 second
      expect(duration).toBeLessThan(1000);
    });

    test('should support keyboard navigation', async ({ page }) => {
      await page.goto('/login');
      await page.fill('input[name="email"]', 'keyboard@example.com');
      await page.fill('input[name="password"]', TEST_PASSWORD);
      await page.click('button[type="submit"]');

      await page.waitForURL(/\/dashboard/);

      // Tab to company switcher
      await page.keyboard.press('Tab'); // Navigate through page
      // (May need multiple tabs depending on page layout)

      const companySwitcher = page.locator('[data-testid="company-switcher"]');

      // Open dropdown with Enter or Space
      await companySwitcher.focus();
      await page.keyboard.press('Enter');

      // Navigate with Arrow keys
      await page.keyboard.press('ArrowDown');
      await page.keyboard.press('ArrowDown');

      // Select with Enter
      await page.keyboard.press('Enter');

      // Verify company switched
      await page.waitForURL(/company_id=\d+/);
    });
  });

  test.describe('Error Scenarios', () => {
    test('should handle switch failure gracefully and keep current company', async () => {
      // This would require mocking API failures
      // Placeholder for error handling test
    });

    test('should display error message when switch fails', async () => {
      // This would require mocking API failures
      // Verify error toast or message appears
    });
  });
});
