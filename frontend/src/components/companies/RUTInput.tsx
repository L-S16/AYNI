/**
 * RUTInput Component - Chilean RUT input with auto-formatting and validation
 * Formats input to XX.XXX.XXX-X pattern with real-time validation feedback
 */

import { forwardRef, useState, useId } from 'react'
import { formatRUT, validateAndFormatRUT } from '../../utils/rutValidator'

interface RUTInputProps {
  value: string
  onChange: (value: string) => void
  onBlur?: () => void
  error?: string
  disabled?: boolean
}

export const RUTInput = forwardRef<HTMLInputElement, RUTInputProps>(
  ({ value, onChange, onBlur, error, disabled }, ref) => {
    const [isValid, setIsValid] = useState<boolean | null>(null)
    const [displayValue, setDisplayValue] = useState(value || '')
    const inputId = useId()
    const errorId = `${inputId}-error`

    // Auto-format on change (as user types)
    const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
      const input = e.target.value

      // Allow only numbers and K/k (for check digit)
      const cleaned = input.replace(/[^0-9Kk]/g, '')

      // Format if has enough digits (at least 2 for body)
      if (cleaned.length >= 2) {
        const formatted = formatRUT(cleaned)
        setDisplayValue(formatted)
        onChange(formatted)
      } else {
        setDisplayValue(cleaned)
        onChange(cleaned)
      }

      // Reset validation state while typing
      setIsValid(null)
    }

    // Validate on blur (when user leaves the field)
    const handleBlur = () => {
      if (displayValue) {
        const result = validateAndFormatRUT(displayValue)
        setIsValid(result.isValid)

        if (result.isValid) {
          // Apply final formatting if valid
          setDisplayValue(result.formatted)
          onChange(result.formatted)
        }
      } else {
        setIsValid(null)
      }

      onBlur?.()
    }

    return (
      <div className="space-y-1">
        <label
          htmlFor={inputId}
          className="block text-sm font-medium text-gray-700"
        >
          RUT <span className="text-red-500 ml-1">*</span>
        </label>
        <div className="relative">
          <input
            ref={ref}
            id={inputId}
            type="text"
            value={displayValue}
            onChange={handleChange}
            onBlur={handleBlur}
            disabled={disabled}
            placeholder="12.345.678-5"
            className={`
              block w-full px-3 py-3 border rounded-md shadow-sm min-h-[48px] pr-10
              focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-sky-500
              disabled:bg-gray-100 disabled:cursor-not-allowed
              sm:text-sm
              ${
                error
                  ? 'border-red-300 text-red-900 placeholder-red-300 focus:ring-red-500 focus:border-red-500'
                  : isValid
                  ? 'border-green-300 focus:border-green-500 focus:ring-green-500'
                  : 'border-gray-300'
              }
            `}
            aria-invalid={!!error}
            aria-describedby={error ? errorId : undefined}
          />
          {isValid === true && !error && (
            <div className="absolute inset-y-0 right-0 pr-3 flex items-center pointer-events-none">
              <svg
                className="h-5 w-5 text-green-500"
                fill="currentColor"
                viewBox="0 0 20 20"
                aria-hidden="true"
              >
                <path
                  fillRule="evenodd"
                  d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
                  clipRule="evenodd"
                />
              </svg>
            </div>
          )}
        </div>
        {error && (
          <p
            id={errorId}
            className="text-sm text-red-600"
            role="alert"
          >
            {error}
          </p>
        )}
      </div>
    )
  }
)

RUTInput.displayName = 'RUTInput'
