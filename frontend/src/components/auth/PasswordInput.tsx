/**
 * Password input component with show/hide toggle and strength indicator
 */

import { type FC, useState, forwardRef } from 'react'
import { FormInput } from './FormInput'
import { calculatePasswordStrength } from '../../utils/validation'

interface PasswordInputProps extends Omit<React.InputHTMLAttributes<HTMLInputElement>, 'type'> {
  label?: string
  error?: string
  showStrengthIndicator?: boolean
}

export const PasswordInput = forwardRef<HTMLInputElement, PasswordInputProps>(
  ({ label, error, showStrengthIndicator = false, value, ...props }, ref) => {
    const [showPassword, setShowPassword] = useState(false)
    const passwordValue = typeof value === 'string' ? value : ''
    const strength = showStrengthIndicator && passwordValue ? calculatePasswordStrength(passwordValue) : null

    const strengthColors = {
      weak: 'bg-red-500',
      medium: 'bg-yellow-500',
      strong: 'bg-green-500',
    }

    const strengthLabels = {
      weak: 'Weak',
      medium: 'Medium',
      strong: 'Strong',
    }

    return (
      <div className="space-y-2">
        <div className="relative">
          <FormInput
            ref={ref}
            type={showPassword ? 'text' : 'password'}
            label={label}
            error={error}
            value={value}
            {...props}
          />
          <button
            type="button"
            onClick={() => setShowPassword(!showPassword)}
            className="absolute right-3 top-9 text-gray-400 hover:text-gray-600 focus:outline-none"
            aria-label={showPassword ? 'Hide password' : 'Show password'}
            tabIndex={-1}
          >
            {showPassword ? (
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13.875 18.825A10.05 10.05 0 0112 19c-4.478 0-8.268-2.943-9.543-7a9.97 9.97 0 011.563-3.029m5.858.908a3 3 0 114.243 4.243M9.878 9.878l4.242 4.242M9.88 9.88l-3.29-3.29m7.532 7.532l3.29 3.29M3 3l3.59 3.59m0 0A9.953 9.953 0 0112 5c4.478 0 8.268 2.943 9.543 7a10.025 10.025 0 01-4.132 5.411m0 0L21 21" />
              </svg>
            ) : (
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
              </svg>
            )}
          </button>
        </div>

        {showStrengthIndicator && passwordValue && strength && (
          <div className="space-y-1">
            <div className="flex gap-1">
              <div className={`h-1 flex-1 rounded ${strength === 'weak' || strength === 'medium' || strength === 'strong' ? strengthColors.weak : 'bg-gray-200'}`} />
              <div className={`h-1 flex-1 rounded ${strength === 'medium' || strength === 'strong' ? strengthColors.medium : 'bg-gray-200'}`} />
              <div className={`h-1 flex-1 rounded ${strength === 'strong' ? strengthColors.strong : 'bg-gray-200'}`} />
            </div>
            <p className="text-xs text-gray-600">
              Password strength: <span className={`font-medium ${
                strength === 'weak' ? 'text-red-600' :
                strength === 'medium' ? 'text-yellow-600' :
                'text-green-600'
              }`}>
                {strengthLabels[strength]}
              </span>
            </p>
          </div>
        )}
      </div>
    )
  }
)

PasswordInput.displayName = 'PasswordInput'
