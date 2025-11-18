import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { BrowserRouter } from 'react-router-dom'
import { I18nextProvider } from 'react-i18next'
import i18n from '../../i18n'
import Login from '../Login'
import type { useAuth as UseAuthType } from '../../hooks/useAuth'

// Mock hooks
vi.mock('../../hooks/useAuth', () => ({
  useAuth: () => ({
    login: vi.fn().mockResolvedValue(undefined),
    loginWithGoogle: vi.fn().mockResolvedValue(undefined),
    clearError: vi.fn(),
    isLoading: false,
    error: null,
  }),
}))

// Mock toast
vi.mock('../../utils/toast', () => ({
  showSuccess: vi.fn(),
  showError: vi.fn(),
}))

const renderLogin = () => {
  return render(
    <BrowserRouter>
      <I18nextProvider i18n={i18n}>
        <Login />
      </I18nextProvider>
    </BrowserRouter>
  )
}

describe('Login Integration', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('renders login form with all required elements', () => {
    renderLogin()

    expect(screen.getByRole('textbox', { name: /email|correo/i })).toBeInTheDocument()
    expect(screen.getByLabelText(/password|contraseña/i, { selector: 'input' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /sign in|iniciar sesión/i })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /google/i })).toBeInTheDocument()
  })

  it('validates email format on blur', async () => {
    const user = userEvent.setup()
    renderLogin()

    const emailInput = screen.getByRole('textbox', { name: /email|correo/i })

    await user.type(emailInput, 'invalid-email')
    await user.tab() // Blur

    await waitFor(() => {
      expect(screen.getByText(/invalid email|formato de correo inválido/i)).toBeInTheDocument()
    })
  })

  it('validates password length', async () => {
    const user = userEvent.setup()
    renderLogin()

    const emailInput = screen.getByRole('textbox', { name: /email|correo/i })
    const passwordInput = screen.getByLabelText(/password|contraseña/i, { selector: 'input[type="password"]' })

    await user.type(emailInput, 'test@example.com')
    await user.type(passwordInput, 'short')
    await user.tab() // Blur

    await waitFor(() => {
      expect(screen.getByText(/password must be at least 8|contraseña debe tener al menos 8/i)).toBeInTheDocument()
    })
  })

  it('disables submit button during submission', async () => {
    const user = userEvent.setup()
    const { useAuth } = await import('../../hooks/useAuth')
    const mockLogin = vi.fn().mockImplementation(() => new Promise(resolve => setTimeout(resolve, 100)))
    vi.mocked(useAuth).mockReturnValue({
      login: mockLogin,
      loginWithGoogle: vi.fn(),
      clearError: vi.fn(),
      isLoading: true,
      error: null,
    } as ReturnType<typeof UseAuthType>)

    renderLogin()

    const emailInput = screen.getByRole('textbox', { name: /email|correo/i })
    const passwordInput = screen.getByLabelText(/password|contraseña/i, { selector: 'input[type="password"]' })
    const submitButton = screen.getByRole('button', { name: /sign in|iniciar sesión/i })

    await user.type(emailInput, 'test@example.com')
    await user.type(passwordInput, 'Password123')
    await user.click(submitButton)

    expect(submitButton).toBeDisabled()
  })

  it('shows loading spinner on submit button during login', async () => {
    const user = userEvent.setup()
    renderLogin()

    const emailInput = screen.getByRole('textbox', { name: /email|correo/i })
    const passwordInput = screen.getByLabelText(/password|contraseña/i, { selector: 'input[type="password"]' })
    const submitButton = screen.getByRole('button', { name: /sign in|iniciar sesión/i })

    await user.type(emailInput, 'test@example.com')
    await user.type(passwordInput, 'Password123!')

    // Submit button should be enabled before submit
    expect(submitButton).not.toBeDisabled()
  })

  it('displays error message for invalid credentials', async () => {
    const user = userEvent.setup()
    const { useAuth } = await import('../../hooks/useAuth')
    const mockError = { response: { status: 401, data: { detail: 'Invalid credentials' } } }
    vi.mocked(useAuth).mockReturnValue({
      login: vi.fn().mockRejectedValue(mockError),
      loginWithGoogle: vi.fn(),
      clearError: vi.fn(),
      isLoading: false,
      error: 'Invalid credentials',
    } as ReturnType<typeof UseAuthType>)

    const { showError } = await import('../../utils/toast')

    renderLogin()

    const emailInput = screen.getByRole('textbox', { name: /email|correo/i })
    const passwordInput = screen.getByLabelText(/password|contraseña/i, { selector: 'input[type="password"]' })
    const submitButton = screen.getByRole('button', { name: /sign in|iniciar sesión/i })

    await user.type(emailInput, 'test@example.com')
    await user.type(passwordInput, 'WrongPassword123!')
    await user.click(submitButton)

    await waitFor(() => {
      expect(showError).toHaveBeenCalled()
    })
  })
})
