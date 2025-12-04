/**
 * DeleteCompanyModal Component
 * Story 3.7: AC#4 - Company Deletion with 3-step Confirmation
 *
 * Modal with 3 progressive confirmation steps:
 * 1. Warning message explaining consequences
 * 2. Name confirmation input
 * 3. Final confirmation checkbox
 */

import { useState } from 'react'
import { deleteCompany } from '../../api/companies'

interface DeleteCompanyModalProps {
  isOpen: boolean
  onClose: () => void
  companyId: number
  companyName: string
  onDeleteSuccess: () => void
}

export function DeleteCompanyModal({
  isOpen,
  onClose,
  companyId,
  companyName,
  onDeleteSuccess,
}: DeleteCompanyModalProps) {
  const [step, setStep] = useState<1 | 2 | 3>(1)
  const [confirmationName, setConfirmationName] = useState('')
  const [finalConfirmation, setFinalConfirmation] = useState(false)
  const [isDeleting, setIsDeleting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleClose = () => {
    if (!isDeleting) {
      setStep(1)
      setConfirmationName('')
      setFinalConfirmation(false)
      setError(null)
      onClose()
    }
  }

  const handleDelete = async () => {
    if (confirmationName !== companyName) {
      setError('El nombre de la empresa no coincide.')
      return
    }

    if (!finalConfirmation) {
      setError('Debes confirmar que entiendes las consecuencias.')
      return
    }

    setIsDeleting(true)
    setError(null)

    try {
      await deleteCompany(companyId, confirmationName)
      onDeleteSuccess()
    } catch (err) {
      console.error('Delete error:', err)
      setError(
        err instanceof Error
          ? err.message
          : 'Error al eliminar la empresa. Por favor, intenta nuevamente.'
      )
    } finally {
      setIsDeleting(false)
    }
  }

  if (!isOpen) return null

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      <div className="flex min-h-screen items-center justify-center p-4">
        {/* Backdrop */}
        <div
          className="fixed inset-0 bg-black bg-opacity-50 transition-opacity"
          onClick={handleClose}
        />

        {/* Modal */}
        <div className="relative bg-white rounded-lg shadow-xl max-w-2xl w-full p-6">
          {/* Header */}
          <div className="flex items-start justify-between mb-6">
            <div className="flex items-center gap-3">
              <div className="w-12 h-12 bg-red-100 rounded-full flex items-center justify-center text-2xl">
                ⚠️
              </div>
              <div>
                <h2 className="text-xl font-bold text-gray-900">
                  Eliminar Empresa
                </h2>
                <p className="text-sm text-gray-600 mt-1">{companyName}</p>
              </div>
            </div>
            {!isDeleting && (
              <button
                onClick={handleClose}
                className="text-gray-400 hover:text-gray-600"
              >
                ✕
              </button>
            )}
          </div>

          {/* Progress Indicator */}
          <div className="flex items-center gap-2 mb-6">
            <div
              className={`flex-1 h-1 rounded ${
                step >= 1 ? 'bg-red-600' : 'bg-gray-200'
              }`}
            />
            <div
              className={`flex-1 h-1 rounded ${
                step >= 2 ? 'bg-red-600' : 'bg-gray-200'
              }`}
            />
            <div
              className={`flex-1 h-1 rounded ${
                step >= 3 ? 'bg-red-600' : 'bg-gray-200'
              }`}
            />
          </div>

          {/* Step 1: Warning */}
          {step === 1 && (
            <div className="space-y-4">
              <div className="bg-red-50 border border-red-200 rounded-lg p-4">
                <h3 className="text-sm font-semibold text-red-900 mb-2">
                  Esta acción es irreversible
                </h3>
                <p className="text-sm text-red-800">
                  Al eliminar esta empresa, se eliminarán permanentemente:
                </p>
              </div>

              <ul className="space-y-2 text-sm text-gray-700">
                <li className="flex items-start gap-2">
                  <span className="text-red-600 font-bold mt-0.5">•</span>
                  <span>
                    <strong>Todos los datos de la empresa:</strong> Información
                    general, configuración, y metadatos
                  </span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-red-600 font-bold mt-0.5">•</span>
                  <span>
                    <strong>Todas las ubicaciones:</strong> Datos de sucursales
                    y puntos de venta
                  </span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-red-600 font-bold mt-0.5">•</span>
                  <span>
                    <strong>Todas las transacciones:</strong> Historial
                    completo de operaciones
                  </span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-red-600 font-bold mt-0.5">•</span>
                  <span>
                    <strong>Todas las métricas y analíticas:</strong> Reportes,
                    dashboards y agregados
                  </span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-red-600 font-bold mt-0.5">•</span>
                  <span>
                    <strong>Accesos de todos los usuarios:</strong> Se
                    removerán todos los miembros del equipo
                  </span>
                </li>
              </ul>

              <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
                <p className="text-sm text-yellow-800">
                  💡 <strong>Recomendación:</strong> Antes de continuar, te
                  sugerimos exportar una copia de tus datos desde la sección
                  "Exportar Tus Datos" más arriba.
                </p>
              </div>

              <div className="flex justify-end gap-3 pt-4">
                <button
                  onClick={handleClose}
                  className="px-4 py-2 text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50 transition-colors"
                >
                  Cancelar
                </button>
                <button
                  onClick={() => setStep(2)}
                  className="px-4 py-2 bg-red-600 text-white rounded-md hover:bg-red-700 transition-colors"
                >
                  Continuar →
                </button>
              </div>
            </div>
          )}

          {/* Step 2: Name Confirmation */}
          {step === 2 && (
            <div className="space-y-4">
              <div className="bg-gray-50 border border-gray-200 rounded-lg p-4">
                <p className="text-sm text-gray-700 mb-3">
                  Para confirmar, escribe el nombre exacto de la empresa:
                </p>
                <p className="text-base font-bold text-gray-900 bg-white px-3 py-2 rounded border border-gray-300">
                  {companyName}
                </p>
              </div>

              <div>
                <label
                  htmlFor="confirmation-name"
                  className="block text-sm font-medium text-gray-700 mb-2"
                >
                  Nombre de la empresa
                </label>
                <input
                  id="confirmation-name"
                  type="text"
                  value={confirmationName}
                  onChange={(e) => setConfirmationName(e.target.value)}
                  placeholder="Escribe el nombre exacto aquí"
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-red-500"
                  autoFocus
                />
              </div>

              {error && (
                <div className="bg-red-50 border border-red-200 rounded-md p-3">
                  <p className="text-sm text-red-700">{error}</p>
                </div>
              )}

              <div className="flex justify-end gap-3 pt-4">
                <button
                  onClick={() => {
                    setStep(1)
                    setError(null)
                  }}
                  className="px-4 py-2 text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50 transition-colors"
                >
                  ← Atrás
                </button>
                <button
                  onClick={() => {
                    if (confirmationName === companyName) {
                      setStep(3)
                      setError(null)
                    } else {
                      setError('El nombre de la empresa no coincide.')
                    }
                  }}
                  disabled={!confirmationName}
                  className="px-4 py-2 bg-red-600 text-white rounded-md hover:bg-red-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
                >
                  Continuar →
                </button>
              </div>
            </div>
          )}

          {/* Step 3: Final Confirmation */}
          {step === 3 && (
            <div className="space-y-4">
              <div className="bg-red-50 border border-red-200 rounded-lg p-4">
                <h3 className="text-sm font-semibold text-red-900 mb-2">
                  Confirmación Final
                </h3>
                <p className="text-sm text-red-800">
                  Estás a punto de eliminar permanentemente la empresa{' '}
                  <strong>"{companyName}"</strong> y todos sus datos asociados.
                </p>
              </div>

              <div className="bg-white border border-gray-200 rounded-lg p-4">
                <label className="flex items-start gap-3 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={finalConfirmation}
                    onChange={(e) => setFinalConfirmation(e.target.checked)}
                    className="mt-1 w-4 h-4 text-red-600 border-gray-300 rounded focus:ring-red-500"
                  />
                  <span className="text-sm text-gray-700">
                    Entiendo que esta acción es irreversible y que todos los
                    datos de la empresa serán eliminados permanentemente.
                  </span>
                </label>
              </div>

              {error && (
                <div className="bg-red-50 border border-red-200 rounded-md p-3">
                  <p className="text-sm text-red-700">{error}</p>
                </div>
              )}

              <div className="flex justify-end gap-3 pt-4">
                <button
                  onClick={() => {
                    setStep(2)
                    setFinalConfirmation(false)
                    setError(null)
                  }}
                  disabled={isDeleting}
                  className="px-4 py-2 text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                >
                  ← Atrás
                </button>
                <button
                  onClick={handleDelete}
                  disabled={!finalConfirmation || isDeleting}
                  className="px-4 py-2 bg-red-600 text-white rounded-md hover:bg-red-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors flex items-center gap-2"
                >
                  {isDeleting ? (
                    <>
                      <span className="inline-block w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                      <span>Eliminando...</span>
                    </>
                  ) : (
                    <>
                      <span>🗑️</span>
                      <span>Eliminar Empresa</span>
                    </>
                  )}
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
