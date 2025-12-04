/**
 * E2E tests for Data Deletion by Time Period (Story 4.5.1)
 *
 * Tests cover:
 * - AC#1: RBAC enforcement (owner-only access)
 * - AC#2: Available periods endpoint (months/days with transaction data)
 * - AC#3: Deletion preview (transaction count, revenue total)
 * - AC#5: Two-step confirmation (type "ELIMINAR")
 * - AC#6: Execute deletion with proper SQL transaction
 * - AC#7: Audit logging of deletions
 */

import { test, expect } from '@playwright/test'

const API_URL = 'http://localhost:8000/api/v1'

// Test user credentials (must be verified owner with company and transactions)
const TEST_USER = {
  email: 'khujta@gmail.com',
  password: 'password.123',
}

test.describe('Data Deletion by Time Period', () => {
  let authToken: string
  let companyId: number
  let locationId: number

  test.beforeAll(async ({ request }) => {
    // Login to get auth token
    const loginResponse = await request.post(`${API_URL}/login/access-token`, {
      form: {
        username: TEST_USER.email,
        password: TEST_USER.password,
      },
    })

    if (loginResponse.ok()) {
      const data = await loginResponse.json()
      authToken = data.access_token
    }

    // Get company info
    if (authToken) {
      const companyResponse = await request.get(`${API_URL}/companies/me`, {
        headers: { Authorization: `Bearer ${authToken}` },
      })

      if (companyResponse.ok()) {
        const company = await companyResponse.json()
        companyId = company.id

        // Get first location
        const locationsResponse = await request.get(
          `${API_URL}/companies/${companyId}/locations`,
          { headers: { Authorization: `Bearer ${authToken}` } }
        )

        if (locationsResponse.ok()) {
          const locations = await locationsResponse.json()
          if (locations.data && locations.data.length > 0) {
            locationId = locations.data[0].id
          }
        }
      }
    }
  })

  test('AC#2: get available periods returns months with transaction data', async ({
    request,
  }) => {
    test.skip(!authToken || !locationId, 'Requires valid test user with location')

    const response = await request.get(
      `${API_URL}/data/locations/${locationId}/available-periods`,
      { headers: { Authorization: `Bearer ${authToken}` } }
    )

    expect(response.ok()).toBeTruthy()
    const data = await response.json()

    // Verify response structure
    expect(data).toHaveProperty('location_id', locationId)
    expect(data).toHaveProperty('location_name')
    expect(data).toHaveProperty('months')
    expect(data).toHaveProperty('days')
    expect(Array.isArray(data.months)).toBeTruthy()
    expect(Array.isArray(data.days)).toBeTruthy()

    // If months exist, verify structure
    if (data.months.length > 0) {
      const month = data.months[0]
      expect(month).toHaveProperty('period') // e.g., "2024-01"
      expect(month).toHaveProperty('label') // e.g., "Enero 2024"
      expect(month).toHaveProperty('transaction_count')
      expect(month).toHaveProperty('revenue_total')
      expect(typeof month.transaction_count).toBe('number')
      expect(typeof month.revenue_total).toBe('number')
    }
  })

  test('AC#2: get available periods with month filter returns days', async ({
    request,
  }) => {
    test.skip(!authToken || !locationId, 'Requires valid test user with location')

    // First get available months
    const monthsResponse = await request.get(
      `${API_URL}/data/locations/${locationId}/available-periods`,
      { headers: { Authorization: `Bearer ${authToken}` } }
    )

    const monthsData = await monthsResponse.json()

    if (monthsData.months.length === 0) {
      test.skip(true, 'No months with data available')
      return
    }

    const selectedMonth = monthsData.months[0].period

    // Now get days for that month
    const response = await request.get(
      `${API_URL}/data/locations/${locationId}/available-periods?month=${selectedMonth}`,
      { headers: { Authorization: `Bearer ${authToken}` } }
    )

    expect(response.ok()).toBeTruthy()
    const data = await response.json()

    expect(data).toHaveProperty('selected_month', selectedMonth)
    expect(Array.isArray(data.days)).toBeTruthy()

    // If days exist, verify structure
    if (data.days.length > 0) {
      const day = data.days[0]
      expect(day).toHaveProperty('period') // e.g., "2024-01-15"
      expect(day).toHaveProperty('label') // e.g., "15 de Enero, 2024"
      expect(day).toHaveProperty('transaction_count')
      expect(day).toHaveProperty('revenue_total')
    }
  })

  test('AC#3: preview deletion shows impact summary', async ({ request }) => {
    test.skip(!authToken || !locationId, 'Requires valid test user with location')

    // First get available months
    const monthsResponse = await request.get(
      `${API_URL}/data/locations/${locationId}/available-periods`,
      { headers: { Authorization: `Bearer ${authToken}` } }
    )

    const monthsData = await monthsResponse.json()

    if (monthsData.months.length === 0) {
      test.skip(true, 'No months with data available for preview test')
      return
    }

    const selectedMonth = monthsData.months[0].period

    // Request preview
    const response = await request.post(
      `${API_URL}/data/locations/${locationId}/deletion-preview`,
      {
        headers: { Authorization: `Bearer ${authToken}` },
        data: {
          deletion_type: 'month',
          period: selectedMonth,
        },
      }
    )

    expect(response.ok()).toBeTruthy()
    const data = await response.json()

    // Verify preview response structure
    expect(data).toHaveProperty('location_id', locationId)
    expect(data).toHaveProperty('location_name')
    expect(data).toHaveProperty('deletion_type', 'month')
    expect(data).toHaveProperty('period', selectedMonth)
    expect(data).toHaveProperty('period_label')
    expect(data).toHaveProperty('transaction_count')
    expect(data).toHaveProperty('revenue_total')
    expect(data).toHaveProperty('date_range')
    expect(data).toHaveProperty('warning_message')

    // Verify warning message is in Spanish
    expect(data.warning_message).toContain('permanentemente')
    expect(typeof data.transaction_count).toBe('number')
    expect(typeof data.revenue_total).toBe('number')
  })

  test('AC#5: deletion requires ELIMINAR confirmation', async ({ request }) => {
    test.skip(!authToken || !locationId, 'Requires valid test user with location')

    // First get available months
    const monthsResponse = await request.get(
      `${API_URL}/data/locations/${locationId}/available-periods`,
      { headers: { Authorization: `Bearer ${authToken}` } }
    )

    const monthsData = await monthsResponse.json()

    if (monthsData.months.length === 0) {
      test.skip(true, 'No months with data available for confirmation test')
      return
    }

    const selectedMonth = monthsData.months[0].period

    // Try deletion without confirmation - should fail
    const noConfirmResponse = await request.delete(
      `${API_URL}/data/locations/${locationId}/transactions`,
      {
        headers: { Authorization: `Bearer ${authToken}` },
        data: {
          deletion_type: 'month',
          period: selectedMonth,
          // Missing confirmation_text
        },
      }
    )

    expect(noConfirmResponse.status()).toBe(422) // Validation error

    // Try deletion with wrong confirmation - should fail
    const wrongConfirmResponse = await request.delete(
      `${API_URL}/data/locations/${locationId}/transactions`,
      {
        headers: { Authorization: `Bearer ${authToken}` },
        data: {
          deletion_type: 'month',
          period: selectedMonth,
          confirmation_text: 'DELETE', // Wrong word
        },
      }
    )

    expect(wrongConfirmResponse.status()).toBe(400)
    const errorData = await wrongConfirmResponse.json()
    expect(errorData.detail).toContain('ELIMINAR')
  })

  test('AC#7: get deletion history returns audit log entries', async ({
    request,
  }) => {
    test.skip(!authToken || !locationId, 'Requires valid test user with location')

    const response = await request.get(
      `${API_URL}/data/locations/${locationId}/deletion-history`,
      { headers: { Authorization: `Bearer ${authToken}` } }
    )

    expect(response.ok()).toBeTruthy()
    const data = await response.json()

    // Verify response structure
    expect(data).toHaveProperty('location_id', locationId)
    expect(data).toHaveProperty('entries')
    expect(data).toHaveProperty('total')
    expect(Array.isArray(data.entries)).toBeTruthy()
    expect(typeof data.total).toBe('number')

    // If entries exist, verify structure
    if (data.entries.length > 0) {
      const entry = data.entries[0]
      expect(entry).toHaveProperty('id')
      expect(entry).toHaveProperty('action', 'data_deletion')
      expect(entry).toHaveProperty('user_email')
      expect(entry).toHaveProperty('location_name')
      expect(entry).toHaveProperty('deletion_type')
      expect(entry).toHaveProperty('period')
      expect(entry).toHaveProperty('rows_deleted')
      expect(entry).toHaveProperty('created_at')
    }
  })

  test('AC#1: unauthenticated request is rejected', async ({ request }) => {
    test.skip(!locationId, 'Requires valid location ID')

    // Try to access without auth
    const response = await request.get(
      `${API_URL}/data/locations/${locationId}/available-periods`
      // No Authorization header
    )

    expect(response.status()).toBe(401)
  })

  test('AC#6, AC#7: execute deletion and verify audit log (integration)', async ({
    request,
  }) => {
    // Note: This is a destructive test. We only run it if there's data
    // and we document that it will actually delete transactions.
    // In a real CI environment, you'd use a test database with seed data.

    test.skip(!authToken || !locationId, 'Requires valid test user with location')

    // First check if we have data to delete
    const monthsResponse = await request.get(
      `${API_URL}/data/locations/${locationId}/available-periods`,
      { headers: { Authorization: `Bearer ${authToken}` } }
    )

    const monthsData = await monthsResponse.json()

    if (monthsData.months.length === 0) {
      test.skip(true, 'No data available for deletion test')
      return
    }

    // Get oldest month (safest to delete)
    const oldestMonth = monthsData.months[monthsData.months.length - 1]

    // Preview the deletion first
    const previewResponse = await request.post(
      `${API_URL}/data/locations/${locationId}/deletion-preview`,
      {
        headers: { Authorization: `Bearer ${authToken}` },
        data: {
          deletion_type: 'month',
          period: oldestMonth.period,
        },
      }
    )

    const preview = await previewResponse.json()
    const expectedCount = preview.transaction_count

    // Skip if no transactions to delete (already empty period)
    if (expectedCount === 0) {
      test.skip(true, 'Selected period has no transactions')
      return
    }

    // Execute the deletion with proper confirmation
    const deleteResponse = await request.delete(
      `${API_URL}/data/locations/${locationId}/transactions`,
      {
        headers: { Authorization: `Bearer ${authToken}` },
        data: {
          deletion_type: 'month',
          period: oldestMonth.period,
          confirmation_text: 'ELIMINAR',
        },
      }
    )

    expect(deleteResponse.ok()).toBeTruthy()
    const result = await deleteResponse.json()

    // Verify deletion result
    expect(result).toHaveProperty('success', true)
    expect(result).toHaveProperty('rows_deleted')
    expect(result).toHaveProperty('audit_log_id')
    expect(result).toHaveProperty('message')
    expect(result.rows_deleted).toBe(expectedCount)

    // Verify audit log was created
    const historyResponse = await request.get(
      `${API_URL}/data/locations/${locationId}/deletion-history`,
      { headers: { Authorization: `Bearer ${authToken}` } }
    )

    const history = await historyResponse.json()

    // Find the audit entry we just created
    const ourEntry = history.entries.find(
      (e: { audit_log_id?: number; id: number }) =>
        e.audit_log_id === result.audit_log_id || e.id === result.audit_log_id
    )

    expect(ourEntry).toBeDefined()
    if (ourEntry) {
      expect(ourEntry.deletion_type).toBe('month')
      expect(ourEntry.period).toBe(oldestMonth.period)
      expect(ourEntry.rows_deleted).toBe(expectedCount)
    }

    // Verify the period no longer appears in available periods
    const updatedMonthsResponse = await request.get(
      `${API_URL}/data/locations/${locationId}/available-periods`,
      { headers: { Authorization: `Bearer ${authToken}` } }
    )

    const updatedMonths = await updatedMonthsResponse.json()
    const deletedPeriodStillExists = updatedMonths.months.some(
      (m: { period: string }) => m.period === oldestMonth.period
    )

    expect(deletedPeriodStillExists).toBeFalsy()
  })
})

test.describe('Data Deletion UI Flow', () => {
  const TEST_USER_EMAIL = 'khujta@gmail.com'
  const TEST_USER_PASSWORD = 'password.123'

  test.beforeEach(async ({ page }) => {
    // Login
    await page.goto('/login')
    await page.fill('input[type="email"]', TEST_USER_EMAIL)
    await page.fill('input[type="password"]', TEST_USER_PASSWORD)
    await page.click('button[type="submit"]')

    // Wait for dashboard to load
    await page.waitForURL('/dashboard')
    await page.waitForSelector('text=Test Company', { timeout: 10000 })
  })

  test('AC#4: Delete data button opens modal from location settings', async ({
    page,
  }) => {
    // Navigate to Settings
    await page.goto('/settings')
    await page.waitForLoadState('networkidle')

    // Click on "Ubicaciones" tab
    await page.click('button:has-text("Ubicaciones")')
    await page.waitForTimeout(500)

    // Look for the delete data icon button (📊 icon for data deletion)
    const deleteDataButton = page.locator(
      'button[title="Eliminar datos de transacciones"]'
    )

    // Check if at least one location has the delete data button
    const buttonCount = await deleteDataButton.count()
    if (buttonCount === 0) {
      test.skip(true, 'No locations found with delete data button')
      return
    }

    // Click the first delete data button
    await deleteDataButton.first().click()

    // Verify modal opens with correct title
    await expect(
      page.locator('h2:has-text("Eliminar Datos de Transacciones")')
    ).toBeVisible()

    // Verify modal has deletion type toggle
    await expect(page.locator('text=Mes Completo')).toBeVisible()
    await expect(page.locator('text=Día Específico')).toBeVisible()

    // Verify history button is present
    await expect(page.locator('text=📋 Historial')).toBeVisible()

    // Close modal
    await page.click('button:has-text("✕")')
    await page.waitForTimeout(300)

    // Verify modal is closed
    await expect(
      page.locator('h2:has-text("Eliminar Datos de Transacciones")')
    ).not.toBeVisible()
  })

  test('AC#4: Modal shows Spanish labels throughout', async ({ page }) => {
    // Navigate to Settings -> Ubicaciones
    await page.goto('/settings')
    await page.waitForLoadState('networkidle')
    await page.click('button:has-text("Ubicaciones")')
    await page.waitForTimeout(500)

    const deleteDataButton = page.locator(
      'button[title="Eliminar datos de transacciones"]'
    )
    const buttonCount = await deleteDataButton.count()
    if (buttonCount === 0) {
      test.skip(true, 'No locations found')
      return
    }

    await deleteDataButton.first().click()

    // Wait for modal
    await expect(
      page.locator('h2:has-text("Eliminar Datos de Transacciones")')
    ).toBeVisible()

    // Check Spanish labels
    await expect(page.locator('text=Eliminar por:')).toBeVisible()
    await expect(page.locator('text=Mes Completo')).toBeVisible()
    await expect(page.locator('text=Día Específico')).toBeVisible()
    await expect(page.locator('button:has-text("Cancelar")')).toBeVisible()
    await expect(
      page.locator('button:has-text("Ver Vista Previa →")')
    ).toBeVisible()

    // Close modal
    await page.click('button:has-text("✕")')
  })

  test('AC#7: History view shows deletion records', async ({ page }) => {
    // Navigate to Settings -> Ubicaciones
    await page.goto('/settings')
    await page.waitForLoadState('networkidle')
    await page.click('button:has-text("Ubicaciones")')
    await page.waitForTimeout(500)

    const deleteDataButton = page.locator(
      'button[title="Eliminar datos de transacciones"]'
    )
    const buttonCount = await deleteDataButton.count()
    if (buttonCount === 0) {
      test.skip(true, 'No locations found')
      return
    }

    await deleteDataButton.first().click()

    // Wait for modal and click history
    await expect(
      page.locator('h2:has-text("Eliminar Datos de Transacciones")')
    ).toBeVisible()
    await page.click('text=📋 Historial')

    // Verify history view appears
    await expect(
      page.locator('text=Historial de Eliminaciones')
    ).toBeVisible()

    // Check for table headers or empty state
    const hasEntries = await page.locator('table').isVisible()
    if (hasEntries) {
      await expect(page.locator('th:has-text("Fecha")')).toBeVisible()
      await expect(page.locator('th:has-text("Período")')).toBeVisible()
      await expect(page.locator('th:has-text("Eliminados")')).toBeVisible()
      await expect(page.locator('th:has-text("Usuario")')).toBeVisible()
    } else {
      // Empty state
      await expect(
        page.locator('text=No hay eliminaciones registradas')
      ).toBeVisible()
    }

    // Navigate back
    await page.click('text=← Volver')

    // Verify we're back on select screen
    await expect(page.locator('text=Mes Completo')).toBeVisible()

    // Close modal
    await page.click('button:has-text("✕")')
  })
})
