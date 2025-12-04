/**
 * Industry Selection Modal - Shown on first login for demo company creation (AC#1)
 * Story 3.2 - Task 7
 */

import { useState } from 'react'
import { createDemoCompany } from '../../api/demo'
import { showSuccess, showError } from '../../utils/toast'
import { Button } from '../common/Button'

interface IndustryOption {
  value: string
  label: string
  icon: string
  description: string
}

const INDUSTRIES: IndustryOption[] = [
  {
    value: 'Restaurant',
    label: 'Restaurante',
    icon: '🍽️',
    description: 'Horarios peak almuerzo/cena, fin de semana',
  },
  {
    value: 'Distributor',
    label: 'Distribuidor',
    icon: '📦',
    description: 'Horario oficina, sin fines de semana',
  },
  {
    value: 'Clothing',
    label: 'Vestuario',
    icon: '👕',
    description: 'Horario retail, peak vespertino',
  },
  {
    value: 'Electronics',
    label: 'Electrónica',
    icon: '💻',
    description: 'Horario retail, tickets altos',
  },
  {
    value: 'Medical',
    label: 'Salud',
    icon: '⚕️',
    description: 'Horario extendido, demanda consistente',
  },
]

interface IndustrySelectionModalProps {
  onSuccess: () => void
  onClose?: () => void
}

export function IndustrySelectionModal({
  onSuccess,
  onClose,
}: IndustrySelectionModalProps) {
  const [selectedIndustry, setSelectedIndustry] = useState<string | null>(null)
  const [isCreating, setIsCreating] = useState(false)

  const handleCreateDemo = async () => {
    if (!selectedIndustry) {
      showError('Por favor selecciona una industria')
      return
    }

    setIsCreating(true)

    try {
      const response = await createDemoCompany(selectedIndustry)

      showSuccess(
        response.message || 'Empresa demo creada exitosamente'
      )

      // Store new JWT tokens with tenant_id claim
      localStorage.setItem('access_token', response.access_token)
      localStorage.setItem('refresh_token', response.refresh_token)

      // Small delay to ensure localStorage write completes
      await new Promise((resolve) => setTimeout(resolve, 100))

      // Call onSuccess callback
      onSuccess()

      // Refresh page to reload with new tenant context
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
        'Error al crear empresa demo'

      showError(errorMessage)
      console.error('Demo creation error:', err)
    } finally {
      setIsCreating(false)
    }
  }

  return (
    <>
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-black bg-opacity-50 z-40"
        onClick={onClose}
        aria-hidden="true"
      />

      {/* Modal */}
      <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
        <div
          className="bg-white rounded-lg shadow-xl max-w-2xl w-full max-h-[90vh] overflow-y-auto"
          role="dialog"
          aria-modal="true"
          aria-labelledby="modal-title"
        >
          {/* Header */}
          <div className="px-6 py-5 border-b border-gray-200">
            <div className="flex items-center justify-between">
              <div>
                <h2
                  id="modal-title"
                  className="text-2xl font-bold text-gray-900"
                >
                  Bienvenido a MasMeCrece
                </h2>
                <p className="mt-1 text-sm text-gray-600">
                  Selecciona tu industria para crear una empresa demo con datos
                  realistas
                </p>
              </div>
              {onClose && (
                <button
                  onClick={onClose}
                  className="text-gray-400 hover:text-gray-600 transition-colors"
                  aria-label="Cerrar modal"
                >
                  <svg
                    className="w-6 h-6"
                    fill="none"
                    viewBox="0 0 24 24"
                    stroke="currentColor"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M6 18L18 6M6 6l12 12"
                    />
                  </svg>
                </button>
              )}
            </div>
          </div>

          {/* Body - Industry Cards */}
          <div className="px-6 py-6">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              {INDUSTRIES.map((industry) => (
                <button
                  key={industry.value}
                  onClick={() => setSelectedIndustry(industry.value)}
                  disabled={isCreating}
                  className={`
                    relative p-6 rounded-lg border-2 transition-all text-left
                    ${
                      selectedIndustry === industry.value
                        ? 'border-sky-500 bg-sky-50 shadow-md'
                        : 'border-gray-200 hover:border-sky-300 hover:shadow-sm'
                    }
                    ${isCreating ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer'}
                  `}
                  aria-pressed={selectedIndustry === industry.value}
                >
                  {/* Selected Indicator */}
                  {selectedIndustry === industry.value && (
                    <div className="absolute top-3 right-3">
                      <svg
                        className="w-6 h-6 text-sky-500"
                        fill="currentColor"
                        viewBox="0 0 20 20"
                      >
                        <path
                          fillRule="evenodd"
                          d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
                          clipRule="evenodd"
                        />
                      </svg>
                    </div>
                  )}

                  {/* Icon */}
                  <div className="text-4xl mb-3">{industry.icon}</div>

                  {/* Label */}
                  <h3 className="text-lg font-semibold text-gray-900 mb-1">
                    {industry.label}
                  </h3>

                  {/* Description */}
                  <p className="text-sm text-gray-600">
                    {industry.description}
                  </p>
                </button>
              ))}
            </div>

            {/* Info Box */}
            <div className="mt-6 p-4 bg-blue-50 border border-blue-200 rounded-lg">
              <div className="flex">
                <svg
                  className="w-5 h-5 text-blue-500 mr-3 flex-shrink-0 mt-0.5"
                  fill="currentColor"
                  viewBox="0 0 20 20"
                >
                  <path
                    fillRule="evenodd"
                    d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z"
                    clipRule="evenodd"
                  />
                </svg>
                <div className="text-sm text-blue-800">
                  <p className="font-medium mb-1">
                    Tu empresa demo incluirá:
                  </p>
                  <ul className="list-disc list-inside space-y-1 text-blue-700">
                    <li>10,000 transacciones de los últimos 12 meses</li>
                    <li>3 ubicaciones (Casa Matriz + 2 sucursales)</li>
                    <li>Datos con patrones realistas para tu industria</li>
                    <li>Métricas y análisis completos</li>
                  </ul>
                </div>
              </div>
            </div>
          </div>

          {/* Footer */}
          <div className="px-6 py-4 bg-gray-50 border-t border-gray-200 rounded-b-lg flex justify-between items-center">
            {onClose && (
              <button
                onClick={onClose}
                disabled={isCreating}
                className="text-gray-600 hover:text-gray-900 font-medium text-sm disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Crear empresa real después
              </button>
            )}
            <div className={onClose ? '' : 'ml-auto'}>
              <Button
                onClick={handleCreateDemo}
                disabled={!selectedIndustry || isCreating}
                loading={isCreating}
                variant="primary"
                size="lg"
              >
                {isCreating ? 'Creando Demo...' : 'Crear Empresa Demo'}
              </Button>
            </div>
          </div>
        </div>
      </div>
    </>
  )
}
