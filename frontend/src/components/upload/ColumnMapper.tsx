/**
 * ColumnMapper Component - Map CSV columns to system columns
 * Story 4.2 - Task 3.5
 * Implements AC#9-16 (column mapping interface with confidence badges)
 * Story 4.2 - Dynamic Validation: Real-time validation on mapping changes
 */

import { useState, useEffect } from 'react'
import type {
  ColumnMappingSuggestion,
  SystemColumn,
  ColumnMapping,
  ConfidenceLevel,
  ColumnValidationResult,
} from '../../types/column-mapping'
import { SYSTEM_COLUMN_METADATA, REQUIRED_COLUMNS } from '../../types/column-mapping'
import { validateColumnMapping } from '../../api/data'

interface ColumnMapperProps {
  csvColumns: string[]
  suggestions: ColumnMappingSuggestion[]
  previewRows: Record<string, string>[] // Add preview rows to extract sample values
  onMappingChange: (mapping: ColumnMapping) => void
}

// Confidence badge colors
const confidenceBadgeStyles: Record<ConfidenceLevel, string> = {
  high: 'bg-green-100 text-green-800 border-green-300',
  medium: 'bg-yellow-100 text-yellow-800 border-yellow-300',
  low: 'bg-gray-100 text-gray-600 border-gray-300',
}

const confidenceLabels: Record<ConfidenceLevel, string> = {
  high: 'Alta confianza',
  medium: 'Confianza media',
  low: 'Baja confianza',
}

export function ColumnMapper({
  csvColumns,
  suggestions,
  previewRows,
  onMappingChange,
}: ColumnMapperProps) {
  // Initialize mapping from suggestions (AC#11: auto-detected mappings pre-filled)
  const [mapping, setMapping] = useState<ColumnMapping>(() => {
    const initialMapping: ColumnMapping = {}
    for (const suggestion of suggestions) {
      initialMapping[suggestion.csv_column] = suggestion.system_column
    }
    return initialMapping
  })

  // Track which columns have been manually changed
  const [manuallyChanged, setManuallyChanged] = useState<Set<string>>(new Set())

  // Track validation results for each CSV column (Story 4.2 - Dynamic Validation)
  const [validationResults, setValidationResults] = useState<
    Record<string, ColumnValidationResult | null>
  >({})

  // Track columns that are currently being validated
  const [validating, setValidating] = useState<Set<string>>(new Set())

  // Notify parent of mapping changes
  useEffect(() => {
    onMappingChange(mapping)
  }, [mapping, onMappingChange])

  // Get suggestion for a CSV column
  const getSuggestion = (csvColumn: string): ColumnMappingSuggestion | undefined => {
    return suggestions.find((s) => s.csv_column === csvColumn)
  }

  // Extract sample values from preview rows for any column
  const getSampleValues = (csvColumn: string): string[] => {
    const samples: string[] = []
    for (const row of previewRows) {
      if (csvColumn in row && row[csvColumn]) {
        const value = row[csvColumn].trim()
        if (value) {
          samples.push(value)
          if (samples.length >= 3) break
        }
      }
    }
    return samples
  }

  // Check if all required columns are mapped (AC#15)
  const areRequiredColumnsMapped = (): boolean => {
    const mappedSystemColumns = new Set(Object.values(mapping).filter(Boolean))
    return REQUIRED_COLUMNS.every((col) => mappedSystemColumns.has(col))
  }

  // Get unmapped required columns
  const getUnmappedRequired = (): SystemColumn[] => {
    const mappedSystemColumns = new Set(Object.values(mapping).filter(Boolean))
    return REQUIRED_COLUMNS.filter((col) => !mappedSystemColumns.has(col))
  }

  // Check if a system column is already mapped to a different CSV column
  const isSystemColumnMapped = (systemColumn: SystemColumn, currentCsvColumn: string): boolean => {
    return Object.entries(mapping).some(
      ([csvCol, sysCol]) => csvCol !== currentCsvColumn && sysCol === systemColumn
    )
  }

  // Validate a column mapping (Story 4.2 - Dynamic Validation)
  const validateMapping = async (csvColumn: string, systemColumn: SystemColumn) => {
    // Get sample values from CSV
    const sampleValues = getSampleValues(csvColumn)
    if (sampleValues.length === 0) {
      setValidationResults((prev) => ({
        ...prev,
        [csvColumn]: {
          confidence: null,
          reason: 'Sin datos para validar',
          expected_format: 'N/A',
          expected_example: 'N/A',
          is_valid: false,
        },
      }))
      return
    }

    // Mark as validating
    setValidating((prev) => new Set(prev).add(csvColumn))

    try {
      const result = await validateColumnMapping({
        system_column: systemColumn,
        sample_values: sampleValues.slice(0, 5), // Send up to 5 samples
      })

      setValidationResults((prev) => ({
        ...prev,
        [csvColumn]: result,
      }))
    } catch (error) {
      console.error('Validation error:', error)
      setValidationResults((prev) => ({
        ...prev,
        [csvColumn]: {
          confidence: null,
          reason: 'Error al validar',
          expected_format: 'N/A',
          expected_example: 'N/A',
          is_valid: false,
        },
      }))
    } finally {
      setValidating((prev) => {
        const next = new Set(prev)
        next.delete(csvColumn)
        return next
      })
    }
  }

  // Handle dropdown change
  const handleMappingChange = async (csvColumn: string, systemColumn: SystemColumn | null) => {
    // Check if this system column is already mapped to another CSV column
    if (systemColumn) {
      const alreadyMappedTo = Object.entries(mapping).find(
        ([otherCsvCol, mappedSysCol]) =>
          otherCsvCol !== csvColumn && mappedSysCol === systemColumn
      )

      if (alreadyMappedTo) {
        // Clear the previous mapping to this system column
        setMapping((prev) => ({
          ...prev,
          [alreadyMappedTo[0]]: null, // Clear the old mapping
          [csvColumn]: systemColumn,   // Set the new mapping
        }))

        // Clear validation for the previously mapped column
        setValidationResults((prev) => ({
          ...prev,
          [alreadyMappedTo[0]]: null,
          [csvColumn]: null,
        }))
      } else {
        // Normal update
        setMapping((prev) => ({
          ...prev,
          [csvColumn]: systemColumn,
        }))

        // Clear validation result before starting new validation
        setValidationResults((prev) => ({
          ...prev,
          [csvColumn]: null,
        }))
      }
    } else {
      // Unmapping
      setMapping((prev) => ({
        ...prev,
        [csvColumn]: systemColumn,
      }))

      // Clear validation if unmapped
      setValidationResults((prev) => ({
        ...prev,
        [csvColumn]: null,
      }))
    }

    setManuallyChanged((prev) => new Set(prev).add(csvColumn))

    // Trigger validation for the new mapping (Story 4.2 - Dynamic Validation)
    if (systemColumn) {
      await validateMapping(csvColumn, systemColumn)
    }
  }

  // AC#14: Validation shows required fields mapped (green), optional (blue), unmapped (gray)
  const getColumnStatus = (csvColumn: string) => {
    const systemColumn = mapping[csvColumn]
    if (!systemColumn) return 'unmapped'
    return REQUIRED_COLUMNS.includes(systemColumn) ? 'required' : 'optional'
  }

  const statusColors = {
    required: 'border-green-500 bg-green-50',
    optional: 'border-blue-500 bg-blue-50',
    unmapped: 'border-gray-300 bg-white',
  }

  const requiredColumnsInfo = areRequiredColumnsMapped() ? (
    <div className="flex items-center gap-2 text-sm text-green-700 bg-green-50 border border-green-200 rounded-lg p-3">
      <svg className="w-5 h-5" fill="currentColor" viewBox="0 0 20 20">
        <path
          fillRule="evenodd"
          d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
          clipRule="evenodd"
        />
      </svg>
      <span className="font-medium">Todas las columnas requeridas están mapeadas</span>
    </div>
  ) : (
    <div className="text-sm text-red-700 bg-red-50 border border-red-200 rounded-lg p-3">
      <p className="font-medium mb-1">Columnas requeridas faltantes:</p>
      <ul className="list-disc list-inside space-y-1">
        {getUnmappedRequired().map((col) => (
          <li key={col}>{SYSTEM_COLUMN_METADATA[col].label}</li>
        ))}
      </ul>
    </div>
  )

  return (
    <div className="space-y-6">
      {/* AC#9: Column mapping interface header */}
      <div>
        <h3 className="text-lg font-semibold text-gray-900 mb-2">
          Mapeo de Columnas (AC#9, AC#10)
        </h3>
        <p className="text-sm text-gray-600">
          Asocia las columnas de tu archivo CSV con las columnas del sistema. Las sugerencias con
          alta confianza están resaltadas en verde.
        </p>
      </div>

      {/* AC#14: Required columns validation */}
      {requiredColumnsInfo}

      {/* AC#9-13: Column mapping table */}
      <div className="border border-gray-200 rounded-lg overflow-hidden max-h-[600px] overflow-y-auto">
        <table className="min-w-full divide-y divide-gray-200">
          <thead className="bg-gray-50 sticky top-0 z-10 shadow-sm">
            <tr>
              <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                Columna CSV
              </th>
              <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                Mapear a
              </th>
              <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                Confianza
              </th>
              <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                Muestra de Valores
              </th>
            </tr>
          </thead>
          <tbody className="bg-white divide-y divide-gray-200">
            {csvColumns.map((csvColumn) => {
              const suggestion = getSuggestion(csvColumn)
              const status = getColumnStatus(csvColumn)
              const wasManuallyChanged = manuallyChanged.has(csvColumn)

              return (
                <tr key={csvColumn} className={`hover:bg-gray-50 border-l-4 ${statusColors[status]}`}>
                  {/* CSV Column Name */}
                  <td className="px-4 py-3 whitespace-nowrap text-sm font-medium text-gray-900">
                    {csvColumn}
                  </td>

                  {/* System Column Dropdown (AC#12: user can confirm or override) */}
                  <td className="px-4 py-3 whitespace-nowrap">
                    <select
                      value={mapping[csvColumn] || ''}
                      onChange={(e) =>
                        handleMappingChange(
                          csvColumn,
                          e.target.value ? (e.target.value as SystemColumn) : null
                        )
                      }
                      className="block w-full px-3 py-2 text-sm border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                    >
                      <option value="">-- No mapear --</option>
                      {/* Sort: available columns first, then already mapped ones */}
                      {Object.values(SYSTEM_COLUMN_METADATA)
                        .map((meta) => {
                          const isAlreadyMapped = isSystemColumnMapped(meta.name, csvColumn)
                          const isMappedHere = mapping[csvColumn] === meta.name
                          return {
                            meta,
                            isAlreadyMapped,
                            isMappedHere,
                            sortKey: isAlreadyMapped && !isMappedHere ? 1 : 0, // Available first (0), mapped last (1)
                          }
                        })
                        .sort((a, b) => a.sortKey - b.sortKey)
                        .map(({ meta, isAlreadyMapped, isMappedHere }) => (
                          <option
                            key={meta.name}
                            value={meta.name}
                            disabled={isAlreadyMapped && !isMappedHere}
                          >
                            {meta.label} {meta.required ? '(Requerido)' : '(Opcional)'}
                            {isAlreadyMapped && !isMappedHere ? ' - Ya mapeado' : ''}
                          </option>
                        ))}
                    </select>
                    {/* AC#11: Show if auto-detected */}
                    {suggestion && !wasManuallyChanged && (
                      <p className="mt-1 text-xs text-gray-500">Auto-detectado: {suggestion.reason}</p>
                    )}
                  </td>

                  {/* AC#11: Confidence Badge - Story 4.2 Dynamic Validation */}
                  <td className="px-4 py-3 whitespace-nowrap">
                    {(() => {
                      const validationResult = validationResults[csvColumn]
                      const isValidating = validating.has(csvColumn)
                      const currentMapping = mapping[csvColumn]

                      // Show loading state while validating
                      if (isValidating) {
                        return (
                          <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border bg-gray-100 text-gray-600 border-gray-300">
                            <svg
                              className="animate-spin -ml-1 mr-2 h-3 w-3 text-gray-600"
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
                              ></circle>
                              <path
                                className="opacity-75"
                                fill="currentColor"
                                d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                              ></path>
                            </svg>
                            Validando...
                          </span>
                        )
                      }

                      // Show validation result if manually changed and validated (and has current mapping)
                      if (wasManuallyChanged && validationResult && currentMapping) {
                        if (!validationResult.is_valid) {
                          return (
                            <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border bg-red-50 text-red-700 border-red-300">
                              Error de validación
                            </span>
                          )
                        }
                        if (validationResult.confidence) {
                          return (
                            <span
                              className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${confidenceBadgeStyles[validationResult.confidence]}`}
                            >
                              {confidenceLabels[validationResult.confidence]}
                            </span>
                          )
                        }
                      }

                      // Show original suggestion if not manually changed
                      if (suggestion && !wasManuallyChanged) {
                        return (
                          <span
                            className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${confidenceBadgeStyles[suggestion.confidence]}`}
                          >
                            {confidenceLabels[suggestion.confidence]}
                          </span>
                        )
                      }

                      return null
                    })()}
                  </td>

                  {/* AC#13: Sample Values - Story 4.2 Dynamic Validation: Show expected vs actual */}
                  <td className="px-4 py-3 text-sm text-gray-600">
                    {(() => {
                      const sampleValues = getSampleValues(csvColumn)
                      const validationResult = validationResults[csvColumn]
                      const currentMapping = mapping[csvColumn]
                      const isValidating = validating.has(csvColumn)

                      // Show validation result details if available (manually changed and has current mapping)
                      if (wasManuallyChanged && validationResult && currentMapping && !isValidating) {
                        return (
                          <div className="space-y-2">
                            {/* Expected format info */}
                            <div className="bg-blue-50 border border-blue-200 rounded px-2 py-1.5">
                              <p className="text-xs font-semibold text-blue-900 mb-0.5">
                                Formato esperado:
                              </p>
                              <p className="text-xs text-blue-700">{validationResult.expected_format}</p>
                              <p className="text-xs text-blue-600 italic mt-0.5">
                                Ej: {validationResult.expected_example}
                              </p>
                            </div>

                            {/* Actual CSV values */}
                            <div
                              className={`border rounded px-2 py-1.5 ${
                                validationResult.is_valid
                                  ? 'bg-green-50 border-green-200'
                                  : 'bg-red-50 border-red-200'
                              }`}
                            >
                              <p
                                className={`text-xs font-semibold mb-0.5 ${
                                  validationResult.is_valid ? 'text-green-900' : 'text-red-900'
                                }`}
                              >
                                Valores del CSV:
                              </p>
                              {sampleValues.length > 0 ? (
                                sampleValues.slice(0, 3).map((value, idx) => (
                                  <div
                                    key={idx}
                                    className={`text-xs truncate max-w-xs ${
                                      validationResult.is_valid ? 'text-green-700' : 'text-red-700'
                                    }`}
                                    title={value}
                                  >
                                    {value}
                                  </div>
                                ))
                              ) : (
                                <span className="text-xs text-gray-400 italic">Sin datos</span>
                              )}
                            </div>

                            {/* Validation reason */}
                            <p
                              className={`text-xs italic ${
                                validationResult.is_valid ? 'text-green-600' : 'text-red-600'
                              }`}
                            >
                              {validationResult.reason}
                            </p>
                          </div>
                        )
                      }

                      // Show simple CSV values if not manually changed
                      if (sampleValues.length > 0) {
                        return (
                          <div className="space-y-1">
                            {sampleValues.slice(0, 3).map((value, idx) => (
                              <div key={idx} className="truncate max-w-xs" title={value}>
                                {value}
                              </div>
                            ))}
                          </div>
                        )
                      }

                      return <span className="text-gray-400 text-xs italic">Sin datos</span>
                    })()}
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>

      {/* AC#16: Save mapping as template (placeholder for now - Task 5) */}
      <div className="flex items-center gap-2 text-sm">
        <input
          type="checkbox"
          id="save-template"
          className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
        />
        <label htmlFor="save-template" className="text-gray-700">
          Guardar como plantilla para futuros archivos
        </label>
      </div>
    </div>
  )
}
