/**
 * Login page component with React Hook Form, Zod validation, and i18n
 * Story 5.8: Dashboard Performance Optimization (Task 6)
 * - AC#7: Cache warmup on login (prefetch dashboard data)
 */

import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { useNavigate, Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { useAuth } from '../hooks/useAuth'
import { useDashboardPrefetch } from '../hooks/useDashboardPrefetch'
import { useCompanyStore } from '../store/companyStore'
import { loginSchema, type LoginFormData } from '../utils/validation'
import { showSuccess, showError } from '../utils/toast'
import { AuthLayout } from '../components/auth/AuthLayout'
import { FormInput } from '../components/auth/FormInput'
import { PasswordInput } from '../components/auth/PasswordInput'
import { GoogleOAuthButton } from '../components/auth/GoogleOAuthButton'
import { Button } from '../components/common/Button'

export default function Login() {
  const { t } = useTranslation()
  const { login, loginWithGoogle, clearError } = useAuth()
  const navigate = useNavigate()
  const { prefetchDashboard } = useDashboardPrefetch()
  const { selectedCompanyId } = useCompanyStore()

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormData>({
    resolver: zodResolver(loginSchema),
    mode: 'onBlur', // Validate on blur for better UX
  })

  const onSubmit = async (data: LoginFormData) => {
    clearError()

    try {
      await login(data.email, data.password)
      showSuccess(t('auth.login.success'))

      // Story 5.8 AC#7: Cache warmup on login (non-blocking)
      // Prefetch dashboard data for first visit to be instant
      if (selectedCompanyId) {
        prefetchDashboard(selectedCompanyId)
      }

      // Redirect to dashboard on successful login
      navigate('/dashboard')
    } catch (err: unknown) {
      // Extract error message from API response
      const error = err as { response?: { data?: { detail?: string }; status?: number }; message?: string }
      const errorMessage = error?.response?.data?.detail ||
                          error?.message ||
                          t('auth.login.errors.networkError')

      // Show specific error messages based on status code
      if (error?.response?.status === 401) {
        showError(t('auth.login.errors.invalidCredentials'))
      } else if (error?.response?.status === 403) {
        showError(t('auth.login.errors.accountNotVerified'))
      } else {
        showError(errorMessage)
      }

      console.error('Login error:', err)
    }
  }

  const handleGoogleLogin = async () => {
    clearError()
    try {
      await loginWithGoogle()
      // Will redirect to Google authorization page
    } catch (err: unknown) {
      showError(t('auth.login.errors.networkError'))
      console.error('Google login error:', err)
    }
  }

  return (
    <AuthLayout
      title={t('auth.login.title')}
      subtitle={
        <>
          {t('auth.login.noAccount')}{' '}
          <Link
            to="/register"
            className="font-medium text-sky-500 hover:text-sky-500"
          >
            {t('auth.login.signUp')}
          </Link>
        </>
      }
    >
      <form className="space-y-6" onSubmit={handleSubmit(onSubmit)} noValidate>
        {/* Email Input */}
        <FormInput
          {...register('email')}
          type="email"
          label={t('auth.login.email')}
          autoComplete="email"
          error={errors.email?.message}
          placeholder={t('auth.login.email')}
        />

        {/* Password Input */}
        <PasswordInput
          {...register('password')}
          label={t('auth.login.password')}
          autoComplete="current-password"
          error={errors.password?.message}
          placeholder={t('auth.login.password')}
        />

        {/* Forgot Password Link */}
        <div className="flex items-center justify-end">
          <Link
            to="/forgot-password"
            className="text-sm font-medium text-sky-500 hover:text-sky-500"
          >
            {t('auth.login.forgotPassword')}
          </Link>
        </div>

        {/* Submit Button */}
        <Button
          type="submit"
          variant="primary"
          size="lg"
          fullWidth
          loading={isSubmitting}
        >
          {t('auth.login.loginButton')}
        </Button>
      </form>

      {/* Divider */}
      <div className="mt-6">
        <div className="relative">
          <div className="absolute inset-0 flex items-center">
            <div className="w-full border-t border-gray-300" />
          </div>
          <div className="relative flex justify-center text-sm">
            <span className="px-2 bg-white text-gray-500">Or continue with</span>
          </div>
        </div>

        {/* Google OAuth Button */}
        <div className="mt-6">
          <GoogleOAuthButton onClick={handleGoogleLogin}>
            {t('auth.login.signInWithGoogle')}
          </GoogleOAuthButton>
        </div>
      </div>
    </AuthLayout>
  )
}
