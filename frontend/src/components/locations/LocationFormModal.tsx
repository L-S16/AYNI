/**
 * Location Form Modal - Add/Edit location (AC#2, AC#3, AC#4)
 * Story 3.3 - Task 7
 */

import { useState } from 'react'
import * as locationApi from '../../api/locations'
import { showSuccess, showError } from '../../utils/toast'
import { Button } from '../common/Button'

interface LocationFormModalProps {
  companyId: number
  location?: locationApi.Location // If provided, edit mode
  onSuccess: () => void
  onClose: () => void
}

export function LocationFormModal({
  companyId,
  location,
  onSuccess,
  onClose,
}: LocationFormModalProps) {
  const isEditMode = !!location

  const [name, setName] = useState(location?.name || '')
  const [address, setAddress] = useState(location?.address || '')
  const [website, setWebsite] = useState(location?.website || '')
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [validationError, setValidationError] = useState<string | null>(null)

  const validate = (): boolean => {
    // Name is required
    if (!name.trim()) {
      setValidationError('El nombre es requerido')
      return false
    }

    // Either address or website is required (AC#2)
    if (!address.trim() && !website.trim()) {
      setValidationError('Debes proporcionar una dirección o sitio web')
      return false
    }

    // Basic URL validation for website
    if (website.trim()) {
      try {
        new URL(website.trim().startsWith('http') ? website.trim() : `https://${website.trim()}`)
      } catch {
        setValidationError('El sitio web debe ser una URL válida')
        return false
      }
    }

    setValidationError(null)
    return true
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()

    if (!validate()) {
      return
    }

    setIsSubmitting(true)

    try {
      const data: locationApi.LocationCreateData | locationApi.LocationUpdateData = {
        name: name.trim(),
        address: address.trim() || null,
        website: website.trim() || null,
      }

      if (isEditMode && location) {
        const response = await locationApi.updateLocation(location.id, data)
        showSuccess(response.message || 'Ubicación actualizada exitosamente')
      } else {
        const response = await locationApi.createLocation(companyId, data as locationApi.LocationCreateData)
        showSuccess(response.message || 'Ubicación creada exitosamente')
      }

      onSuccess()
    } catch (err: unknown) {
      console.error('Location form error:', err)
      const error = err as {
        response?: { data?: { detail?: string; message?: string } }
        message?: string
      }
      const errorMessage =
        error?.response?.data?.detail ||
        error?.response?.data?.message ||
        error?.message ||
        (isEditMode ? 'Error al actualizar ubicación' : 'Error al crear ubicación')
      showError(errorMessage)
    } finally {
      setIsSubmitting(false)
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
          role="dialog"
          aria-modal="true"
          aria-labelledby="modal-title"
        >
          {/* Header */}
          <div className="px-6 py-4 border-b border-gray-200">
            <div className="flex items-center justify-between">
              <h2 id="modal-title" className="text-lg font-semibold text-gray-900">
                {isEditMode ? 'Editar Ubicación' : 'Nueva Ubicación'}
              </h2>
              <button
                onClick={onClose}
                className="text-gray-400 hover:text-gray-600 transition-colors"
                aria-label="Cerrar modal"
              >
                <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>
          </div>

          {/* Body */}
          <form onSubmit={handleSubmit} className="px-6 py-4 space-y-4">
            {/* Validation Error */}
            {validationError && (
              <div className="p-3 bg-red-50 border border-red-200 rounded-md text-sm text-red-700">
                {validationError}
              </div>
            )}

            {/* Name Field */}
            <div>
              <label htmlFor="location-name" className="block text-sm font-medium text-gray-700 mb-1">
                Nombre <span className="text-red-500">*</span>
              </label>
              <input
                type="text"
                id="location-name"
                value={name}
                onChange={(e) => setName(e.target.value)}
                disabled={isSubmitting}
                className="w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:ring-sky-500 focus:border-sky-500 disabled:bg-gray-100"
                placeholder="Ej: Sucursal Las Condes"
                maxLength={255}
                required
              />
            </div>

            {/* Address Field */}
            <div>
              <label htmlFor="location-address" className="block text-sm font-medium text-gray-700 mb-1">
                Dirección
              </label>
              <textarea
                id="location-address"
                value={address}
                onChange={(e) => setAddress(e.target.value)}
                disabled={isSubmitting}
                rows={2}
                className="w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:ring-sky-500 focus:border-sky-500 disabled:bg-gray-100"
                placeholder="Ej: Av. Las Condes 456, Las Condes"
              />
              <p className="mt-1 text-xs text-gray-500">
                Para tiendas físicas
              </p>
            </div>

            {/* Website Field */}
            <div>
              <label htmlFor="location-website" className="block text-sm font-medium text-gray-700 mb-1">
                Sitio Web
              </label>
              <input
                type="text"
                id="location-website"
                value={website}
                onChange={(e) => setWebsite(e.target.value)}
                disabled={isSubmitting}
                className="w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:ring-sky-500 focus:border-sky-500 disabled:bg-gray-100"
                placeholder="Ej: https://tienda.ejemplo.com"
                maxLength={255}
              />
              <p className="mt-1 text-xs text-gray-500">
                Para negocios online
              </p>
            </div>

            {/* Help Text */}
            <div className="p-3 bg-blue-50 border border-blue-200 rounded-md">
              <p className="text-xs text-blue-700">
                <strong>Nota:</strong> Debes proporcionar al menos una dirección o sitio web.
              </p>
            </div>

            {/* Footer */}
            <div className="flex justify-end gap-3 pt-4">
              <Button
                type="button"
                onClick={onClose}
                variant="outline"
                disabled={isSubmitting}
              >
                Cancelar
              </Button>
              <Button
                type="submit"
                variant="primary"
                loading={isSubmitting}
                disabled={isSubmitting}
              >
                {isEditMode ? 'Guardar Cambios' : 'Crear Ubicación'}
              </Button>
            </div>
          </form>
        </div>
      </div>
    </>
  )
}
