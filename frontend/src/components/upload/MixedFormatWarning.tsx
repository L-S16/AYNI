/**
 * Mixed Format Warning Component
 * Story 4.3 - Task 8: Warning UI for inconsistent formats
 *
 * Displays a warning dialog when mixed number formats are detected
 * within a single column (e.g., both Chilean and US formats present).
 */

import React, { useState } from 'react';
import { AlertTriangle, X } from 'lucide-react';
import type { FormatWarning } from '../../api/format';

interface MixedFormatWarningProps {
  warning: FormatWarning;
  onAcknowledge: () => void;
  onCancel: () => void;
}

export const MixedFormatWarning: React.FC<MixedFormatWarningProps> = ({
  warning,
  onAcknowledge,
  onCancel,
}) => {
  const [acknowledged, setAcknowledged] = useState(false);

  const handleProceed = () => {
    if (acknowledged) {
      onAcknowledge();
    }
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-white rounded-lg shadow-xl max-w-md w-full mx-4">
        {/* Header */}
        <div className="flex items-start justify-between p-4 border-b border-amber-200 bg-amber-50">
          <div className="flex items-center gap-3">
            <div className="flex-shrink-0 w-10 h-10 bg-amber-100 rounded-full flex items-center justify-center">
              <AlertTriangle className="w-6 h-6 text-amber-600" />
            </div>
            <div>
              <h2 className="text-lg font-semibold text-amber-900">
                Formato Mixto Detectado
              </h2>
              <p className="text-sm text-amber-700">Formato de datos inconsistente</p>
            </div>
          </div>
          <button
            onClick={onCancel}
            className="text-amber-600 hover:text-amber-800 transition-colors"
            aria-label="Cerrar"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="p-4 space-y-4">
          <div>
            <p className="text-sm text-gray-700 font-medium mb-2">Columna afectada:</p>
            <div className="bg-gray-50 border border-gray-200 rounded px-3 py-2 font-mono text-sm text-gray-900">
              {warning.column}
            </div>
          </div>

          <div>
            <p className="text-sm text-gray-700">{warning.message}</p>
          </div>

          {/* Only show rows section if rows are provided */}
          {warning.rows && warning.rows.length > 0 && (
            <div>
              <p className="text-sm text-gray-700 font-medium mb-2">
                Filas de ejemplo con diferentes formatos:
              </p>
              <div className="bg-amber-50 border border-amber-200 rounded px-3 py-2 space-y-1">
                {warning.rows.slice(0, 5).map((row) => (
                  <div key={row} className="text-xs text-amber-800">
                    Fila {row}
                  </div>
                ))}
                {warning.rows.length > 5 && (
                  <div className="text-xs text-amber-600 italic">
                    ...y {warning.rows.length - 5} filas más
                  </div>
                )}
              </div>
            </div>
          )}

          <div className="bg-blue-50 border border-blue-200 rounded-lg p-3">
            <p className="text-sm text-blue-900 font-medium mb-2">
              Acción Recomendada:
            </p>
            <ul className="text-sm text-blue-800 space-y-1 list-disc list-inside">
              <li>Revise el archivo CSV original para inconsistencias de formato</li>
              <li>Estandarice todos los valores en esta columna a un solo formato</li>
              <li>Vuelva a subir el archivo corregido</li>
            </ul>
          </div>

          <div className="pt-2">
            <label className="flex items-start gap-2 cursor-pointer group">
              <input
                type="checkbox"
                checked={acknowledged}
                onChange={(e) => setAcknowledged(e.target.checked)}
                className="mt-0.5 w-4 h-4 text-amber-600 border-gray-300 rounded focus:ring-2 focus:ring-amber-500"
              />
              <span className="text-sm text-gray-700 group-hover:text-gray-900">
                Entiendo que hay inconsistencias de formato en esta columna
                y acepto que el procesamiento puede producir resultados inesperados.
              </span>
            </label>
          </div>
        </div>

        {/* Footer */}
        <div className="flex items-center justify-end gap-3 p-4 border-t border-gray-200 bg-gray-50">
          <button
            onClick={onCancel}
            className="px-4 py-2 text-sm font-medium text-gray-700 hover:text-gray-900 hover:bg-gray-100 rounded-md transition-colors"
          >
            Cancelar
          </button>
          <button
            onClick={handleProceed}
            disabled={!acknowledged}
            className={`px-4 py-2 text-sm font-medium rounded-md transition-colors ${
              acknowledged
                ? 'bg-amber-600 text-white hover:bg-amber-700'
                : 'bg-gray-300 text-gray-500 cursor-not-allowed'
            }`}
          >
            Continuar de Todos Modos
          </button>
        </div>
      </div>
    </div>
  );
};
