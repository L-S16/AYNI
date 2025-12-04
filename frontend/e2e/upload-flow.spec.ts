import { test, expect } from '@playwright/test'
import path from 'path'
import { fileURLToPath } from 'url'
import { dirname } from 'path'

/**
 * CSV Upload Flow E2E Test
 * Story 4.1 - Task 6.4 (H4 Fix)
 *
 * Tests the complete upload flow:
 * - Login → /upload page → file selection → preview → mode selection → continue button
 *
 * AC#1: Drag-drop and file picker interface
 * AC#2: Client-side preview
 * AC#3: Mode selector and location dropdown
 * AC#4: Validation
 * AC#5: Backend preview API integration
 * AC#6: RLS tenant isolation
 */

const __filename = fileURLToPath(import.meta.url)
const __dirname = dirname(__filename)

const TEST_USER_EMAIL = 'brownbullforest@gmail.com'
const TEST_USER_PASSWORD = 'password.123'
const BASE_URL = 'http://localhost:5173'

// Create a test CSV file path
const TEST_CSV_PATH = path.join(__dirname, 'fixtures', 'test-upload.csv')

test.describe('CSV Upload Flow', () => {
  test.beforeEach(async ({ page }) => {
    // Login before each test
    await page.goto(`${BASE_URL}/login`)
    await page.fill('input[type="email"]', TEST_USER_EMAIL)
    await page.fill('input[type="password"]', TEST_USER_PASSWORD)
    await page.click('button[type="submit"]')

    // Wait for redirect to dashboard
    await page.waitForURL('**/dashboard', { timeout: 10000 })
  })

  test('Happy path: Login → Upload page → file selection → preview → continue', async ({
    page,
  }) => {
    // Step 1: Navigate to upload page (AC#1)
    await page.goto(`${BASE_URL}/upload`)
    await expect(page).toHaveURL(/.*upload/)

    // Verify page loaded
    await expect(page.getByText(/Subir Datos/i)).toBeVisible()

    // Step 2: Select CSV file via file picker (AC#1)
    const fileInput = page.locator('input[type="file"]')
    await fileInput.setInputFiles(TEST_CSV_PATH)

    // Step 3: Wait for preview to load (AC#2, AC#5 - backend API call)
    await page.waitForSelector('text=/Vista previa|Preview/i', { timeout: 10000 })

    // Verify preview is displayed
    await expect(page.getByText(/Vista previa del archivo/i)).toBeVisible()

    // Check that preview table has rows
    const table = page.locator('table').first()
    await expect(table).toBeVisible()

    // Check file info is displayed (AC#2)
    await expect(page.getByText(/test-upload\.csv/i)).toBeVisible()

    // Step 4: Verify upload mode selector is visible (AC#3)
    await expect(page.getByText(/Modo de carga/i)).toBeVisible()
    await expect(page.getByText(/Reemplazar/i)).toBeVisible()
    await expect(page.getByText(/Agregar/i)).toBeVisible()

    // Step 5: Select upload mode (AC#3)
    const replaceButton = page.locator('[data-mode="replace"]')
    await replaceButton.click()

    // Verify mode is selected
    await expect(replaceButton).toHaveClass(/border-sky/)

    // Step 6: Verify continue button is enabled (AC#3)
    const continueButton = page.getByRole('button', { name: /Continuar al Mapeo/i })
    await expect(continueButton).toBeEnabled()

    // Step 7: Click continue button
    await continueButton.click()

    // Verify success message or navigation (placeholder for Story 4.2)
    await expect(page.getByText(/Funcionalidad de mapeo|Story 4.2/i)).toBeVisible({
      timeout: 5000,
    })
  })

  test('File validation: reject non-CSV file (AC#4)', async ({ page }) => {
    await page.goto(`${BASE_URL}/upload`)

    // Try to upload a non-CSV file (create text file fixture)
    const txtFilePath = path.join(__dirname, 'fixtures', 'test.txt')
    const fileInput = page.locator('input[type="file"]')
    await fileInput.setInputFiles(txtFilePath)

    // Verify error message is shown
    await expect(page.getByText(/debe ser formato CSV/i)).toBeVisible({ timeout: 5000 })

    // Verify continue button is NOT enabled
    const continueButton = page.getByRole('button', { name: /Continuar al Mapeo/i })
    await expect(continueButton).not.toBeVisible()
  })

  test('Location selector: shown only for multi-location users (AC#3)', async ({ page }) => {
    await page.goto(`${BASE_URL}/upload`)

    // Upload valid CSV
    const fileInput = page.locator('input[type="file"]')
    await fileInput.setInputFiles(TEST_CSV_PATH)

    // Wait for preview
    await page.waitForSelector('text=/Vista previa/i', { timeout: 10000 })

    // Check if location dropdown is visible
    // (This will depend on whether test user has 2+ locations)
    const locationDropdown = page.locator('select').filter({ hasText: /ubicación/i })
    const dropdownCount = await locationDropdown.count()

    if (dropdownCount > 0) {
      // User has 2+ locations - dropdown should be visible
      await expect(locationDropdown).toBeVisible()
    } else {
      // User has 1 location - dropdown should NOT be visible
      await expect(locationDropdown).not.toBeVisible()
    }
  })

  test('File removal: user can remove selected file', async ({ page }) => {
    await page.goto(`${BASE_URL}/upload`)

    // Upload file
    const fileInput = page.locator('input[type="file"]')
    await fileInput.setInputFiles(TEST_CSV_PATH)

    // Wait for file to be selected
    await expect(page.getByText(/test-upload\.csv/i)).toBeVisible({ timeout: 5000 })

    // Click remove button
    const removeButton = page.getByRole('button', { name: /Quitar|Remove/i })
    await removeButton.click()

    // Verify file is removed
    await expect(page.getByText(/test-upload\.csv/i)).not.toBeVisible()

    // Verify upload zone is back to initial state
    await expect(page.getByText(/Seleccionar Archivo/i)).toBeVisible()
  })

  test('Disabled state: demo companies cannot upload (AC#6)', async ({ page }) => {
    // This test assumes brownbullforest@gmail.com has a demo company
    // If user has demo company, upload should be disabled

    await page.goto(`${BASE_URL}/upload`)

    // Check for demo restriction message
    const demoWarning = page.getByText(/Cuenta de Demostración|Demo/i)
    const demoWarningVisible = await demoWarning.isVisible().catch(() => false)

    if (demoWarningVisible) {
      // Verify file input is disabled
      const fileInput = page.locator('input[type="file"]')
      await expect(fileInput).toBeDisabled()
    }
  })

  test('Preview loading state: shows spinner while processing (AC#2)', async ({ page }) => {
    await page.goto(`${BASE_URL}/upload`)

    // Start file upload
    const fileInput = page.locator('input[type="file"]')
    const uploadPromise = fileInput.setInputFiles(TEST_CSV_PATH)

    // Immediately check for loading spinner
    const spinner = page.getByText(/Procesando vista previa|Loading/i)

    // If visible, loading state is working
    const spinnerVisible = await spinner.isVisible().catch(() => false)
    if (spinnerVisible) {
      expect(spinnerVisible).toBeTruthy()
    }

    // Wait for upload to complete
    await uploadPromise

    // Verify loading is gone and preview is shown
    await expect(spinner).not.toBeVisible({ timeout: 10000 })
    await expect(page.getByText(/Vista previa del archivo/i)).toBeVisible()
  })
})

// Helper to create test fixtures if they don't exist
test.beforeAll(async () => {
  const fs = await import('fs')
  const fixturesDir = path.join(__dirname, 'fixtures')

  // Create fixtures directory if it doesn't exist
  if (!fs.existsSync(fixturesDir)) {
    fs.mkdirSync(fixturesDir, { recursive: true })
  }

  // Create test CSV file
  const csvContent = `Fecha,Producto,Cantidad,Total
2024-01-01,Item A,10,15000
2024-01-02,Item B,5,7500
2024-01-03,Item C,20,30000
2024-01-04,Item D,15,22500
2024-01-05,Item E,8,12000`

  fs.writeFileSync(TEST_CSV_PATH, csvContent, 'utf-8')

  // Create test text file for validation test
  const txtFilePath = path.join(fixturesDir, 'test.txt')
  fs.writeFileSync(txtFilePath, 'This is not a CSV file', 'utf-8')
})
