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
  email: 'test@example.com',
  password: 'Password123!',
}

const BASE_URL = 'http://localhost:5173'

test.describe('Login Flow', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto(`${BASE_URL}/login`)
  })

  test('renders login form with all elements', async ({ page }) => {
    // Check all required form elements are present
    await expect(page.getByLabel(/email|correo/i)).toBeVisible()
    await expect(page.getByLabel(/password|contraseña/i)).toBeVisible()
    await expect(page.getByRole('button', { name: /sign in|iniciar sesión/i })).toBeVisible()
    await expect(page.getByRole('button', { name: /google/i })).toBeVisible()

    // Check navigation links
    await expect(page.getByText(/don't have an account|¿no tienes cuenta/i)).toBeVisible()
    await expect(page.getByText(/forgot password|olvidaste tu contraseña/i)).toBeVisible()
  })

  test('shows validation error for invalid email', async ({ page }) => {
    const emailInput = page.getByLabel(/email|correo/i)
    const passwordInput = page.getByLabel(/password|contraseña/i)

    // Type invalid email
    await emailInput.fill('invalid-email')
    await passwordInput.click() // Blur email input

    // Expect validation error
    await expect(page.getByText(/invalid email|formato de correo inválido/i)).toBeVisible()
  })

  test('shows validation error for short password', async ({ page }) => {
    const emailInput = page.getByLabel(/email|correo/i)
    const passwordInput = page.getByLabel(/password|contraseña/i)

    // Type valid email, short password
    await emailInput.fill('test@example.com')
    await passwordInput.fill('short')
    await emailInput.click() // Blur password input

    // Expect validation error
    await expect(page.getByText(/password must be at least 8|contraseña debe tener al menos 8/i)).toBeVisible()
  })

  test('toggles password visibility', async ({ page }) => {
    const passwordInput = page.getByLabel(/password|contraseña/i)
    const toggleButton = page.getByRole('button', { name: /show password|mostrar contraseña/i })

    // Initially type=password
    await expect(passwordInput).toHaveAttribute('type', 'password')

    // Click toggle button
    await toggleButton.click()

    // Now type=text
    await expect(passwordInput).toHaveAttribute('type', 'text')

    // Click again to hide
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
    const emailInput = page.getByLabel(/email|correo/i)
    const passwordInput = page.getByLabel(/password|contraseña/i)
    const submitButton = page.getByRole('button', { name: /sign in|iniciar sesión/i })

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
    const googleButton = page.getByRole('button', { name: /continue with google|continuar con google/i })
    await expect(googleButton).toBeVisible()
  })

  // Note: Actual OAuth test requires backend integration
  test.skip('redirects to Google OAuth on button click', async ({ page }) => {
    const googleButton = page.getByRole('button', { name: /continue with google|continuar con google/i })
    await googleButton.click()

    // Expect redirect to Google OAuth
    await expect(page).toHaveURL(/accounts\.google\.com/)
  })
})
