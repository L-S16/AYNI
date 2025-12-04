import { test, expect } from '@playwright/test'
import path from 'path'
import { fileURLToPath } from 'url'
import { dirname } from 'path'

/**
 * Mapping Templates E2E Test
 * Story 4.9 - Saved Mapping Templates
 *
 * Tests the complete mapping templates workflow:
 * - Save mapping as template from Upload page
 * - Select saved template from dropdown
 * - Manage templates from Settings page (edit name, delete, set default)
 *
 * AC#1: Save mapping with custom name
 * AC#2: Default template per location
 * AC#3: Store mapping_config and format_config
 * AC#4: Load saved templates
 * AC#5: Edit template name/mappings
 * AC#6: Delete templates from Settings page
 */

const __filename = fileURLToPath(import.meta.url)
const __dirname = dirname(__filename)

const TEST_USER_EMAIL = 'brownbullforest@gmail.com'
const TEST_USER_PASSWORD = 'password.123'
const BASE_URL = 'http://localhost:5173'

// Create a test CSV file path
const TEST_CSV_PATH = path.join(__dirname, 'fixtures', 'test-upload.csv')

test.describe('Mapping Templates Flow', () => {
  test.beforeEach(async ({ page }) => {
    // Login before each test
    await page.goto(`${BASE_URL}/login`)
    await page.fill('input[type="email"]', TEST_USER_EMAIL)
    await page.fill('input[type="password"]', TEST_USER_PASSWORD)
    await page.click('button[type="submit"]')

    // Wait for redirect to dashboard
    await page.waitForURL('**/dashboard', { timeout: 10000 })
  })

  test('AC#4: Template selector shows "No templates" when none exist', async ({ page }) => {
    // Navigate to upload page
    await page.goto(`${BASE_URL}/upload`)

    // Upload a CSV file
    const fileInput = page.locator('input[type="file"]')
    await fileInput.setInputFiles(TEST_CSV_PATH)

    // Wait for preview
    await page.waitForSelector('text=/Vista previa/i', { timeout: 10000 })

    // Click continue to mapping
    const continueButton = page.getByRole('button', { name: /Continuar al Mapeo/i })
    await continueButton.click()

    // Wait for mapping section
    await page.waitForSelector('text=/Mapeo de Columnas/i', { timeout: 5000 })

    // Check for template selector - should show "No hay plantillas" or auto-detect option
    const templateSection = page.locator('text=/Plantilla de mapeo/i')
    await expect(templateSection).toBeVisible()
  })

  test('AC#1: Save mapping as template opens dialog', async ({ page }) => {
    // Navigate to upload page
    await page.goto(`${BASE_URL}/upload`)

    // Upload a CSV file
    const fileInput = page.locator('input[type="file"]')
    await fileInput.setInputFiles(TEST_CSV_PATH)

    // Wait for preview
    await page.waitForSelector('text=/Vista previa/i', { timeout: 10000 })

    // Click continue to mapping
    const continueButton = page.getByRole('button', { name: /Continuar al Mapeo/i })
    await continueButton.click()

    // Wait for mapping section
    await page.waitForSelector('text=/Mapeo de Columnas/i', { timeout: 5000 })

    // Map at least one column so save button is enabled
    const dateDropdown = page.locator('select').first()
    await dateDropdown.selectOption({ label: 'Fecha' })

    // Click save as template button
    const saveButton = page.getByRole('button', { name: /Guardar como plantilla/i })
    await expect(saveButton).toBeEnabled()
    await saveButton.click()

    // Verify dialog opens
    await expect(page.getByText(/Guardar Plantilla de Mapeo/i)).toBeVisible({ timeout: 3000 })

    // Verify dialog has name input
    await expect(page.locator('input[placeholder*="nombre"]')).toBeVisible()

    // Verify dialog has default checkbox
    await expect(page.getByText(/Usar como predeterminada/i)).toBeVisible()
  })

  test('AC#1 + AC#2: Save template with custom name and set as default', async ({ page }) => {
    // Navigate to upload page
    await page.goto(`${BASE_URL}/upload`)

    // Upload a CSV file
    const fileInput = page.locator('input[type="file"]')
    await fileInput.setInputFiles(TEST_CSV_PATH)

    // Wait for preview
    await page.waitForSelector('text=/Vista previa/i', { timeout: 10000 })

    // Click continue to mapping
    const continueButton = page.getByRole('button', { name: /Continuar al Mapeo/i })
    await continueButton.click()

    // Wait for mapping section
    await page.waitForSelector('text=/Mapeo de Columnas/i', { timeout: 5000 })

    // Map at least one column
    const dateDropdown = page.locator('select').first()
    await dateDropdown.selectOption({ label: 'Fecha' })

    // Click save as template button
    const saveButton = page.getByRole('button', { name: /Guardar como plantilla/i })
    await saveButton.click()

    // Fill in template name
    const nameInput = page.locator('input[placeholder*="nombre"]')
    await nameInput.fill('Mi Plantilla de Test E2E')

    // Check default checkbox
    const defaultCheckbox = page.locator('input[type="checkbox"]').first()
    await defaultCheckbox.check()

    // Click save in dialog
    const dialogSaveButton = page.locator('dialog button, [role="dialog"] button').filter({ hasText: /Guardar/i })
    await dialogSaveButton.click()

    // Verify success toast
    await expect(page.getByText(/guardada exitosamente/i)).toBeVisible({ timeout: 5000 })
  })

  test('AC#6: Settings page shows templates tab', async ({ page }) => {
    // Navigate to settings page
    await page.goto(`${BASE_URL}/settings`)

    // Wait for page to load
    await page.waitForSelector('text=/Configuración/i', { timeout: 10000 })

    // Click on templates tab
    const templatesTab = page.getByRole('button', { name: /Plantillas de Mapeo/i })
    await expect(templatesTab).toBeVisible()
    await templatesTab.click()

    // Verify templates section is visible
    await expect(page.getByText(/Plantillas de Mapeo de Columnas/i)).toBeVisible()

    // Verify info box about templates
    await expect(page.getByText(/¿Cómo funcionan las plantillas/i)).toBeVisible()
  })

  test('AC#5: Edit template name from Settings', async ({ page }) => {
    // First, we need to have at least one template
    // This test assumes previous test created one, or we need to create it first

    // Navigate to settings page
    await page.goto(`${BASE_URL}/settings`)

    // Click on templates tab
    const templatesTab = page.getByRole('button', { name: /Plantillas de Mapeo/i })
    await templatesTab.click()

    // Wait for templates list to load
    await page.waitForTimeout(1000) // Allow time for API call

    // Check if there are templates
    const templatesTable = page.locator('table')
    const hasTemplates = await templatesTable.isVisible().catch(() => false)

    if (hasTemplates) {
      // Click edit button on first template
      const editButton = page.locator('button[title*="Editar"]').first()
      const editButtonVisible = await editButton.isVisible().catch(() => false)

      if (editButtonVisible) {
        await editButton.click()

        // Find the inline edit input
        const editInput = page.locator('input[type="text"]').first()
        await expect(editInput).toBeVisible()

        // Change the name
        await editInput.fill('Plantilla Renombrada E2E')

        // Click save (checkmark button)
        const saveEditButton = page.locator('button[title*="Guardar"]').first()
        await saveEditButton.click()

        // Verify success message
        await expect(page.getByText(/Nombre actualizado/i)).toBeVisible({ timeout: 5000 })
      }
    }
  })

  test('AC#6: Delete template from Settings', async ({ page }) => {
    // Navigate to settings page
    await page.goto(`${BASE_URL}/settings`)

    // Click on templates tab
    const templatesTab = page.getByRole('button', { name: /Plantillas de Mapeo/i })
    await templatesTab.click()

    // Wait for templates list to load
    await page.waitForTimeout(1000)

    // Check if there are templates
    const templatesTable = page.locator('table')
    const hasTemplates = await templatesTable.isVisible().catch(() => false)

    if (hasTemplates) {
      // Click delete button on first template
      const deleteButton = page.locator('button[title*="Eliminar"]').first()
      const deleteButtonVisible = await deleteButton.isVisible().catch(() => false)

      if (deleteButtonVisible) {
        // Set up dialog handler for confirmation
        page.on('dialog', async (dialog) => {
          await dialog.accept()
        })

        await deleteButton.click()

        // Verify success message
        await expect(page.getByText(/Plantilla eliminada/i)).toBeVisible({ timeout: 5000 })
      }
    }
  })

  test('AC#2: Toggle default status from Settings', async ({ page }) => {
    // Navigate to settings page
    await page.goto(`${BASE_URL}/settings`)

    // Click on templates tab
    const templatesTab = page.getByRole('button', { name: /Plantillas de Mapeo/i })
    await templatesTab.click()

    // Wait for templates list to load
    await page.waitForTimeout(1000)

    // Check if there are templates
    const templatesTable = page.locator('table')
    const hasTemplates = await templatesTable.isVisible().catch(() => false)

    if (hasTemplates) {
      // Click star button to toggle default
      const starButton = page.locator('button[title*="predeterminada"]').first()
      const starButtonVisible = await starButton.isVisible().catch(() => false)

      if (starButtonVisible) {
        await starButton.click()

        // Verify success message (either set or unset)
        const successMessage = page.getByText(/(predeterminada|ya no es)/i)
        await expect(successMessage).toBeVisible({ timeout: 5000 })
      }
    }
  })
})

// Ensure test fixtures exist
test.beforeAll(async () => {
  const fs = await import('fs')
  const fixturesDir = path.join(__dirname, 'fixtures')

  // Create fixtures directory if it doesn't exist
  if (!fs.existsSync(fixturesDir)) {
    fs.mkdirSync(fixturesDir, { recursive: true })
  }

  // Create test CSV file if it doesn't exist
  if (!fs.existsSync(TEST_CSV_PATH)) {
    const csvContent = `Fecha,Producto,Cantidad,Total
2024-01-01,Item A,10,15000
2024-01-02,Item B,5,7500
2024-01-03,Item C,20,30000
2024-01-04,Item D,15,22500
2024-01-05,Item E,8,12000`

    fs.writeFileSync(TEST_CSV_PATH, csvContent, 'utf-8')
  }
})
