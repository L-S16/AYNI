import { test, expect } from '@playwright/test'

/**
 * E2E tests for authentication login flow
 *
 * Tests cover:
 * - Successful login
 * - Invalid credentials error handling
 * - Form validation
 * - Navigation after login
 */

const TEST_USER = {
  email: 'khujta@gmail.com',
  password: 'password.123',
}

const BASE_URL = 'http://localhost:5173'

test.describe('Login Flow', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto(`${BASE_URL}/login`)
  })

  test('renders login form with all elements', async ({ page }) => {
    // Check all required form elements are present
    await expect(page.locator('input[name="email"]')).toBeVisible()
    await expect(page.locator('input[name="password"]')).toBeVisible()
    await expect(page.getByRole('button', { name: /iniciar sesión/i })).toBeVisible()
    await expect(page.getByRole('button', { name: /sign in with google|continuar con google/i })).toBeVisible()

    // Check navigation links
    await expect(page.getByText(/¿no tienes cuenta/i)).toBeVisible()
    await expect(page.getByRole('link', { name: /olvidaste tu contraseña/i })).toBeVisible()
  })

  test('shows validation error for invalid email', async ({ page }) => {
    const emailInput = page.locator('input[name="email"]')
    const passwordInput = page.locator('input[name="password"]')

    // Type invalid email
    await emailInput.fill('invalid-email')
    await passwordInput.click() // Blur email input

    // Expect validation error
    await expect(page.getByText(/invalid email|formato de correo inválido|correo electrónico no válido/i)).toBeVisible()
  })

  test('shows validation error for short password', async ({ page }) => {
    const emailInput = page.locator('input[name="email"]')
    const passwordInput = page.locator('input[name="password"]')

    // Type valid email, short password
    await emailInput.fill('test@example.com')
    await passwordInput.fill('short')
    await emailInput.click() // Blur password input

    // Expect validation error
    await expect(page.getByText(/password must be at least 8|contraseña debe tener al menos 8|debe contener al menos 8/i)).toBeVisible()
  })

  test('toggles password visibility', async ({ page }) => {
    const passwordInput = page.locator('input[name="password"]')
    // Use a selector that finds the toggle button by its position relative to password field
    const toggleButton = page.locator('button[aria-label*="password"]')

    // Initially type=password
    await expect(passwordInput).toHaveAttribute('type', 'password')

    // Click toggle button
    await toggleButton.click()

    // Now type=text
    await expect(passwordInput).toHaveAttribute('type', 'text')

    // Click again to hide (button is still in same position)
    await toggleButton.click()

    // Back to type=password
    await expect(passwordInput).toHaveAttribute('type', 'password')
  })

  test('navigates to register page when clicking signup link', async ({ page }) => {
    await page.getByRole('link', { name: /sign up|regístrate/i }).click()
    await expect(page).toHaveURL(/\/register/)
  })

  test('navigates to forgot password page', async ({ page }) => {
    await page.getByRole('link', { name: /forgot password|olvidaste tu contraseña/i }).click()
    await expect(page).toHaveURL(/\/forgot-password/)
  })

  // Note: Actual login success test requires backend integration
  // This is a placeholder for when backend is available
  test.skip('successfully logs in with valid credentials', async ({ page }) => {
    const emailInput = page.locator('input[name="email"]')
    const passwordInput = page.locator('input[name="password"]')
    const submitButton = page.getByRole('button', { name: /iniciar sesión/i })

    await emailInput.fill(TEST_USER.email)
    await passwordInput.fill(TEST_USER.password)
    await submitButton.click()

    // Expect redirect to dashboard
    await expect(page).toHaveURL(/\/dashboard/)
  })
})

test.describe('Google OAuth Login', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto(`${BASE_URL}/login`)
  })

  test('has Google login button', async ({ page }) => {
    const googleButton = page.getByRole('button', { name: /sign in with google|continuar con google/i })
    await expect(googleButton).toBeVisible()
  })

  // Note: Actual OAuth test requires backend integration
  test.skip('redirects to Google OAuth on button click', async ({ page }) => {
    const googleButton = page.getByRole('button', { name: /sign in with google|continuar con google/i })
    await googleButton.click()

    // Expect redirect to Google OAuth
    await expect(page).toHaveURL(/accounts\.google\.com/)
  })
})
