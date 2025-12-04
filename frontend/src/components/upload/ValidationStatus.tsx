/**
 * ValidationStatus Component
 * Story 4.4 - AC#9: Real-time validation status display
 *
 * Shows validation progress, results, and error/warning counts.
 * Includes animated progress bar and status indicators.
 */

import { CheckCircle, XCircle, AlertTriangle, Loader2, FileWarning } from 'lucide-react'
import type { ValidationResult } from '../../types/column-mapping'

export type ValidationState = 'idle' | 'validating' | 'success' | 'error'

interface ValidationStatusProps {
  state: ValidationState
  result: ValidationResult | null
  progress?: number // Optional progress percentage (0-100)
  onRetry?: () => void
}

export function ValidationStatus({
  state,
  result,
  progress = 0,
  onRetry,
}: ValidationStatusProps) {
  // Render idle state
  if (state === 'idle') {
    return null
  }

  // Render validating state with progress
  if (state === 'validating') {
    return (
      <div className="rounded-lg border border-blue-200 bg-blue-50 p-4" data-testid="validation-status-validating">
        <div className="flex items-center gap-3">
          <Loader2 className="h-5 w-5 animate-spin text-blue-600" />
          <div className="flex-1">
            <p className="font-medium text-blue-900">Validando archivo CSV...</p>
            <p className="text-sm text-blue-700">
              Verificando formato de datos y buscando errores
            </p>
          </div>
        </div>

        {/* Progress bar */}
        <div className="mt-3">
          <div className="flex justify-between text-xs text-blue-700 mb-1">
            <span>Progreso</span>
            <span>{Math.round(progress)}%</span>
          </div>
          <div className="h-2 bg-blue-200 rounded-full overflow-hidden">
            <div
              className="h-full bg-blue-600 transition-all duration-300 ease-out"
              style={{ width: `${progress}%` }}
              role="progressbar"
              aria-valuenow={progress}
              aria-valuemin={0}
              aria-valuemax={100}
            />
          </div>
        </div>
      </div>
    )
  }

  // Render success state
  if (state === 'success' && result) {
    const hasWarnings = result.warning_count > 0

    return (
      <div
        className={`rounded-lg border p-4 ${
          hasWarnings
            ? 'border-yellow-200 bg-yellow-50'
            : 'border-green-200 bg-green-50'
        }`}
        data-testid="validation-status-success"
      >
        <div className="flex items-start gap-3">
          {hasWarnings ? (
            <AlertTriangle className="h-5 w-5 text-yellow-600 mt-0.5" />
          ) : (
            <CheckCircle className="h-5 w-5 text-green-600 mt-0.5" />
          )}
          <div className="flex-1">
            <p className={`font-medium ${hasWarnings ? 'text-yellow-900' : 'text-green-900'}`}>
              {hasWarnings
                ? 'Validación completada con advertencias'
                : 'Validación exitosa'}
            </p>
            <div className="mt-2 grid grid-cols-2 gap-4 text-sm">
              <div>
                <span className={hasWarnings ? 'text-yellow-700' : 'text-green-700'}>
                  Filas totales:
                </span>{' '}
                <span className="font-medium">{result.total_rows.toLocaleString('es-CL')}</span>
              </div>
              <div>
                <span className={hasWarnings ? 'text-yellow-700' : 'text-green-700'}>
                  Filas válidas:
                </span>{' '}
                <span className="font-medium">{result.valid_rows.toLocaleString('es-CL')}</span>
              </div>
              {hasWarnings && (
                <div className="col-span-2">
                  <span className="text-yellow-700">Advertencias:</span>{' '}
                  <span className="font-medium text-yellow-800">
                    {result.warning_count.toLocaleString('es-CL')}
                  </span>
                  <span className="text-yellow-600 text-xs ml-2">
                    (campos opcionales)
                  </span>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    )
  }

  // Render error state
  if (state === 'error' && result) {
    return (
      <div
        className="rounded-lg border border-red-200 bg-red-50 p-4"
        data-testid="validation-status-error"
      >
        <div className="flex items-start gap-3">
          <XCircle className="h-5 w-5 text-red-600 mt-0.5" />
          <div className="flex-1">
            <p className="font-medium text-red-900">
              Se encontraron errores de validación
            </p>
            <div className="mt-2 grid grid-cols-2 gap-4 text-sm">
              <div>
                <span className="text-red-700">Filas totales:</span>{' '}
                <span className="font-medium">{result.total_rows.toLocaleString('es-CL')}</span>
              </div>
              <div>
                <span className="text-red-700">Filas con errores:</span>{' '}
                <span className="font-medium text-red-800">
                  {(result.total_rows - result.valid_rows).toLocaleString('es-CL')}
                </span>
              </div>
              <div>
                <span className="text-red-700">Total errores:</span>{' '}
                <span className="font-medium text-red-800">
                  {result.error_count.toLocaleString('es-CL')}
                </span>
              </div>
              {result.warning_count > 0 && (
                <div>
                  <span className="text-red-700">Advertencias:</span>{' '}
                  <span className="font-medium text-yellow-700">
                    {result.warning_count.toLocaleString('es-CL')}
                  </span>
                </div>
              )}
            </div>

            {/* Retry button */}
            {onRetry && (
              <div className="mt-4">
                <button
                  onClick={onRetry}
                  className="text-sm font-medium text-red-700 hover:text-red-800 underline"
                >
                  Corregir archivo y volver a validar
                </button>
              </div>
            )}
          </div>
        </div>
      </div>
    )
  }

  // Fallback - no result
  if (state === 'error' && !result) {
    return (
      <div
        className="rounded-lg border border-red-200 bg-red-50 p-4"
        data-testid="validation-status-error"
      >
        <div className="flex items-center gap-3">
          <FileWarning className="h-5 w-5 text-red-600" />
          <div>
            <p className="font-medium text-red-900">
              Error al validar el archivo
            </p>
            <p className="text-sm text-red-700">
              No se pudo completar la validación. Por favor intente nuevamente.
            </p>
            {onRetry && (
              <button
                onClick={onRetry}
                className="mt-2 text-sm font-medium text-red-700 hover:text-red-800 underline"
              >
                Reintentar validación
              </button>
            )}
          </div>
        </div>
      </div>
    )
  }

  return null
}

/**
 * ValidationSummaryBadge - Compact validation result indicator
 * Use in headers or compact views
 */
interface ValidationSummaryBadgeProps {
  result: ValidationResult | null
  size?: 'sm' | 'md'
}

export function ValidationSummaryBadge({
  result,
  size = 'md',
}: ValidationSummaryBadgeProps) {
  if (!result) return null

  const iconSize = size === 'sm' ? 'h-4 w-4' : 'h-5 w-5'
  const textSize = size === 'sm' ? 'text-xs' : 'text-sm'

  if (result.is_valid && result.warning_count === 0) {
    return (
      <span className={`inline-flex items-center gap-1 text-green-700 ${textSize}`}>
        <CheckCircle className={iconSize} />
        <span>Válido</span>
      </span>
    )
  }

  if (result.is_valid && result.warning_count > 0) {
    return (
      <span className={`inline-flex items-center gap-1 text-yellow-700 ${textSize}`}>
        <AlertTriangle className={iconSize} />
        <span>{result.warning_count} advertencias</span>
      </span>
    )
  }

  return (
    <span className={`inline-flex items-center gap-1 text-red-700 ${textSize}`}>
      <XCircle className={iconSize} />
      <span>{result.error_count} errores</span>
    </span>
  )
}
