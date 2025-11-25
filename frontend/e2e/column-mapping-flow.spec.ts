import { test, expect } from '@playwright/test'
import path from 'path'
import { fileURLToPath } from 'url'
import { dirname } from 'path'

/**
 * Column Mapping Flow E2E Tests
 * Story 4.2 - Column Mapping Interface with Chilean POS Intelligence
 *
 * Tests column mapping functionality with auto-detection and manual override
 *
 * AC#9: Column mapping interface displayed
 * AC#10: Auto-detect mappings with Chilean POS patterns (Defontana, Buk, Nubox, Siigo)
 * AC#11: "Fecha Venta" → in_dt (High confidence)
 * AC#12: User can confirm or override mappings
 * AC#13: Sample values displayed (first 3)
 * AC#14: Color-coded validation feedback
 * AC#15: Required columns enforced before continue
 * AC#16: Save mapping as template
 */

const __filename = fileURLToPath(import.meta.url)
const __dirname = dirname(__filename)

const TEST_USER_EMAIL = 'brownbullforest@gmail.com'
const TEST_USER_PASSWORD = 'password.123'
const BASE_URL = 'http://localhost:5173'

// Test CSV file with Defontana-style headers
const DEFONTANA_CSV_PATH = path.join(__dirname, 'fixtures', 'defontana-sample.csv')

test.describe('Column Mapping with Auto-Detection', () => {
  test.beforeEach(async ({ page }) => {
    // Login before each test
    await page.goto(`${BASE_URL}/login`)
    await page.fill('input[type="email"]', TEST_USER_EMAIL)
    await page.fill('input[type="password"]', TEST_USER_PASSWORD)
    await page.click('button[type="submit"]')

    // Wait for redirect to dashboard
    await page.waitForURL('**/dashboard', { timeout: 10000 })
  })

  test('AC#9-16: Defontana CSV auto-mapping with HIGH confidence', async ({ page }) => {
    // Navigate to upload page
    await page.goto(`${BASE_URL}/upload`)
    await expect(page).toHaveURL(/.*upload/)

    // Upload Defontana-style CSV file
    const fileInput = page.locator('input[type="file"]')
    await fileInput.setInputFiles(DEFONTANA_CSV_PATH)

    // Wait for preview to load
    await page.waitForSelector('text=/Vista previa/i', { timeout: 10000 })

    // Click "Continue to Mapping" button
    const continueButton = page.locator('button', { hasText: /Continuar|Continue/i })
    await continueButton.click()

    // AC#9: Verify column mapping interface is displayed
    await expect(page.getByText(/Mapeo de columnas/i)).toBeVisible({ timeout: 5000 })

    // AC#10: Verify Chilean POS detection badge (Defontana)
    await expect(
      page.getByText(/POS Chileno|Defontana/i).first(),
    ).toBeVisible({ timeout: 3000 })

    // AC#11: Verify "Fecha Venta" is auto-mapped to "in_dt" with HIGH confidence
    const fechaMapping = page.locator('[data-csv-column="Fecha Venta"]')
    await expect(fechaMapping).toBeVisible()
    await expect(fechaMapping.getByText(/in_dt/i)).toBeVisible()
    await expect(fechaMapping.getByText(/Alta|High/i)).toBeVisible() // Confidence badge

    // AC#13: Verify sample values are displayed (first 3)
    await expect(fechaMapping.getByText(/15\/11\/2025/)).toBeVisible()

    // AC#14: Verify color-coded validation feedback
    // Required field mapped should have green/success styling
    const requiredMappedIndicator = page.locator('[data-validation-status="mapped-required"]')
    await expect(requiredMappedIndicator.first()).toBeVisible()

    // AC#15: Verify all required columns are mapped
    const requiredColumns = ['in_dt', 'in_trans_id', 'in_product_id', 'in_quantity', 'in_price_total']
    for (const col of requiredColumns) {
      const columnMapping = page.locator(`[data-system-column="${col}"]`)
      await expect(columnMapping).toBeVisible()
      // Check that column has a CSV column assigned (not empty/unmapped)
      await expect(columnMapping.locator('[data-mapped="true"]')).toBeVisible()
    }

    // AC#16: Save mapping as template
    const saveTemplateCheckbox = page.locator('input[type="checkbox"]', {
      hasText: /Guardar como plantilla|Save as template/i,
    })
    await saveTemplateCheckbox.check()

    // Enter template name
    const templateNameInput = page.locator('input[placeholder*="Nombre"]', {
      hasText: /plantilla|template/i,
    })
    await templateNameInput.fill('Defontana Monthly Upload')

    // Verify "Continue" button is enabled (all required fields mapped)
    const finalContinueButton = page.locator('button', { hasText: /Continuar|Continue/i })
    await expect(finalContinueButton).toBeEnabled()

    // Click continue to save mapping
    await finalContinueButton.click()

    // Verify success message or navigation
    await expect(page.getByText(/plantilla guardada|template saved/i)).toBeVisible({
      timeout: 5000,
    })
  })

  test('AC#12: Manual override of auto-detected mapping', async ({ page }) => {
    // Navigate to upload page
    await page.goto(`${BASE_URL}/upload`)

    // Upload CSV file
    const fileInput = page.locator('input[type="file"]')
    await fileInput.setInputFiles(DEFONTANA_CSV_PATH)

    // Wait for preview
    await page.waitForSelector('text=/Vista previa/i', { timeout: 10000 })

    // Continue to mapping
    const continueButton = page.locator('button', { hasText: /Continuar|Continue/i })
    await continueButton.click()

    // Wait for mapping interface
    await expect(page.getByText(/Mapeo de columnas/i)).toBeVisible({ timeout: 5000 })

    // AC#12: Override auto-detected mapping for "Total Neto"
    // Scenario: User disagrees with auto-mapping and manually changes it
    const totalNetoMapping = page.locator('[data-csv-column="Total Neto"]')
    await expect(totalNetoMapping).toBeVisible()

    // Find dropdown selector for this CSV column
    const dropdownSelector = totalNetoMapping.locator('select').first()
    await dropdownSelector.selectOption('in_price_total')

    // Verify manual mapping is reflected
    await expect(totalNetoMapping.getByText(/in_price_total/i)).toBeVisible()

    // Verify confidence badge updates to "Manual" or removes auto-detection badge
    await expect(totalNetoMapping.getByText(/Manual/i)).toBeVisible({ timeout: 2000 })

    // AC#14: Verify validation status updates (should still be green/valid)
    const priceColumnValidation = page.locator('[data-system-column="in_price_total"]')
    await expect(priceColumnValidation.locator('[data-validation-status="mapped-required"]')).toBeVisible()

    // Verify "Continue" button remains enabled
    const finalContinueButton = page.locator('button', { hasText: /Continuar|Continue/i })
    await expect(finalContinueButton).toBeEnabled()
  })
})
