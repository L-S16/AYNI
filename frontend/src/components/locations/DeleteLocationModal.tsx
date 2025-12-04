/**
 * Delete Location Modal - Confirmation dialog (AC#5, AC#6)
 * Story 3.3 - Task 8
 */

import { useState } from 'react'
import * as locationApi from '../../api/locations'
import { showSuccess, showError } from '../../utils/toast'
import { Button } from '../common/Button'

interface DeleteLocationModalProps {
  location: locationApi.Location
  onSuccess: () => void
  onClose: () => void
}

export function DeleteLocationModal({
  location,
  onSuccess,
  onClose,
}: DeleteLocationModalProps) {
  const [isDeleting, setIsDeleting] = useState(false)

  const handleDelete = async () => {
    setIsDeleting(true)

    try {
      await locationApi.deleteLocation(location.id)
      showSuccess('Ubicación eliminada exitosamente')
      onSuccess()
    } catch (err: unknown) {
      console.error('Delete location error:', err)
      const error = err as {
        response?: { data?: { detail?: string; message?: string }; status?: number }
        message?: string
      }

      // AC#6: Show specific error for last location
      if (error?.response?.status === 400) {
        const errorMessage =
          error?.response?.data?.detail ||
          error?.response?.data?.message ||
          'No puedes eliminar la última ubicación. Una empresa debe tener al menos una ubicación.'
        showError(errorMessage)
      } else {
        showError(error?.message || 'Error al eliminar ubicación')
      }
    } finally {
      setIsDeleting(false)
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
          className="bg-white rounded-lg shadow-xl max-w-md w-full"
          role="alertdialog"
          aria-modal="true"
          aria-labelledby="delete-modal-title"
          aria-describedby="delete-modal-description"
        >
          {/* Header */}
          <div className="px-6 py-4 border-b border-gray-200">
            <div className="flex items-center gap-3">
              <div className="flex-shrink-0 w-10 h-10 bg-red-100 rounded-full flex items-center justify-center">
                <svg
                  className="w-6 h-6 text-red-600"
                  fill="none"
                  viewBox="0 0 24 24"
                  stroke="currentColor"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
                  />
                </svg>
              </div>
              <h2 id="delete-modal-title" className="text-lg font-semibold text-gray-900">
                Eliminar Ubicación
              </h2>
            </div>
          </div>

          {/* Body */}
          <div className="px-6 py-4">
            <p id="delete-modal-description" className="text-gray-600">
              ¿Estás seguro que deseas eliminar la ubicación{' '}
              <strong className="text-gray-900">{location.name}</strong>?
            </p>
            <p className="mt-2 text-sm text-red-600">
              Esta acción no se puede deshacer. Todos los datos asociados con esta
              ubicación (transacciones, agregados) también serán eliminados.
            </p>

            {location.is_primary && (
              <div className="mt-3 p-3 bg-yellow-50 border border-yellow-200 rounded-md">
                <p className="text-sm text-yellow-800">
                  <strong>Nota:</strong> Esta es la ubicación principal. Al eliminarla,
                  otra ubicación será designada automáticamente como principal.
                </p>
              </div>
            )}
          </div>

          {/* Footer */}
          <div className="px-6 py-4 bg-gray-50 border-t border-gray-200 rounded-b-lg flex justify-end gap-3">
            <Button
              type="button"
              onClick={onClose}
              variant="outline"
              disabled={isDeleting}
            >
              Cancelar
            </Button>
            <Button
              type="button"
              onClick={handleDelete}
              variant="primary"
              loading={isDeleting}
              disabled={isDeleting}
              className="bg-red-600 hover:bg-red-700 focus:ring-red-500"
            >
              Eliminar
            </Button>
          </div>
        </div>
      </div>
    </>
  )
}
