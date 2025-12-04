/**
 * Format Detection Display Component
 * Story 4.2 - Task 3.6 (Enhanced in Story 4-10)
 * Displays detected Chilean POS system, number format, and date format
 * Implements AC#7 (format detection display with confidence and badge)
 * Story 4-10: Uses POSBadge component for system-specific branding
 */

import type { FormatDetectionResult } from '../../types/column-mapping'
import { POSBadge } from './POSBadge'

interface FormatDetectionDisplayProps {
  formatDetection: FormatDetectionResult
}

export function FormatDetectionDisplay({ formatDetection }: FormatDetectionDisplayProps) {
  const {
    detected_pos_system,
    pos_badge_eligible,
    number_format,
    number_confidence,
    date_format,
    date_confidence,
  } = formatDetection

  // Example formats
  const numberExample = number_format === 'chilean' ? '1.234,56' : '1,234.56'
  const dateExample =
    date_format === 'DD/MM/YYYY'
      ? '31/12/2025'
      : date_format === 'YYYY-MM-DD'
        ? '2025-12-31'
        : '12/31/2025'

  return (
    <div className="space-y-4">
      {/* Chilean POS Badge (AC#7: badge if eligible) - Story 4-10: Enhanced with POSBadge */}
      {pos_badge_eligible && detected_pos_system && (
        <POSBadge
          posSystem={detected_pos_system}
          isVerified={true}
          size="lg"
          variant="full"
          showDescription={true}
        />
      )}

      {/* Format Detection Info */}
      <div className="bg-gray-50 border border-gray-200 rounded-lg p-4">
        <h4 className="text-sm font-semibold text-gray-900 mb-3">
          Formatos Detectados (AC#7)
        </h4>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {/* Number Format */}
          <div>
            <div className="flex items-center gap-2 mb-2">
              <span className="text-sm font-medium text-gray-700">
                Formato de Números:
              </span>
              <span
                className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium ${
                  number_confidence === 'high'
                    ? 'bg-green-100 text-green-800'
                    : number_confidence === 'medium'
                      ? 'bg-yellow-100 text-yellow-800'
                      : 'bg-gray-100 text-gray-600'
                }`}
              >
                {number_confidence === 'high'
                  ? 'Alta confianza'
                  : number_confidence === 'medium'
                    ? 'Confianza media'
                    : 'Baja confianza'}
              </span>
            </div>
            <p className="text-sm text-gray-900">
              {number_format === 'chilean' ? 'Chileno' : 'US/Internacional'}
            </p>
            <p className="text-xs text-gray-500 mt-1">Ejemplo: {numberExample}</p>
          </div>

          {/* Date Format */}
          <div>
            <div className="flex items-center gap-2 mb-2">
              <span className="text-sm font-medium text-gray-700">Formato de Fechas:</span>
              <span
                className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium ${
                  date_confidence === 'high'
                    ? 'bg-green-100 text-green-800'
                    : date_confidence === 'medium'
                      ? 'bg-yellow-100 text-yellow-800'
                      : 'bg-gray-100 text-gray-600'
                }`}
              >
                {date_confidence === 'high'
                  ? 'Alta confianza'
                  : date_confidence === 'medium'
                    ? 'Confianza media'
                    : 'Baja confianza'}
              </span>
            </div>
            <p className="text-sm text-gray-900">{date_format}</p>
            <p className="text-xs text-gray-500 mt-1">Ejemplo: {dateExample}</p>
          </div>
        </div>

        {/* Generic Chilean format (not verified POS) - Story 4-10: AC#4 Enhanced */}
        {!pos_badge_eligible && detected_pos_system === 'generic_chilean' && (
          <div className="mt-3 pt-3 border-t border-gray-200">
            <POSBadge
              posSystem="generic_chilean"
              isVerified={false}
              size="sm"
              variant="compact"
              showDescription={false}
              className="mb-2"
            />
            <p className="text-xs text-gray-600">
              Se detectó formato chileno genérico. Si usas un sistema POS específico,
              verifica el mapeo de columnas manualmente.
            </p>
          </div>
        )}
      </div>
    </div>
  )
}
