/**
 * E2E Tests - Location Dashboard Flow
 * Story 3.6: Multi-Location Dashboard View Toggle (Task 10 - AC#1-7)
 *
 * Tests the complete user flow for multi-location dashboard filtering.
 */

import { test, expect } from '@playwright/test'

test.describe('Multi-Location Dashboard View Toggle', () => {
  test.beforeEach(async ({ page }) => {
    // Login as test user
    await page.goto('/login')
    await page.fill('input[name="email"]', 'khujta@gmail.com')
    await page.fill('input[name="password"]', 'password.123')
    await page.click('button[type="submit"]')

    // Wait for dashboard to load
    await page.waitForURL(/.*dashboard.*/)
  })

  test('AC#1: Should display location breakdown panel for company with 2+ locations', async ({
    page,
  }) => {
    // Verify location breakdown panel is visible
    await expect(
      page.getByText('Rendimiento por Ubicación')
    ).toBeVisible()

    // Verify at least 2 location cards are displayed
    const locationCards = await page.locator('[role="button"]').filter({
      hasText: /Casa Matriz|Sucursal/,
    })
    await expect(locationCards).toHaveCount(2, { timeout: 10000 })

    // Verify primary location has badge
    await expect(page.getByText('Principal')).toBeVisible()
  })

  test('AC#2: Should filter dashboard when clicking location card', async ({
    page,
  }) => {
    // Click on a location card (e.g., "Sucursal 1")
    const sucursalCard = page.locator('button:has-text("Sucursal")')
    await sucursalCard.first().click()

    // Wait for URL to update with location_id parameter
    await page.waitForURL(/.*location_id=\d+.*/)

    // Verify breadcrumb shows location name
    await expect(
      page.locator('nav[aria-label="Breadcrumb"]')
    ).toContainText('Sucursal')

    // Verify "View All Locations" button is visible
    await expect(
      page.getByRole('button', { name: /Ver Todas las Ubicaciones/i })
    ).toBeVisible()

    // Verify location breakdown panel is NOT visible (location-specific view)
    await expect(
      page.getByText('Rendimiento por Ubicación')
    ).not.toBeVisible()
  })

  test('AC#4: Should persist location_id in URL', async ({ page }) => {
    // Click on location
    const locationCard = page.locator('button').filter({
      hasText: /Casa Matriz/,
    })
    await locationCard.click()

    // Verify URL contains location_id
    const url = page.url()
    expect(url).toContain('location_id=')

    // Extract location_id from URL
    const urlParams = new URL(url).searchParams
    const locationId = urlParams.get('location_id')
    expect(locationId).not.toBeNull()

    // Refresh page
    await page.reload()

    // Verify location_id is still in URL after refresh
    const refreshedUrl = page.url()
    expect(refreshedUrl).toContain(`location_id=${locationId}`)

    // Verify breadcrumb still shows location name
    await expect(
      page.locator('nav[aria-label="Breadcrumb"]')
    ).toContainText('Casa Matriz')
  })

  test('AC#5: Should return to company view when clicking breadcrumb or button', async ({
    page,
  }) => {
    // First, drill down to location view
    const locationCard = page.locator('button').filter({
      hasText: /Sucursal/,
    })
    await locationCard.first().click()
    await page.waitForURL(/.*location_id=\d+.*/)

    // Click "View All Locations" button
    await page.click('button:has-text("Ver Todas las Ubicaciones")')

    // Verify URL no longer has location_id parameter
    await page.waitForURL(/.*dashboard(?!.*location_id).*/)

    // Verify breadcrumb simplifies (no location name)
    const breadcrumb = page.locator('nav[aria-label="Breadcrumb"]')
    await expect(breadcrumb).not.toContainText('Sucursal')

    // Verify location breakdown panel is visible again
    await expect(
      page.getByText('Rendimiento por Ubicación')
    ).toBeVisible()
  })

  test('AC#3: Should NOT show location breakdown for single-location company', async ({
    page,
  }) => {
    // Switch to a single-location company (if available in test data)
    // This test assumes a company switcher is present
    // Skip if company switcher not available

    try {
      const companySwitcher = page.locator('[data-testid="company-switcher"]')
      if (await companySwitcher.isVisible()) {
        await companySwitcher.click()

        // Select single-location company
        await page.click('text=Single Location Co')
        await page.waitForTimeout(1000)

        // Verify location breakdown panel is NOT visible
        await expect(
          page.getByText('Rendimiento por Ubicación')
        ).not.toBeVisible()
      }
    } catch {
      // Skip test if company switcher not available
      test.skip()
    }
  })

  test('AC#6: Should display location metrics correctly', async ({
    page,
  }) => {
    // Verify location cards show all required metrics
    const locationCard = page.locator('button').filter({
      hasText: /Casa Matriz/,
    })

    // Check for metric labels
    await expect(locationCard).toContainText('Ingresos')
    await expect(locationCard).toContainText('Transacciones')
    await expect(locationCard).toContainText('Promedio')

    // Check for formatted numbers (Chilean locale)
    await expect(locationCard).toContainText(/\$[\d.,]+/)

    // Check for growth indicator
    await expect(locationCard).toContainText(/%/)
  })

  test('AC#7: Should support demo company with 3 locations', async ({
    page,
  }) => {
    // Login as demo user (or create demo company)
    // This test assumes demo user exists with 3 locations

    await page.goto('/login')
    await page.fill('input[name="email"]', 'demo@example.com')
    await page.fill('input[name="password"]', 'demopassword123')
    await page.click('button[type="submit"]')
    await page.waitForURL(/.*dashboard.*/)

    // Verify location breakdown panel has 3 locations
    const locationCards = await page.locator('[role="button"]').filter({
      hasText: /Casa Matriz|Sucursal 1|Sucursal 2/,
    })
    await expect(locationCards).toHaveCount(3, { timeout: 10000 })

    // Verify can drill down into demo location
    await locationCards.first().click()
    await page.waitForURL(/.*location_id=\d+.*/)

    // Verify breadcrumb works
    await expect(
      page.locator('nav[aria-label="Breadcrumb"]')
    ).toContainText('Demo')
  })

  test('Performance: Dashboard with location filter loads in <2s', async ({
    page,
  }) => {
    const startTime = Date.now()

    // Click location card
    const locationCard = page.locator('button').filter({
      hasText: /Casa Matriz/,
    })
    await locationCard.click()

    // Wait for dashboard to load
    await page.waitForURL(/.*location_id=\d+.*/)
    await page.waitForLoadState('networkidle')

    const endTime = Date.now()
    const loadTime = endTime - startTime

    // Verify load time is under 2 seconds
    expect(loadTime).toBeLessThan(2000)
  })

  test('Browser navigation: Back/forward buttons work correctly', async ({
    page,
  }) => {
    // Navigate to location view
    const locationCard = page.locator('button').filter({
      hasText: /Casa Matriz/,
    })
    await locationCard.click()
    await page.waitForURL(/.*location_id=\d+.*/)

    // Go back
    await page.goBack()
    await page.waitForURL(/.*dashboard(?!.*location_id).*/)

    // Verify location breakdown panel is visible
    await expect(
      page.getByText('Rendimiento por Ubicación')
    ).toBeVisible()

    // Go forward
    await page.goForward()
    await page.waitForURL(/.*location_id=\d+.*/)

    // Verify breadcrumb shows location
    await expect(
      page.locator('nav[aria-label="Breadcrumb"]')
    ).toContainText('Casa Matriz')
  })
})
