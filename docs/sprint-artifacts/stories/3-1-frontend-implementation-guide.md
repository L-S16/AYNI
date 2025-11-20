# Story 3.1: Frontend Implementation Guide

**Status**: Backend Complete, Frontend Utilities Complete, React Components Pending

## Completed Work

### ✅ Backend (Tasks 1-6, 10)
- Company creation endpoint: `POST /api/v1/companies`
- Company retrieval endpoint: `GET /api/v1/companies/me`
- 8 comprehensive API tests
- RLS integration

### ✅ Frontend Utilities (Tasks 8-9)
- RUT validation utilities: `frontend/src/utils/rutValidator.ts`
- Zod validation schema: `companyCreateSchema` in `frontend/src/utils/validation.ts`
- API client: `frontend/src/api/companies.ts`

## Remaining Implementation (Tasks 7, 11, 12)

---

## Task 7: React Components

### 1. RUTInput Component (`frontend/src/components/companies/RUTInput.tsx`)

**Purpose**: Specialized input for Chilean RUT with auto-formatting and validation

**Key Features**:
- Auto-formats as user types (XX.XXX.XXX-X)
- Real-time validation with visual feedback
- Spanish error messages
- Green checkmark for valid RUT

**Implementation Pattern** (based on existing `PasswordInput.tsx`):

```tsx
import { forwardRef, useState, useEffect } from 'react'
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
    const [displayValue, setDisplayValue] = useState(value)

    // Auto-format on change
    const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
      const input = e.target.value
      const cleaned = input.replace(/[^0-9Kk]/g, '')

      // Format if has enough digits
      if (cleaned.length >= 2) {
        const formatted = formatRUT(cleaned)
        setDisplayValue(formatted)
        onChange(formatted)
      } else {
        setDisplayValue(cleaned)
        onChange(cleaned)
      }
    }

    // Validate on blur
    const handleBlur = () => {
      if (displayValue) {
        const result = validateAndFormatRUT(displayValue)
        setIsValid(result.isValid)
        if (result.isValid) {
          setDisplayValue(result.formatted)
          onChange(result.formatted)
        }
      }
      onBlur?.()
    }

    return (
      <div className="space-y-1">
        <label className="block text-sm font-medium text-gray-700">
          RUT *
        </label>
        <div className="relative">
          <input
            ref={ref}
            type="text"
            value={displayValue}
            onChange={handleChange}
            onBlur={handleBlur}
            disabled={disabled}
            placeholder="12.345.678-5"
            className={`block w-full rounded-md shadow-sm pr-10 ${
              error
                ? 'border-red-300 focus:border-red-500 focus:ring-red-500'
                : isValid
                ? 'border-green-300 focus:border-green-500 focus:ring-green-500'
                : 'border-gray-300 focus:border-sky-500 focus:ring-sky-500'
            }`}
          />
          {isValid === true && (
            <div className="absolute inset-y-0 right-0 pr-3 flex items-center">
              <svg className="h-5 w-5 text-green-500" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
              </svg>
            </div>
          )}
        </div>
        {error && (
          <p className="text-sm text-red-600">{error}</p>
        )}
      </div>
    )
  }
)

RUTInput.displayName = 'RUTInput'
```

---

### 2. CompanyCreate Page (`frontend/src/pages/CompanyCreate.tsx`)

**Purpose**: Main company creation form page

**Key Features**:
- Country selector (Chile/Other)
- Conditional identifier field (RUT for Chile, text for others)
- Industry dropdown
- Timezone selector
- Form validation with react-hook-form + zod
- Success redirect to dashboard

**Implementation Pattern** (based on existing `Register.tsx`):

```tsx
import { useForm, Controller } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { useNavigate } from 'react-router-dom'
import { useState } from 'react'
import { companyCreateSchema, type CompanyCreateFormData } from '../utils/validation'
import { createCompany } from '../api/companies'
import { showSuccess, showError } from '../utils/toast'
import { AuthLayout } from '../components/auth/AuthLayout'
import { FormInput } from '../components/auth/FormInput'
import { RUTInput } from '../components/companies/RUTInput'
import { Button } from '../components/common/Button'

const COUNTRIES = [
  { code: 'CL', name: 'Chile' },
  { code: 'US', name: 'Estados Unidos' },
  { code: 'AR', name: 'Argentina' },
  { code: 'PE', name: 'Perú' },
  { code: 'MX', name: 'México' },
  // Add more as needed
]

const INDUSTRIES = [
  'Restaurant',
  'Distributor',
  'Clothing',
  'Electronics',
  'Medical',
  'Retail',
  'Services',
  'Other',
]

const TIMEZONES = [
  { value: 'America/Santiago', label: 'Santiago (Chile)' },
  { value: 'America/New_York', label: 'New York (EST)' },
  { value: 'America/Los_Angeles', label: 'Los Angeles (PST)' },
  { value: 'America/Mexico_City', label: 'Ciudad de México' },
  { value: 'America/Buenos_Aires', label: 'Buenos Aires' },
]

export default function CompanyCreate() {
  const navigate = useNavigate()
  const [selectedCountry, setSelectedCountry] = useState('CL')

  const {
    register,
    handleSubmit,
    control,
    watch,
    formState: { errors, isSubmitting },
  } = useForm<CompanyCreateFormData>({
    resolver: zodResolver(companyCreateSchema),
    defaultValues: {
      country: 'CL',
      timezone: 'America/Santiago',
    },
    mode: 'onBlur',
  })

  const country = watch('country')

  const onSubmit = async (data: CompanyCreateFormData) => {
    try {
      const response = await createCompany(data)

      showSuccess(response.message || 'Empresa creada exitosamente')

      // Refresh to get new tenant context in JWT
      window.location.href = '/dashboard'
    } catch (err: any) {
      const errorMessage = err?.response?.data?.detail || 'Error al crear empresa'

      if (err?.response?.status === 409) {
        showError('RUT ya registrado. Por favor verifica el número.')
      } else if (err?.response?.status === 400) {
        showError('Usuario no verificado. Por favor verifica tu email primero.')
      } else if (err?.response?.status === 422) {
        showError('RUT inválido. Verifica el formato y dígito verificador.')
      } else {
        showError(errorMessage)
      }

      console.error('Company creation error:', err)
    }
  }

  return (
    <AuthLayout
      title="Crear Empresa"
      subtitle="Configura tu empresa para comenzar"
    >
      <form className="space-y-6" onSubmit={handleSubmit(onSubmit)} noValidate>
        {/* Company Name */}
        <FormInput
          {...register('name')}
          type="text"
          label="Nombre de la Empresa"
          placeholder="Mi Restaurante"
          error={errors.name?.message}
          required
        />

        {/* Country Selector */}
        <div className="space-y-1">
          <label className="block text-sm font-medium text-gray-700">
            País *
          </label>
          <select
            {...register('country')}
            className="block w-full rounded-md border-gray-300 shadow-sm focus:border-sky-500 focus:ring-sky-500"
            onChange={(e) => setSelectedCountry(e.target.value)}
          >
            {COUNTRIES.map((c) => (
              <option key={c.code} value={c.code}>
                {c.name}
              </option>
            ))}
          </select>
          {errors.country && (
            <p className="text-sm text-red-600">{errors.country.message}</p>
          )}
        </div>

        {/* Conditional Identifier Field */}
        {country === 'CL' ? (
          <Controller
            name="identifier"
            control={control}
            render={({ field }) => (
              <RUTInput
                value={field.value}
                onChange={field.onChange}
                onBlur={field.onBlur}
                error={errors.identifier?.message}
                disabled={isSubmitting}
              />
            )}
          />
        ) : (
          <FormInput
            {...register('identifier')}
            type="text"
            label="Identificador Fiscal"
            placeholder="Tax ID / EIN"
            error={errors.identifier?.message}
            required
          />
        )}

        {/* Industry Dropdown */}
        <div className="space-y-1">
          <label className="block text-sm font-medium text-gray-700">
            Industria
          </label>
          <select
            {...register('industry')}
            className="block w-full rounded-md border-gray-300 shadow-sm focus:border-sky-500 focus:ring-sky-500"
          >
            <option value="">Seleccionar...</option>
            {INDUSTRIES.map((industry) => (
              <option key={industry} value={industry}>
                {industry}
              </option>
            ))}
          </select>
        </div>

        {/* Timezone Selector */}
        <div className="space-y-1">
          <label className="block text-sm font-medium text-gray-700">
            Zona Horaria *
          </label>
          <select
            {...register('timezone')}
            className="block w-full rounded-md border-gray-300 shadow-sm focus:border-sky-500 focus:ring-sky-500"
          >
            {TIMEZONES.map((tz) => (
              <option key={tz.value} value={tz.value}>
                {tz.label}
              </option>
            ))}
          </select>
        </div>

        {/* Submit Button */}
        <Button
          type="submit"
          disabled={isSubmitting}
          className="w-full"
        >
          {isSubmitting ? 'Creando...' : 'Crear Empresa'}
        </Button>
      </form>
    </AuthLayout>
  )
}
```

---

### 3. Route Configuration (`frontend/src/App.tsx` or routing file)

Add route for company creation:

```tsx
<Route path="/company/create" element={<CompanyCreate />} />
```

---

## Task 11: Frontend Component Tests

### Test File: `frontend/src/pages/__tests__/CompanyCreate.test.tsx`

**Test Coverage**:
1. Form renders all fields
2. Country selection changes identifier field (RUT vs text)
3. RUT auto-formatting works
4. Form validation (required fields)
5. Form submission with valid data
6. Error handling (duplicate RUT, network error)

**Implementation Pattern** (based on existing test files):

```tsx
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { BrowserRouter } from 'react-router-dom'
import { describe, it, expect, vi } from 'vitest'
import CompanyCreate from '../CompanyCreate'
import * as companiesApi from '../../api/companies'

// Mock API
vi.mock('../../api/companies')

const renderWithRouter = (component: React.ReactElement) => {
  return render(<BrowserRouter>{component}</BrowserRouter>)
}

describe('CompanyCreate', () => {
  it('renders all form fields', () => {
    renderWithRouter(<CompanyCreate />)

    expect(screen.getByLabelText(/nombre de la empresa/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/país/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/rut/i)).toBeInTheDocument() // Chile default
    expect(screen.getByLabelText(/industria/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/zona horaria/i)).toBeInTheDocument()
  })

  it('changes identifier field when country changes', () => {
    renderWithRouter(<CompanyCreate />)

    const countrySelect = screen.getByLabelText(/país/i)

    // Default Chile shows RUT
    expect(screen.getByLabelText(/rut/i)).toBeInTheDocument()

    // Change to US shows Tax ID
    fireEvent.change(countrySelect, { target: { value: 'US' } })
    expect(screen.getByLabelText(/identificador fiscal/i)).toBeInTheDocument()
  })

  it('submits form with valid data', async () => {
    const mockCreate = vi.spyOn(companiesApi, 'createCompany').mockResolvedValue({
      status: 'success',
      data: {
        id: 1,
        name: 'Test Company',
        country: 'CL',
        identifier: '12.345.678-5',
        industry: 'Restaurant',
        timezone: 'America/Santiago',
        opt_in_benchmarking: true,
        is_demo: false,
        locations: [],
        role: 'owner',
        created_at: '2025-11-20T00:00:00Z',
      },
      message: 'Empresa creada exitosamente',
    })

    renderWithRouter(<CompanyCreate />)

    // Fill form
    fireEvent.change(screen.getByLabelText(/nombre/i), {
      target: { value: 'Test Company' },
    })
    fireEvent.change(screen.getByLabelText(/rut/i), {
      target: { value: '12.345.678-5' },
    })

    // Submit
    fireEvent.click(screen.getByRole('button', { name: /crear empresa/i }))

    await waitFor(() => {
      expect(mockCreate).toHaveBeenCalledWith(
        expect.objectContaining({
          name: 'Test Company',
          identifier: '12.345.678-5',
        })
      )
    })
  })

  it('shows error for duplicate RUT', async () => {
    vi.spyOn(companiesApi, 'createCompany').mockRejectedValue({
      response: { status: 409, data: { detail: 'RUT ya registrado' } },
    })

    renderWithRouter(<CompanyCreate />)

    // Fill and submit
    fireEvent.change(screen.getByLabelText(/nombre/i), {
      target: { value: 'Test' },
    })
    fireEvent.change(screen.getByLabelText(/rut/i), {
      target: { value: '11.111.111-1' },
    })
    fireEvent.click(screen.getByRole('button', { name: /crear/i }))

    await waitFor(() => {
      expect(screen.getByText(/rut ya registrado/i)).toBeInTheDocument()
    })
  })
})
```

---

## Task 12: E2E Tests with Playwright

### Test File: `frontend/e2e/company-creation.spec.ts`

**Test Scenarios**:
1. Complete flow: Login → Create Company → Success
2. Chilean company creation with RUT
3. Non-Chilean company creation
4. Validation errors display correctly
5. Duplicate RUT error handling
6. Navigation to dashboard after creation

**Implementation Pattern**:

```typescript
import { test, expect } from '@playwright/test'

test.describe('Company Creation Flow', () => {
  test.beforeEach(async ({ page }) => {
    // Login first
    await page.goto('/login')
    await page.fill('input[type="email"]', 'test@example.com')
    await page.fill('input[type="password"]', 'TestPassword123')
    await page.click('button[type="submit"]')
    await page.waitForURL('/dashboard')
  })

  test('creates Chilean company with valid RUT', async ({ page }) => {
    await page.goto('/company/create')

    // Fill form
    await page.fill('input[name="name"]', 'Mi Restaurante de Prueba')
    await page.selectOption('select[name="country"]', 'CL')
    await page.fill('input[placeholder*="12.345.678"]', '12.345.678-5')
    await page.selectOption('select[name="industry"]', 'Restaurant')

    // Submit
    await page.click('button[type="submit"]')

    // Verify success
    await expect(page).toHaveURL('/dashboard')
    await expect(page.locator('text=Empresa creada exitosamente')).toBeVisible()
  })

  test('creates non-Chilean company', async ({ page }) => {
    await page.goto('/company/create')

    await page.fill('input[name="name"]', 'US Test Company')
    await page.selectOption('select[name="country"]', 'US')
    await page.fill('input[placeholder*="Tax ID"]', 'EIN-12-3456789')

    await page.click('button[type="submit"]')

    await expect(page).toHaveURL('/dashboard')
  })

  test('shows validation error for invalid RUT', async ({ page }) => {
    await page.goto('/company/create')

    await page.fill('input[name="name"]', 'Test Company')
    await page.fill('input[placeholder*="12.345.678"]', '12.345.678-9') // Wrong check digit
    await page.click('button[type="submit"]')

    // Should show validation error
    await expect(page.locator('text=RUT inválido')).toBeVisible()

    // Should NOT navigate away
    await expect(page).toHaveURL('/company/create')
  })

  test('handles duplicate RUT error', async ({ page }) => {
    await page.goto('/company/create')

    // Use existing RUT
    await page.fill('input[name="name"]', 'Duplicate Test')
    await page.fill('input[placeholder*="12.345.678"]', '11.111.111-1')
    await page.click('button[type="submit"]')

    // Should show 409 error
    await expect(page.locator('text=RUT ya registrado')).toBeVisible()
  })
})
```

---

## Implementation Checklist

- [ ] Create `RUTInput.tsx` component (~100 lines)
- [ ] Create `CompanyCreate.tsx` page (~300 lines)
- [ ] Add route in routing configuration
- [ ] Create component tests (~200 lines)
- [ ] Create E2E tests (~150 lines)
- [ ] Test manually in browser
- [ ] Verify RUT formatting and validation
- [ ] Verify API integration
- [ ] Verify navigation after success
- [ ] Run all tests: `npm test` and `npm run test:e2e`

---

## Expected Results

### After Implementation:
- ✅ User can create Chilean company with RUT validation
- ✅ User can create non-Chilean company with free-text identifier
- ✅ RUT auto-formats as user types
- ✅ Validation errors shown in Spanish
- ✅ Success redirects to dashboard with company context
- ✅ All 5 Acceptance Criteria met (AC#1-5)

### Test Coverage:
- Component tests: 4+ tests
- E2E tests: 4+ scenarios
- Integration with backend API

---

## Notes

1. **Dependencies**: All required utilities are complete (RUT validation, API client, Zod schema)
2. **Patterns**: Follow existing component patterns from `Register.tsx`, `Login.tsx`
3. **Styling**: Use existing Tailwind classes for consistency
4. **i18n**: Currently hardcoded Spanish, can be extracted to i18n later
5. **Toast**: Use existing `showSuccess` and `showError` utilities

---

## Estimated Effort
- RUTInput component: 1-2 hours
- CompanyCreate page: 2-3 hours
- Component tests: 1-2 hours
- E2E tests: 1-2 hours
- **Total**: 5-9 hours for experienced React developer
