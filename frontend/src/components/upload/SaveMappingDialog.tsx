/**
 * SaveMappingDialog - Dialog for saving column mapping as a template
 * Story 4.9 - Task 5: AC#1, AC#2
 *
 * Features:
 * - Text input for template name
 * - Option to set as default for location
 * - Shows current detected POS system (if any)
 * - Save and Cancel buttons
 */

import { useState, useEffect, useRef } from 'react'
import { X, Save, Star } from 'lucide-react'
import { Button } from '../common/Button'

interface SaveMappingDialogProps {
  isOpen: boolean
  onClose: () => void
  onSave: (templateName: string, isDefault: boolean) => Promise<void>
  /** Suggested name based on file or existing template */
  suggestedName?: string
  /** Whether there's already a default template for this location */
  hasExistingDefault?: boolean
  /** Detected POS system from mapping analysis */
  detectedPosSystem?: string | null
  /** Whether the save operation is in progress */
  isSaving?: boolean
}

export function SaveMappingDialog({
  isOpen,
  onClose,
  onSave,
  suggestedName = '',
  hasExistingDefault = false,
  detectedPosSystem,
  isSaving = false,
}: SaveMappingDialogProps) {
  const [templateName, setTemplateName] = useState(suggestedName)
  const [isDefault, setIsDefault] = useState(!hasExistingDefault)
  const [error, setError] = useState<string | null>(null)
  const prevIsOpenRef = useRef(isOpen)

  // Update suggested name when dialog opens (track previous state to avoid re-renders)
  useEffect(() => {
    // Only reset when dialog transitions from closed to open
    if (isOpen && !prevIsOpenRef.current) {
      // Use setTimeout to avoid synchronous setState in effect
      const timer = setTimeout(() => {
        setTemplateName(suggestedName)
        setIsDefault(!hasExistingDefault)
        setError(null)
      }, 0)
      return () => clearTimeout(timer)
    }
    prevIsOpenRef.current = isOpen
  }, [isOpen, suggestedName, hasExistingDefault])

  const handleSave = async () => {
    // Validate name
    const trimmedName = templateName.trim()
    if (!trimmedName) {
      setError('Por favor ingresa un nombre para la plantilla')
      return
    }
    if (trimmedName.length < 3) {
      setError('El nombre debe tener al menos 3 caracteres')
      return
    }
    if (trimmedName.length > 100) {
      setError('El nombre no puede tener más de 100 caracteres')
      return
    }

    setError(null)
    try {
      await onSave(trimmedName, isDefault)
    } catch (err) {
      // Error is handled by parent, but if it's a duplicate name error, show it
      if (err instanceof Error && err.message.includes('existe')) {
        setError(err.message)
      }
    }
  }

  if (!isOpen) return null

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
      <div className="bg-white rounded-lg shadow-xl w-full max-w-md mx-4">
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b">
          <h2 className="text-lg font-semibold text-gray-900">
            Guardar Plantilla de Mapeo
          </h2>
          <button
            onClick={onClose}
            className="p-1 text-gray-400 hover:text-gray-600 rounded-full hover:bg-gray-100"
            disabled={isSaving}
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="p-4 space-y-4">
          {/* Template Name Input */}
          <div>
            <label
              htmlFor="template-name"
              className="block text-sm font-medium text-gray-700 mb-1"
            >
              Nombre de la plantilla
            </label>
            <input
              id="template-name"
              type="text"
              value={templateName}
              onChange={(e) => {
                setTemplateName(e.target.value)
                setError(null)
              }}
              placeholder="Ej: Defontana - Ventas Diarias"
              className={`w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 ${
                error ? 'border-red-300' : 'border-gray-300'
              }`}
              disabled={isSaving}
              autoFocus
            />
            {error && (
              <p className="mt-1 text-sm text-red-600">{error}</p>
            )}
          </div>

          {/* Set as Default Checkbox */}
          <div className="flex items-start gap-2">
            <input
              id="set-default"
              type="checkbox"
              checked={isDefault}
              onChange={(e) => setIsDefault(e.target.checked)}
              className="mt-1 rounded border-gray-300 text-blue-600 focus:ring-blue-500"
              disabled={isSaving}
            />
            <div>
              <label
                htmlFor="set-default"
                className="text-sm font-medium text-gray-700 flex items-center gap-1"
              >
                <Star className="w-4 h-4 text-yellow-500" />
                Usar como plantilla predeterminada
              </label>
              <p className="text-xs text-gray-500">
                Se aplicará automáticamente a archivos con columnas similares
                {hasExistingDefault && (
                  <span className="text-amber-600 block mt-1">
                    Nota: Esto reemplazará la plantilla predeterminada actual
                  </span>
                )}
              </p>
            </div>
          </div>

          {/* Detected POS System Info */}
          {detectedPosSystem && (
            <div className="p-3 bg-blue-50 rounded-lg">
              <p className="text-sm text-blue-800">
                <span className="font-medium">Sistema POS detectado: </span>
                <span className="capitalize">{detectedPosSystem}</span>
              </p>
              <p className="text-xs text-blue-600 mt-1">
                La plantilla se optimizará para este formato
              </p>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="flex items-center justify-end gap-3 p-4 border-t bg-gray-50 rounded-b-lg">
          <Button
            variant="secondary"
            onClick={onClose}
            disabled={isSaving}
          >
            Cancelar
          </Button>
          <Button
            variant="primary"
            onClick={handleSave}
            disabled={isSaving || !templateName.trim()}
          >
            {isSaving ? (
              <>
                <span className="animate-spin mr-2">
                  <svg className="w-4 h-4" viewBox="0 0 24 24">
                    <circle
                      className="opacity-25"
                      cx="12"
                      cy="12"
                      r="10"
                      stroke="currentColor"
                      strokeWidth="4"
                      fill="none"
                    />
                    <path
                      className="opacity-75"
                      fill="currentColor"
                      d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                    />
                  </svg>
                </span>
                Guardando...
              </>
            ) : (
              <>
                <Save className="w-4 h-4 mr-2" />
                Guardar Plantilla
              </>
            )}
          </Button>
        </div>
      </div>
    </div>
  )
}
