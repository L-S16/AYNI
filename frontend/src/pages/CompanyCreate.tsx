/**
 * CompanyCreate Page - Company creation form with Chilean RUT validation
 * Allows users to create their company with conditional identifier validation
 */

import { useForm, Controller } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { Link } from 'react-router-dom'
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
  { code: 'CO', name: 'Colombia' },
  { code: 'BR', name: 'Brasil' },
  { code: 'ES', name: 'España' },
]

const INDUSTRIES = [
  { value: 'Restaurant', label: 'Restaurante' },
  { value: 'Distributor', label: 'Distribuidor' },
  { value: 'Clothing', label: 'Vestuario' },
  { value: 'Electronics', label: 'Electrónica' },
  { value: 'Medical', label: 'Salud' },
  { value: 'Retail', label: 'Comercio' },
  { value: 'Services', label: 'Servicios' },
  { value: 'Other', label: 'Otro' },
]

const TIMEZONES = [
  { value: 'America/Santiago', label: 'Santiago (Chile)' },
  { value: 'America/New_York', label: 'New York (EST)' },
  { value: 'America/Los_Angeles', label: 'Los Angeles (PST)' },
  { value: 'America/Mexico_City', label: 'Ciudad de México' },
  { value: 'America/Buenos_Aires', label: 'Buenos Aires' },
  { value: 'America/Lima', label: 'Lima' },
  { value: 'America/Bogota', label: 'Bogotá' },
  { value: 'America/Sao_Paulo', label: 'São Paulo' },
  { value: 'Europe/Madrid', label: 'Madrid' },
]

export default function CompanyCreate() {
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

      // Store new JWT tokens with tenant_id claim
      // Backend returns fresh tokens after company creation
      localStorage.setItem('access_token', response.access_token)
      localStorage.setItem('refresh_token', response.refresh_token)

      // Small delay to ensure localStorage write completes before redirect
      await new Promise(resolve => setTimeout(resolve, 100))

      // Refresh page to reload with new tenant context
      // Using window.location instead of navigate to force full page reload
      window.location.href = '/dashboard'
    } catch (err: unknown) {
      const error = err as {
        response?: {
          data?: { detail?: string; message?: string }
          status?: number
        }
        message?: string
      }

      const errorMessage =
        error?.response?.data?.detail ||
        error?.response?.data?.message ||
        error?.message ||
        'Error al crear empresa'

      // Handle specific error codes
      if (error?.response?.status === 409) {
        showError('RUT ya registrado. Por favor verifica el número.')
      } else if (error?.response?.status === 400) {
        const detail = error.response.data?.detail || ''
        if (detail.includes('verificado') || detail.includes('verified')) {
          showError('Usuario no verificado. Por favor verifica tu email primero.')
        } else {
          showError(errorMessage)
        }
      } else if (error?.response?.status === 422) {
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
      subtitle={
        <>
          ¿Ya tienes una empresa?{' '}
          <Link
            to="/dashboard"
            className="font-medium text-sky-500 hover:text-sky-600"
          >
            Ir al Panel
          </Link>
        </>
      }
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
          <label
            htmlFor="country"
            className="block text-sm font-medium text-gray-700"
          >
            País <span className="text-red-500 ml-1">*</span>
          </label>
          <select
            {...register('country')}
            id="country"
            className="block w-full px-3 py-3 border border-gray-300 rounded-md shadow-sm min-h-[48px] focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-sky-500 sm:text-sm"
          >
            {COUNTRIES.map((c) => (
              <option key={c.code} value={c.code}>
                {c.name}
              </option>
            ))}
          </select>
          {errors.country && (
            <p className="text-sm text-red-600" role="alert">
              {errors.country.message}
            </p>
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
            placeholder="Tax ID / EIN / RFC"
            error={errors.identifier?.message}
            required
          />
        )}

        {/* Industry Dropdown */}
        <div className="space-y-1">
          <label
            htmlFor="industry"
            className="block text-sm font-medium text-gray-700"
          >
            Industria
          </label>
          <select
            {...register('industry')}
            id="industry"
            className="block w-full px-3 py-3 border border-gray-300 rounded-md shadow-sm min-h-[48px] focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-sky-500 sm:text-sm"
          >
            <option value="">Seleccionar...</option>
            {INDUSTRIES.map((industry) => (
              <option key={industry.value} value={industry.value}>
                {industry.label}
              </option>
            ))}
          </select>
          {errors.industry && (
            <p className="text-sm text-red-600" role="alert">
              {errors.industry.message}
            </p>
          )}
        </div>

        {/* Timezone Selector */}
        <div className="space-y-1">
          <label
            htmlFor="timezone"
            className="block text-sm font-medium text-gray-700"
          >
            Zona Horaria <span className="text-red-500 ml-1">*</span>
          </label>
          <select
            {...register('timezone')}
            id="timezone"
            className="block w-full px-3 py-3 border border-gray-300 rounded-md shadow-sm min-h-[48px] focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-sky-500 sm:text-sm"
          >
            {TIMEZONES.map((tz) => (
              <option key={tz.value} value={tz.value}>
                {tz.label}
              </option>
            ))}
          </select>
          {errors.timezone && (
            <p className="text-sm text-red-600" role="alert">
              {errors.timezone.message}
            </p>
          )}
        </div>

        {/* Submit Button */}
        <Button
          type="submit"
          variant="primary"
          size="lg"
          fullWidth
          loading={isSubmitting}
        >
          {isSubmitting ? 'Creando...' : 'Crear Empresa'}
        </Button>
      </form>

      {/* Helper Text */}
      <div className="mt-4 text-center text-sm text-gray-600">
        <p>
          La empresa se creará con una ubicación principal llamada "Casa
          Matriz"
        </p>
      </div>
    </AuthLayout>
  )
}
