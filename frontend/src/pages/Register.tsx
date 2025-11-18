/**
 * Registration page component with React Hook Form, Zod validation, and i18n
 */

import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { useNavigate, Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { useAuth } from '../hooks/useAuth'
import { registerSchema, type RegisterFormData } from '../utils/validation'
import { showSuccess, showError } from '../utils/toast'
import { AuthLayout } from '../components/auth/AuthLayout'
import { FormInput } from '../components/auth/FormInput'
import { PasswordInput } from '../components/auth/PasswordInput'
import { GoogleOAuthButton } from '../components/auth/GoogleOAuthButton'
import { Button } from '../components/common/Button'

export default function Register() {
  const { t } = useTranslation()
  const { register: registerUser, loginWithGoogle, clearError } = useAuth()
  const navigate = useNavigate()

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors, isSubmitting },
  } = useForm<RegisterFormData>({
    resolver: zodResolver(registerSchema),
    mode: 'onBlur',
  })

  const password = watch('password', '')

  const onSubmit = async (data: RegisterFormData) => {
    clearError()

    try {
      await registerUser({
        email: data.email,
        password: data.password,
        full_name: data.full_name,
      })

      showSuccess(t('auth.register.success'))
      // Redirect to email verification page
      navigate('/email-verification', { state: { email: data.email } })
    } catch (err: unknown) {
      const error = err as { response?: { data?: { detail?: string }; status?: number }; message?: string }
      const errorMessage = error?.response?.data?.detail ||
                          error?.message ||
                          t('auth.register.errors.emailExists')

      if (error?.response?.status === 409 || error?.response?.status === 400) {
        showError(t('auth.register.errors.emailExists'))
      } else {
        showError(errorMessage)
      }

      console.error('Registration error:', err)
    }
  }

  const handleGoogleRegister = async () => {
    clearError()
    try {
      await loginWithGoogle()
      // Will redirect to Google authorization page
    } catch (err: unknown) {
      showError(t('auth.login.errors.networkError'))
      console.error('Google registration error:', err)
    }
  }

  return (
    <AuthLayout
      title={t('auth.register.title')}
      subtitle={
        <>
          {t('auth.register.haveAccount')}{' '}
          <Link
            to="/login"
            className="font-medium text-sky-500 hover:text-sky-500"
          >
            {t('auth.register.signIn')}
          </Link>
        </>
      }
    >
      <form className="space-y-6" onSubmit={handleSubmit(onSubmit)} noValidate>
        {/* Full Name Input */}
        <FormInput
          {...register('full_name')}
          type="text"
          label={t('auth.register.fullName')}
          autoComplete="name"
          error={errors.full_name?.message}
          placeholder={t('auth.register.fullName')}
          required
        />

        {/* Email Input */}
        <FormInput
          {...register('email')}
          type="email"
          label={t('auth.register.email')}
          autoComplete="email"
          error={errors.email?.message}
          placeholder={t('auth.register.email')}
          required
        />

        {/* Password Input with Strength Indicator */}
        <PasswordInput
          {...register('password')}
          label={t('auth.register.password')}
          autoComplete="new-password"
          error={errors.password?.message}
          placeholder={t('auth.register.password')}
          showStrengthIndicator
          value={password}
          required
        />

        {/* Confirm Password Input */}
        <PasswordInput
          {...register('confirmPassword')}
          label={t('auth.register.confirmPassword')}
          autoComplete="new-password"
          error={errors.confirmPassword?.message}
          placeholder={t('auth.register.confirmPassword')}
          required
        />

        {/* Submit Button */}
        <Button
          type="submit"
          variant="primary"
          size="lg"
          fullWidth
          loading={isSubmitting}
        >
          {t('auth.register.registerButton')}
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
          <GoogleOAuthButton onClick={handleGoogleRegister}>
            {t('auth.register.signUpWithGoogle')}
          </GoogleOAuthButton>
        </div>
      </div>
    </AuthLayout>
  )
}
