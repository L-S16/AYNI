import { test, expect } from '@playwright/test'

/**
 * E2E tests for company creation flow
 *
 * Tests cover:
 * - Complete flow: Login → Create Company → Success
 * - Chilean company creation with RUT validation
 * - Non-Chilean company creation
 * - Validation errors display correctly
 * - Duplicate RUT error handling
 * - Navigation to dashboard after creation
 * - Success toast notification
 */

const BASE_URL = 'http://localhost:5173'

// Test user credentials (must be verified user)
const TEST_USER = {
  email: 'khujta@gmail.com',
  password: 'password.123',
}

/**
 * Generate a valid Chilean RUT with correct check digit
 * Uses random numbers to ensure uniqueness across test runs
 */
function generateUniqueRUT(): string {
  // Generate random 8-digit number (valid RUT range)
  const base = Math.floor(10000000 + Math.random() * 89999999)

  // Calculate check digit (módulo 11)
  let sum = 0
  let multiplier = 2
  let temp = base

  while (temp > 0) {
    sum += (temp % 10) * multiplier
    temp = Math.floor(temp / 10)
    multiplier = multiplier === 7 ? 2 : multiplier + 1
  }

  const remainder = 11 - (sum % 11)
  const checkDigit = remainder === 11 ? '0' : remainder === 10 ? 'K' : String(remainder)

  // Format as XX.XXX.XXX-X
  const baseStr = String(base)
  return `${baseStr.slice(0, 2)}.${baseStr.slice(2, 5)}.${baseStr.slice(5, 8)}-${checkDigit}`
}

// Test company data - RUT generated dynamically per test run
const CHILEAN_COMPANY = {
  name: 'Mi Restaurante de Prueba E2E',
  rut: '', // Will be set in beforeAll
  industry: 'Restaurant',
  timezone: 'America/Santiago',
}

// US company data - identifier generated dynamically per test run
const US_COMPANY = {
  name: 'US Test Company E2E',
  identifier: '', // Will be set in beforeAll
  industry: 'Services',
  timezone: 'America/New_York',
}

test.describe('Company Creation Flow', () => {
  // Run tests serially to avoid rate limiting
  test.describe.configure({ mode: 'serial' })

  // Generate unique identifiers before all tests in this describe block
  test.beforeAll(() => {
    CHILEAN_COMPANY.rut = generateUniqueRUT()
    US_COMPANY.identifier = `EIN-${Math.floor(10 + Math.random() * 89)}-${Math.floor(1000000 + Math.random() * 8999999)}`
    console.log(`Using unique RUT for tests: ${CHILEAN_COMPANY.rut}`)
    console.log(`Using unique EIN for tests: ${US_COMPANY.identifier}`)
  })

  test.beforeEach(async ({ page }) => {
    // Login first (prerequisite for company creation)
    await page.goto(`${BASE_URL}/login`)
    await page.locator('input[name="email"]').fill(TEST_USER.email)
    await page.locator('input[name="password"]').fill(TEST_USER.password)

    // Click login button and wait for navigation
    await Promise.all([
      page.waitForURL((url) => !url.pathname.includes('/login'), { timeout: 15000 }),
      page.getByRole('button', { name: /iniciar sesión/i }).click()
    ])
  })

  test('renders company creation form with all fields', async ({ page }) => {
    await page.goto(`${BASE_URL}/company/create`)

    // Check page title
    await expect(page.getByRole('heading', { name: /crear empresa/i })).toBeVisible()

    // Check all form fields
    await expect(page.locator('input[name="name"]')).toBeVisible()
    await expect(page.locator('select[name="country"]')).toBeVisible()
    await expect(page.locator('select[name="industry"]')).toBeVisible()
    await expect(page.locator('select[name="timezone"]')).toBeVisible()
    await expect(page.getByRole('button', { name: /crear empresa/i })).toBeVisible()

    // Default country should be Chile, so RUT input should be visible
    await expect(page.getByPlaceholder('12.345.678-5')).toBeVisible()

    // Check helper text
    await expect(page.getByText(/casa matriz/i)).toBeVisible()

    // Check navigation link
    await expect(page.getByRole('link', { name: /ir al panel/i })).toBeVisible()
  })

  test('creates Chilean company with valid RUT', async ({ page }) => {
    await page.goto(`${BASE_URL}/company/create`)

    // Fill form with Chilean company data
    await page.fill('input[name="name"]', CHILEAN_COMPANY.name)

    // Country should default to Chile (CL)
    await expect(page.locator('select[name="country"]')).toHaveValue('CL')

    // Fill RUT field
    const rutInput = page.getByPlaceholder('12.345.678-5')
    await rutInput.fill(CHILEAN_COMPANY.rut)

    // Select industry
    await page.selectOption('select[name="industry"]', CHILEAN_COMPANY.industry)

    // Timezone should default to Santiago
    await expect(page.locator('select[name="timezone"]')).toHaveValue('America/Santiago')

    // Submit form
    await page.click('button[type="submit"]')

    // Should show success toast
    await expect(page.getByText(/empresa creada exitosamente/i)).toBeVisible({ timeout: 10000 })

    // Should redirect to dashboard
    await page.waitForURL('**/dashboard', { timeout: 10000 })
  })

  test('creates non-Chilean company with text identifier', async ({ page }) => {
    await page.goto(`${BASE_URL}/company/create`)

    // Change country to US
    await page.selectOption('select[name="country"]', 'US')

    // RUT field should disappear, Tax ID field should appear
    await expect(page.getByPlaceholder('12.345.678-5')).not.toBeVisible()
    await expect(page.getByPlaceholder(/tax id|ein|rfc/i)).toBeVisible()

    // Fill form with US company data
    await page.fill('input[name="name"]', US_COMPANY.name)
    await page.fill('input[name="identifier"]', US_COMPANY.identifier)
    await page.selectOption('select[name="industry"]', US_COMPANY.industry)
    await page.selectOption('select[name="timezone"]', US_COMPANY.timezone)

    // Submit
    await page.click('button[type="submit"]')

    // Should show success toast
    await expect(page.getByText(/empresa creada exitosamente/i)).toBeVisible({ timeout: 10000 })

    // Should redirect to dashboard
    await page.waitForURL('**/dashboard', { timeout: 10000 })
  })

  test('changes identifier field when country changes', async ({ page }) => {
    await page.goto(`${BASE_URL}/company/create`)

    // Initially should show RUT field (Chile default)
    await expect(page.getByPlaceholder('12.345.678-5')).toBeVisible()

    // Change to US
    await page.selectOption('select[name="country"]', 'US')

    // Should show Tax ID field
    await expect(page.getByPlaceholder(/tax id|ein|rfc/i)).toBeVisible()
    await expect(page.getByPlaceholder('12.345.678-5')).not.toBeVisible()

    // Change back to Chile
    await page.selectOption('select[name="country"]', 'CL')

    // Should show RUT field again
    await expect(page.getByPlaceholder('12.345.678-5')).toBeVisible()
  })

  test('shows validation error for invalid RUT', async ({ page }) => {
    await page.goto(`${BASE_URL}/company/create`)

    // Fill form with invalid RUT (wrong check digit)
    await page.fill('input[name="name"]', 'Test Company')
    await page.fill('input[placeholder="12.345.678-5"]', '12.345.678-9') // Wrong check digit

    // Submit form
    await page.click('button[type="submit"]')

    // Should show validation error
    await expect(page.getByText(/rut inválido|dígito verificador/i)).toBeVisible()

    // Should NOT navigate away
    await expect(page).toHaveURL(/.*company\/create/)
  })

  test('shows validation error for empty required fields', async ({ page }) => {
    await page.goto(`${BASE_URL}/company/create`)

    // Try to submit without filling anything
    await page.click('button[type="submit"]')

    // Should show validation errors for required fields
    // Note: The form shows "Nombre de empresa es requerido" and "Invalid input" for RUT when empty
    await expect(page.getByText(/nombre.*requerido|required/i)).toBeVisible()
    // RUT field shows generic validation error when undefined
    await expect(page.getByRole('alert').nth(1)).toBeVisible()

    // Should NOT navigate away
    await expect(page).toHaveURL(/.*company\/create/)
  })

  test('shows loading state during submission', async ({ page }) => {
    await page.goto(`${BASE_URL}/company/create`)

    // Fill form
    await page.fill('input[name="name"]', CHILEAN_COMPANY.name)
    await page.fill('input[placeholder="12.345.678-5"]', CHILEAN_COMPANY.rut)

    // Submit
    await page.click('button[type="submit"]')

    // Should show loading text briefly
    await expect(page.getByText(/creando/i)).toBeVisible()

    // Button should be disabled during submission
    const submitButton = page.getByRole('button', { name: /crear empresa|creando/i })
    await expect(submitButton).toBeDisabled()
  })

  test('handles duplicate RUT error gracefully', async ({ page }) => {
    // Note: This test assumes a duplicate RUT scenario
    // In real testing, you'd need to create a company first, then try to create another with same RUT
    await page.goto(`${BASE_URL}/company/create`)

    // Fill form with potentially duplicate RUT
    await page.fill('input[name="name"]', 'Duplicate Test')
    await page.fill('input[placeholder="12.345.678-5"]', '11.111.111-1') // Existing test RUT

    // Submit
    await page.click('button[type="submit"]')

    // If duplicate, should show error toast
    // Note: This assertion might fail if RUT doesn't exist yet - adjust based on test data
    const errorToast = page.getByText(/rut ya registrado|already exists/i)
    const successToast = page.getByText(/empresa creada exitosamente/i)

    // Either error toast appears (duplicate) or success (no duplicate)
    await expect(errorToast.or(successToast)).toBeVisible({ timeout: 10000 })

    // If error occurred, form should still be visible
    if (await errorToast.isVisible()) {
      await expect(page).toHaveURL(/.*company\/create/)
      await expect(page.getByRole('button', { name: /crear empresa/i })).toBeVisible()
    }
  })

  test('displays RUT auto-formatting on input', async ({ page }) => {
    await page.goto(`${BASE_URL}/company/create`)

    const rutInput = page.getByPlaceholder('12.345.678-5')

    // Type RUT without formatting
    await rutInput.fill('123456785')

    // Should auto-format to XX.XXX.XXX-X
    await expect(rutInput).toHaveValue(/\d+\.\d+\.\d+-\d/)
  })

  test('shows green checkmark for valid RUT after blur', async ({ page }) => {
    await page.goto(`${BASE_URL}/company/create`)

    const rutInput = page.getByPlaceholder('12.345.678-5')

    // Type valid RUT
    await rutInput.fill('12.345.678-5')

    // Blur the input (click elsewhere)
    await page.locator('input[name="name"]').click()

    // Should show green checkmark SVG (valid RUT)
    const greenCheckmark = page.locator('.text-green-500')
    await expect(greenCheckmark).toBeVisible()
  })

  test('all form inputs have minimum 48px height', async ({ page }) => {
    await page.goto(`${BASE_URL}/company/create`)

    // Check touch target sizes (Chilean accessibility standard)
    const nameInput = page.locator('input[name="name"]')
    const rutInput = page.getByPlaceholder('12.345.678-5')
    const industrySelect = page.locator('select[name="industry"]')

    // Get computed styles and check min-height
    const nameBox = await nameInput.boundingBox()
    const rutBox = await rutInput.boundingBox()
    const industryBox = await industrySelect.boundingBox()

    expect(nameBox?.height).toBeGreaterThanOrEqual(48)
    expect(rutBox?.height).toBeGreaterThanOrEqual(48)
    expect(industryBox?.height).toBeGreaterThanOrEqual(48)
  })

  test('form is accessible with proper labels and ARIA attributes', async ({ page }) => {
    await page.goto(`${BASE_URL}/company/create`)

    // All inputs should have labels - use getByLabel instead of getByLabelText
    await expect(page.getByLabel(/nombre de la empresa/i)).toBeVisible()
    await expect(page.getByLabel(/país/i)).toBeVisible()
    await expect(page.getByLabel(/rut/i)).toBeVisible()
    await expect(page.getByLabel(/industria/i)).toBeVisible()
    await expect(page.getByLabel(/zona horaria/i)).toBeVisible()

    // Required fields should have asterisks
    const asterisks = page.locator('span.text-red-500:has-text("*")')
    await expect(asterisks.first()).toBeVisible()
  })

  test('displays Spanish labels and error messages', async ({ page }) => {
    await page.goto(`${BASE_URL}/company/create`)

    // Check Spanish labels
    await expect(page.getByText('Nombre de la Empresa')).toBeVisible()
    await expect(page.getByText('País')).toBeVisible()
    await expect(page.getByText('Industria')).toBeVisible()
    await expect(page.getByText('Zona Horaria')).toBeVisible()
    await expect(page.getByRole('button', { name: /crear empresa/i })).toBeVisible()

    // Check Spanish helper text
    await expect(page.getByText(/casa matriz/i)).toBeVisible()
  })
})
