/**
 * E2E tests for Data & Privacy page (Story 3.7)
 *
 * Tests:
 * - AC#1: Data retention policy display
 * - AC#2: Visual timeline display
 * - AC#3: Company data export (UI only - not triggering actual download)
 * - AC#4: Company deletion modal flow (UI only - not performing actual deletion)
 * - AC#5: Privacy compliance links
 */

import { test, expect } from '@playwright/test'

const TEST_USER_EMAIL = 'khujta@gmail.com'
const TEST_USER_PASSWORD = 'password.123'

test.describe('Data & Privacy Page', () => {
  test.beforeEach(async ({ page }) => {
    // Login
    await page.goto('/login')
    await page.fill('input[type="email"]', TEST_USER_EMAIL)
    await page.fill('input[type="password"]', TEST_USER_PASSWORD)
    await page.click('button[type="submit"]')

    // Wait for dashboard to load
    await page.waitForURL('/dashboard')

    // Wait for dashboard data to load (indicated by company name or any dashboard element)
    await page.waitForSelector('text=Test Company', { timeout: 10000 })

    // Navigate to Settings
    await page.goto('/settings')
    await page.waitForLoadState('networkidle')

    // Click on "Datos y Privacidad" tab
    await page.click('button:has-text("Datos y Privacidad")')
    await page.waitForTimeout(500)
  })

  test('AC#1: Data retention policy is displayed', async ({ page }) => {
    // Check for data retention policy section
    await expect(page.locator('h3:has-text("Política de Retención de Datos")')).toBeVisible()

    // Check for 15-day retention mention (use first() to avoid strict mode violation)
    await expect(page.locator('text=15 días').first()).toBeVisible()

    // Check for CSV retention bullet point
    await expect(page.locator('text=Archivos CSV cargados')).toBeVisible()

    // Check for backup retention mention
    await expect(page.locator('text=Copias de seguridad')).toBeVisible()
    await expect(page.locator('text=30 días')).toBeVisible()
  })

  test('AC#2: Visual timeline is displayed', async ({ page }) => {
    // Check for timeline section
    await expect(page.locator('h3:has-text("¿Cómo Procesamos Tus Datos?")')).toBeVisible()

    // Check for all 4 timeline steps (use first() to avoid strict mode violations)
    await expect(page.locator('text=Carga de CSV').first()).toBeVisible()
    await expect(page.locator('text=Procesamiento y Almacenamiento').first()).toBeVisible()
    await expect(page.locator('text=Generación de Analíticas').first()).toBeVisible()
    await expect(page.locator('text=Eliminación Automática').first()).toBeVisible()

    // Check for step icons (emojis)
    await expect(page.locator('text=📁')).toBeVisible()
    await expect(page.locator('text=🔄')).toBeVisible()
    await expect(page.locator('text=📊')).toBeVisible()
    await expect(page.locator('text=🗑️').first()).toBeVisible()
  })

  test('AC#3: Export button is displayed and clickable', async ({ page }) => {
    // Check for export section
    await expect(page.locator('h3:has-text("Exportar Tus Datos")')).toBeVisible()

    // Check for export description
    await expect(page.locator('text=Descarga una Copia de Tus Datos')).toBeVisible()

    // Check for export button
    const exportButton = page.locator('button:has-text("Exportar Mis Datos")')
    await expect(exportButton).toBeVisible()
    await expect(exportButton).toBeEnabled()

    // Check for listed export contents
    await expect(page.locator('text=Información general de la empresa')).toBeVisible()
    await expect(page.locator('text=Ubicaciones registradas')).toBeVisible()
    await expect(page.locator('text=Transacciones procesadas')).toBeVisible()
    await expect(page.locator('text=Métricas y agregados generados')).toBeVisible()
  })

  test('AC#4: Delete company modal opens with 3-step flow', async ({ page }) => {
    // Check for delete section
    await expect(page.locator('h3:has-text("Eliminar Empresa")')).toBeVisible()

    // Check for danger zone warning
    await expect(page.locator('text=Zona de Peligro')).toBeVisible()
    await expect(page.locator('text=no hay vuelta atrás')).toBeVisible()

    // Click delete button
    const deleteButton = page.locator('button:has-text("Eliminar Esta Empresa")')
    await expect(deleteButton).toBeVisible()
    await deleteButton.click()

    // Wait for modal to appear
    await page.waitForTimeout(300)

    // Step 1: Warning
    await expect(page.locator('h2:has-text("Eliminar Empresa")')).toBeVisible()
    await expect(page.locator('text=Esta acción es irreversible')).toBeVisible()

    // Check for progress indicator (3 bars)
    const progressBars = page.locator('.h-1.rounded')
    await expect(progressBars).toHaveCount(3)

    // Click "Continuar" to go to step 2
    await page.click('button:has-text("Continuar")')
    await page.waitForTimeout(300)

    // Step 2: Name confirmation
    await expect(page.locator('text=escribe el nombre exacto de la empresa')).toBeVisible()
    const nameInput = page.locator('input[type="text"]').last()
    await expect(nameInput).toBeVisible()

    // Close modal
    await page.click('button:has-text("✕")')
    await page.waitForTimeout(300)

    // Verify modal is closed
    await expect(page.locator('h2:has-text("Eliminar Empresa")')).not.toBeVisible()
  })

  test('AC#5: Privacy compliance links are displayed', async ({ page }) => {
    // Check for legal compliance section
    await expect(page.locator('h3:has-text("Cumplimiento Legal y Privacidad")')).toBeVisible()

    // Check for Chilean Law mention (use first() to avoid strict mode violations)
    await expect(page.locator('text=Ley de Protección de Datos Personales de Chile').first()).toBeVisible()
    await expect(page.locator('text=Ley 19.628').first()).toBeVisible()

    // Check for user rights section (use first() to avoid strict mode violations)
    await expect(page.locator('text=Tus Derechos').first()).toBeVisible()
    await expect(page.locator('text=Derecho de Acceso')).toBeVisible()
    await expect(page.locator('text=Derecho de Rectificación')).toBeVisible()
    await expect(page.locator('text=Derecho de Cancelación')).toBeVisible()
    await expect(page.locator('text=Derecho de Oposición')).toBeVisible()

    // Check for law link
    const lawLink = page.locator('a[href*="bcn.cl"]')
    await expect(lawLink).toBeVisible()
    await expect(lawLink).toHaveAttribute('target', '_blank')

    // Check for privacy policy link
    await expect(page.locator('a[href="/privacy-policy"]')).toBeVisible()

    // Check for terms of service link
    await expect(page.locator('a[href="/terms-of-service"]')).toBeVisible()

    // Check for contact section
    await expect(page.locator('text=¿Necesitas Ejercer Tus Derechos?')).toBeVisible()
    await expect(page.locator('a[href="mailto:privacy@ayni.cl"]')).toBeVisible()
  })

  test('Full page smoke test - all sections visible', async ({ page }) => {
    // Verify all major sections are present (using h3 for headings to be more specific)
    await expect(page.locator('h3:has-text("Política de Retención de Datos")')).toBeVisible()
    await expect(page.locator('h3:has-text("¿Cómo Procesamos Tus Datos?")')).toBeVisible()
    await expect(page.locator('h3:has-text("Cumplimiento Legal y Privacidad")')).toBeVisible()
    await expect(page.locator('h3:has-text("Exportar Tus Datos")')).toBeVisible()
    await expect(page.locator('h3:has-text("Eliminar Empresa")')).toBeVisible()
    await expect(page.locator('h4:has-text("¿Necesitas Ejercer Tus Derechos?")')).toBeVisible()

    // Verify no console errors
    const consoleLogs: string[] = []
    page.on('console', (msg) => {
      if (msg.type() === 'error') {
        consoleLogs.push(msg.text())
      }
    })

    // Scroll through the page to ensure all lazy-loaded content renders
    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight))
    await page.waitForTimeout(500)

    // Check no critical errors
    expect(consoleLogs.filter(log => !log.includes('Download'))).toHaveLength(0)
  })
})
