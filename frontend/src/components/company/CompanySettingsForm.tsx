/**
 * CompanySettingsForm - Story 3.5: Company Settings Management
 *
 * Form for editing company settings including:
 * - Company name
 * - Industry
 * - Timezone
 * - Currency (CLP, USD, EUR)
 * - Fiscal year start month
 *
 * Only Owners can edit these settings (AC#4).
 */

import { useState } from 'react'
import { apiClient } from '../../api/client'
import type { Company } from '../../types/company'

interface CompanySettingsFormProps {
  company: Company
  onUpdate: (updatedCompany: Company) => void
}

interface CompanyUpdateData {
  name?: string
  industry?: string
  timezone?: string
  currency?: string
  fiscal_year_start?: number
}

const INDUSTRIES = [
  'Restaurant',
  'Distributor',
  'Clothing',
  'Electronics',
  'Medical',
  'Other',
]

const CURRENCIES = [
  { code: 'CLP', name: 'Peso Chileno (CLP)' },
  { code: 'USD', name: 'Dólar Estadounidense (USD)' },
  { code: 'EUR', name: 'Euro (EUR)' },
]

const TIMEZONES = [
  { value: 'America/Santiago', label: 'Santiago (GMT-3)' },
  { value: 'America/New_York', label: 'New York (GMT-5)' },
  { value: 'Europe/Madrid', label: 'Madrid (GMT+1)' },
  { value: 'America/Los_Angeles', label: 'Los Angeles (GMT-8)' },
]

const MONTHS = [
  { value: 1, label: 'Enero' },
  { value: 2, label: 'Febrero' },
  { value: 3, label: 'Marzo' },
  { value: 4, label: 'Abril' },
  { value: 5, label: 'Mayo' },
  { value: 6, label: 'Junio' },
  { value: 7, label: 'Julio' },
  { value: 8, label: 'Agosto' },
  { value: 9, label: 'Septiembre' },
  { value: 10, label: 'Octubre' },
  { value: 11, label: 'Noviembre' },
  { value: 12, label: 'Diciembre' },
]

export function CompanySettingsForm({
  company,
  onUpdate,
}: CompanySettingsFormProps) {
  const [formData, setFormData] = useState({
    name: company.name,
    industry: company.industry || '',
    timezone: company.timezone,
    currency: company.currency,
    fiscal_year_start: company.fiscal_year_start,
  })
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState(false)

  const hasChanges = () => {
    return (
      formData.name !== company.name ||
      formData.industry !== (company.industry || '') ||
      formData.timezone !== company.timezone ||
      formData.currency !== company.currency ||
      formData.fiscal_year_start !== company.fiscal_year_start
    )
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setSuccess(false)

    if (!hasChanges()) {
      return
    }

    setIsSubmitting(true)

    try {
      // Build update payload with only changed fields
      const updateData: CompanyUpdateData = {}

      if (formData.name !== company.name) {
        updateData.name = formData.name
      }
      if (formData.industry !== (company.industry || '')) {
        updateData.industry = formData.industry || undefined
      }
      if (formData.timezone !== company.timezone) {
        updateData.timezone = formData.timezone
      }
      if (formData.currency !== company.currency) {
        updateData.currency = formData.currency
      }
      if (formData.fiscal_year_start !== company.fiscal_year_start) {
        updateData.fiscal_year_start = formData.fiscal_year_start
      }

      const response = await apiClient.put(`/companies/${company.id}`, updateData)

      setSuccess(true)
      onUpdate(response.data)

      // Clear success message after 3 seconds
      setTimeout(() => setSuccess(false), 3000)
    } catch (err: unknown) {
      const error = err as { response?: { status?: number; data?: { detail?: string } } }
      if (error.response?.status === 403) {
        setError('Solo el propietario puede actualizar la configuración de la empresa')
      } else if (error.response?.data?.detail) {
        setError(error.response.data.detail)
      } else {
        setError('Error al actualizar la empresa. Por favor, intenta de nuevo.')
      }
    } finally {
      setIsSubmitting(false)
    }
  }

  const handleReset = () => {
    setFormData({
      name: company.name,
      industry: company.industry || '',
      timezone: company.timezone,
      currency: company.currency,
      fiscal_year_start: company.fiscal_year_start,
    })
    setError(null)
    setSuccess(false)
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      {/* Error Alert */}
      {error && (
        <div className="bg-red-50 border border-red-200 rounded-md p-4">
          <div className="flex">
            <div className="flex-shrink-0">
              <svg
                className="h-5 w-5 text-red-400"
                xmlns="http://www.w3.org/2000/svg"
                viewBox="0 0 20 20"
                fill="currentColor"
              >
                <path
                  fillRule="evenodd"
                  d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z"
                  clipRule="evenodd"
                />
              </svg>
            </div>
            <div className="ml-3">
              <p className="text-sm text-red-800">{error}</p>
            </div>
          </div>
        </div>
      )}

      {/* Success Alert */}
      {success && (
        <div className="bg-green-50 border border-green-200 rounded-md p-4">
          <div className="flex">
            <div className="flex-shrink-0">
              <svg
                className="h-5 w-5 text-green-400"
                xmlns="http://www.w3.org/2000/svg"
                viewBox="0 0 20 20"
                fill="currentColor"
              >
                <path
                  fillRule="evenodd"
                  d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
                  clipRule="evenodd"
                />
              </svg>
            </div>
            <div className="ml-3">
              <p className="text-sm text-green-800">
                Configuración actualizada exitosamente
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Company Name */}
      <div>
        <label
          htmlFor="name"
          className="block text-sm font-medium text-gray-700 mb-1"
        >
          Nombre de la Empresa
        </label>
        <input
          type="text"
          id="name"
          value={formData.name}
          onChange={(e) => setFormData({ ...formData, name: e.target.value })}
          className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-sky-500"
          required
        />
      </div>

      {/* Industry */}
      <div>
        <label
          htmlFor="industry"
          className="block text-sm font-medium text-gray-700 mb-1"
        >
          Industria
        </label>
        <select
          id="industry"
          value={formData.industry}
          onChange={(e) =>
            setFormData({ ...formData, industry: e.target.value })
          }
          className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-sky-500"
        >
          <option value="">Seleccionar industria</option>
          {INDUSTRIES.map((ind) => (
            <option key={ind} value={ind}>
              {ind}
            </option>
          ))}
        </select>
      </div>

      {/* Country (read-only) */}
      <div>
        <label
          htmlFor="country"
          className="block text-sm font-medium text-gray-700 mb-1"
        >
          País
        </label>
        <input
          type="text"
          id="country"
          value={company.country}
          disabled
          className="w-full px-3 py-2 border border-gray-300 rounded-md bg-gray-100 text-gray-500 cursor-not-allowed"
        />
        <p className="mt-1 text-xs text-gray-500">
          El país no puede ser modificado después de la creación
        </p>
      </div>

      {/* Identifier/RUT (read-only) */}
      <div>
        <label
          htmlFor="identifier"
          className="block text-sm font-medium text-gray-700 mb-1"
        >
          {company.country === 'CL' ? 'RUT' : 'Identificador Fiscal'}
        </label>
        <input
          type="text"
          id="identifier"
          value={company.identifier || ''}
          disabled
          className="w-full px-3 py-2 border border-gray-300 rounded-md bg-gray-100 text-gray-500 cursor-not-allowed"
        />
        <p className="mt-1 text-xs text-gray-500">
          El {company.country === 'CL' ? 'RUT' : 'identificador'} no puede ser
          modificado después de la creación
        </p>
      </div>

      {/* Timezone */}
      <div>
        <label
          htmlFor="timezone"
          className="block text-sm font-medium text-gray-700 mb-1"
        >
          Zona Horaria
        </label>
        <select
          id="timezone"
          value={formData.timezone}
          onChange={(e) =>
            setFormData({ ...formData, timezone: e.target.value })
          }
          className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-sky-500"
        >
          {TIMEZONES.map((tz) => (
            <option key={tz.value} value={tz.value}>
              {tz.label}
            </option>
          ))}
        </select>
      </div>

      {/* Currency */}
      <div>
        <label
          htmlFor="currency"
          className="block text-sm font-medium text-gray-700 mb-1"
        >
          Moneda
        </label>
        <select
          id="currency"
          value={formData.currency}
          onChange={(e) =>
            setFormData({ ...formData, currency: e.target.value })
          }
          className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-sky-500"
        >
          {CURRENCIES.map((curr) => (
            <option key={curr.code} value={curr.code}>
              {curr.name}
            </option>
          ))}
        </select>
        <p className="mt-1 text-xs text-gray-500">
          La moneda afectará cómo se muestran los valores en el dashboard
        </p>
      </div>

      {/* Fiscal Year Start */}
      <div>
        <label
          htmlFor="fiscal_year_start"
          className="block text-sm font-medium text-gray-700 mb-1"
        >
          Inicio del Año Fiscal
        </label>
        <select
          id="fiscal_year_start"
          value={formData.fiscal_year_start}
          onChange={(e) =>
            setFormData({
              ...formData,
              fiscal_year_start: parseInt(e.target.value),
            })
          }
          className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-sky-500"
        >
          {MONTHS.map((month) => (
            <option key={month.value} value={month.value}>
              {month.label}
            </option>
          ))}
        </select>
        <p className="mt-1 text-xs text-gray-500">
          Define cuándo comienza el año fiscal de tu empresa
        </p>
      </div>

      {/* Action Buttons */}
      <div className="flex items-center justify-end gap-3 pt-4 border-t border-gray-200">
        <button
          type="button"
          onClick={handleReset}
          disabled={!hasChanges() || isSubmitting}
          className="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          Cancelar
        </button>
        <button
          type="submit"
          disabled={!hasChanges() || isSubmitting}
          className="px-4 py-2 text-sm font-medium text-white bg-sky-600 rounded-md hover:bg-sky-700 disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
        >
          {isSubmitting && (
            <svg
              className="animate-spin h-4 w-4 text-white"
              xmlns="http://www.w3.org/2000/svg"
              fill="none"
              viewBox="0 0 24 24"
            >
              <circle
                className="opacity-25"
                cx="12"
                cy="12"
                r="10"
                stroke="currentColor"
                strokeWidth="4"
              />
              <path
                className="opacity-75"
                fill="currentColor"
                d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
              />
            </svg>
          )}
          {isSubmitting ? 'Guardando...' : 'Guardar Cambios'}
        </button>
      </div>
    </form>
  )
}
