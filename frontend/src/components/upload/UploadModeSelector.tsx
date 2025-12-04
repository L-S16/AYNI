/**
 * UploadModeSelector Component - Toggle between Replace and Append modes
 * Story 4.1 - Task 4.1
 * Implements AC#3 (mode selector: Replace or Append)
 */

import type { UploadMode } from '../../pages/Upload'

interface UploadModeSelectorProps {
  mode: UploadMode
  onChange: (mode: UploadMode) => void
}

export function UploadModeSelector({ mode, onChange }: UploadModeSelectorProps) {
  return (
    <div>
      <label className="block text-sm font-medium text-gray-700 mb-2">
        Modo de carga
      </label>

      <div className="grid grid-cols-2 gap-4">
        {/* Replace Mode */}
        <button
          type="button"
          data-mode="replace"
          tabIndex={0}
          onClick={() => onChange('replace')}
          className={`
            relative flex flex-col items-start p-4 border-2 rounded-lg transition-colors
            ${
              mode === 'replace'
                ? 'border-sky-500 bg-sky-50'
                : 'border-gray-200 hover:border-gray-300 bg-white'
            }
          `}
        >
          {/* Radio Indicator */}
          <div className="flex items-center w-full mb-2">
            <div
              className={`
                w-5 h-5 rounded-full border-2 flex items-center justify-center mr-3
                ${
                  mode === 'replace'
                    ? 'border-sky-500'
                    : 'border-gray-300'
                }
              `}
            >
              {mode === 'replace' && (
                <div className="w-3 h-3 rounded-full bg-sky-500" />
              )}
            </div>
            <span className="font-semibold text-gray-900">
              Reemplazar (Sobrescribir)
            </span>
          </div>

          {/* Description */}
          <p className="text-sm text-gray-600 ml-8">
            Elimina los datos existentes y carga los nuevos datos
          </p>

          {/* Warning Badge */}
          {mode === 'replace' && (
            <div className="mt-3 ml-8">
              <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-yellow-100 text-yellow-800">
                <svg
                  className="w-3 h-3 mr-1"
                  fill="currentColor"
                  viewBox="0 0 20 20"
                >
                  <path
                    fillRule="evenodd"
                    d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z"
                    clipRule="evenodd"
                  />
                </svg>
                Los datos actuales serán borrados
              </span>
            </div>
          )}
        </button>

        {/* Append Mode */}
        <button
          type="button"
          data-mode="append"
          tabIndex={0}
          onClick={() => onChange('append')}
          className={`
            relative flex flex-col items-start p-4 border-2 rounded-lg transition-colors
            ${
              mode === 'append'
                ? 'border-sky-500 bg-sky-50'
                : 'border-gray-200 hover:border-gray-300 bg-white'
            }
          `}
        >
          {/* Radio Indicator */}
          <div className="flex items-center w-full mb-2">
            <div
              className={`
                w-5 h-5 rounded-full border-2 flex items-center justify-center mr-3
                ${
                  mode === 'append'
                    ? 'border-sky-500'
                    : 'border-gray-300'
                }
              `}
            >
              {mode === 'append' && (
                <div className="w-3 h-3 rounded-full bg-sky-500" />
              )}
            </div>
            <span className="font-semibold text-gray-900">
              Agregar (Añadir)
            </span>
          </div>

          {/* Description */}
          <p className="text-sm text-gray-600 ml-8">
            Mantiene los datos existentes y agrega los nuevos datos
          </p>

          {/* Info Badge */}
          {mode === 'append' && (
            <div className="mt-3 ml-8">
              <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800">
                <svg
                  className="w-3 h-3 mr-1"
                  fill="currentColor"
                  viewBox="0 0 20 20"
                >
                  <path
                    fillRule="evenodd"
                    d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z"
                    clipRule="evenodd"
                  />
                </svg>
                Los datos actuales se conservan
              </span>
            </div>
          )}
        </button>
      </div>
    </div>
  )
}
