/**
 * ColumnMapper Component - Map CSV columns to system columns
 * Story 4.2 - Task 3.5
 * Implements AC#9-16 (column mapping interface with confidence badges)
 * Story 4.2 - Dynamic Validation: Real-time validation on mapping changes
 * Story 4.3 - Task 9: Integration with format detection
 *
 * NOTE: Validation and format detection are now done client-side for instant
 * feedback without backend API calls.
 */

import React, { useState, useEffect, useRef } from 'react'
import { ChevronDown, ChevronRight, Settings } from 'lucide-react'
import type {
  ColumnMappingSuggestion,
  SystemColumn,
  ColumnMapping,
  ColumnValidationResult,
  ConfidenceLevel,
} from '../../types/column-mapping'
import { SYSTEM_COLUMN_METADATA, REQUIRED_COLUMNS } from '../../types/column-mapping'
import type { FormatWarning } from '../../api/format'
import { FormatOverride } from './FormatOverride'
import { MixedFormatWarning } from './MixedFormatWarning'
import {
  validateColumnMapping as validateColumnMappingLocal,
  detectColumnFormat,
  type FormatDetectionResult,
} from '../../utils/columnValidator'

interface ColumnMapperProps {
  csvColumns: string[]
  suggestions: ColumnMappingSuggestion[]
  previewRows: Record<string, string>[] // Add preview rows to extract sample values
  // Smart-sampled rows with unambiguous dates for format detection
  sampledDateRows?: Record<string, string>[]
  // Initial mapping from parent (for persistence when navigating back)
  initialMapping?: ColumnMapping
  onMappingChange: (mapping: ColumnMapping) => void
  // Story 4.3: Format state lifted to parent for persistence when navigating back
  formatConfigs: Record<string, { numberFormat: string; dateFormat: string }>
  formatDetections: Record<string, FormatDetectionResult | null>
  onFormatConfigChange: (configs: Record<string, { numberFormat: string; dateFormat: string }>) => void
  onFormatDetectionChange: (detections: Record<string, FormatDetectionResult | null>) => void
  // Validation results lifted to parent for persistence
  validationResults: Record<string, ColumnValidationResult | null>
  onValidationResultsChange: (results: Record<string, ColumnValidationResult | null>) => void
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
  sampledDateRows,
  initialMapping,
  onMappingChange,
  formatConfigs,
  formatDetections,
  onFormatConfigChange,
  onFormatDetectionChange,
  validationResults,
  onValidationResultsChange,
}: ColumnMapperProps) {
  // Initialize mapping from parent's initialMapping if provided (for persistence when navigating back)
  // Otherwise, initialize from suggestions (AC#11: auto-detected mappings pre-filled)
  // Sort by confidence (high > medium > low) so higher confidence gets priority
  // Enforce uniqueness: each system column can only be mapped once (first match wins)
  const [mapping, setMapping] = useState<ColumnMapping>(() => {
    // If parent has a saved mapping with entries, use it
    if (initialMapping && Object.keys(initialMapping).length > 0) {
      return initialMapping
    }

    // Otherwise initialize from suggestions
    const newMapping: ColumnMapping = {}
    const usedSystemColumns = new Set<SystemColumn>()

    // Sort suggestions by confidence level (highest first)
    const confidenceOrder: Record<ConfidenceLevel, number> = { high: 0, medium: 1, low: 2 }
    const sortedSuggestions = [...suggestions].sort(
      (a, b) => confidenceOrder[a.confidence] - confidenceOrder[b.confidence]
    )

    for (const suggestion of sortedSuggestions) {
      // Only assign if this system column hasn't been used yet
      if (!usedSystemColumns.has(suggestion.system_column)) {
        newMapping[suggestion.csv_column] = suggestion.system_column
        usedSystemColumns.add(suggestion.system_column)
      }
    }
    return newMapping
  })

  // Track which columns have been manually changed
  const [manuallyChanged, setManuallyChanged] = useState<Set<string>>(new Set())

  // validationResults is now passed as prop from parent for persistence
  // Track columns that are currently being validated (local UI state only)
  // Note: setValidating will be used when async validation is implemented
  const [validating] = useState<Set<string>>(new Set())

  // Story 4.3 - Task 9: Format detection state (now lifted to parent for persistence)
  // formatConfigs and formatDetections are passed as props from Upload.tsx
  // Note: detectingFormats is no longer needed since client-side detection is instant
  const [activeWarning, setActiveWarning] = useState<FormatWarning | null>(null)
  // Track which format panels are expanded (collapsed by default after detection)
  const [expandedFormatPanels, setExpandedFormatPanels] = useState<Set<string>>(new Set())

  // Toggle format panel visibility
  const toggleFormatPanel = (csvColumn: string) => {
    setExpandedFormatPanels((prev) => {
      const next = new Set(prev)
      if (next.has(csvColumn)) {
        next.delete(csvColumn)
      } else {
        next.add(csvColumn)
      }
      return next
    })
  }

  // Ref to track if initial format detection has already run
  const hasRunInitialFormatDetection = useRef(false)

  // Notify parent of mapping changes
  useEffect(() => {
    onMappingChange(mapping)
  }, [mapping, onMappingChange])

  // Run initial format detection for auto-mapped date columns on mount
  // This ensures ambiguous date warnings show immediately
  // NOTE: We use a ref to prevent running detection multiple times, and we
  // include formatConfigs in dependencies to handle the race condition where
  // the parent's setFormatConfigs hasn't propagated yet on first render.
  useEffect(() => {
    // Skip if formatDetections already has entries (detection already done)
    if (Object.keys(formatDetections).length > 0) {
      hasRunInitialFormatDetection.current = true
      return
    }

    // Skip if formatConfigs has entries (template already applied format config)
    // This check handles the case where template settings were loaded from parent
    if (Object.keys(formatConfigs).length > 0) {
      hasRunInitialFormatDetection.current = true  // Mark as done so we don't run later
      return
    }

    // Skip if we've already run format detection (after checking for template config)
    // This ensures we wait for formatConfigs to propagate before deciding to run detection
    if (hasRunInitialFormatDetection.current) {
      return
    }

    // Mark as run to prevent duplicate detection
    hasRunInitialFormatDetection.current = true

    // Find all CSV columns mapped to date columns
    for (const [csvColumn, systemColumn] of Object.entries(mapping)) {
      if (systemColumn === 'in_dt') {
        // Extract sample values using sampledDateRows for date columns
        const rowsToUse = (sampledDateRows && sampledDateRows.length > 0)
          ? sampledDateRows
          : previewRows

        const sampleValues: string[] = []
        for (const row of rowsToUse.slice(0, 100)) {
          if (csvColumn in row && row[csvColumn]) {
            sampleValues.push(row[csvColumn])
          }
        }

        if (sampleValues.length > 0) {
          // Run client-side format detection
          const result = detectColumnFormat(sampleValues, csvColumn)

          // Update parent state
          onFormatDetectionChange({
            ...formatDetections,
            [csvColumn]: result,
          })

          // Initialize format config with detected values
          onFormatConfigChange({
            ...formatConfigs,
            [csvColumn]: {
              numberFormat: result.number_format,
              dateFormat: result.date_format,
            },
          })

          // Show warning if there are format issues (e.g., ambiguous dates)
          if (result.warnings.length > 0) {
            // Use setTimeout to avoid synchronous setState in effect
            setTimeout(() => setActiveWarning(result.warnings[0]), 0)
          }
        }
        break // Only process first date column
      }
    }
  // Include formatConfigs to handle async state propagation from parent
  }, [formatConfigs, formatDetections, mapping, onFormatConfigChange, onFormatDetectionChange, previewRows, sampledDateRows])

  // Get suggestion for a CSV column
  const getSuggestion = (csvColumn: string): ColumnMappingSuggestion | undefined => {
    return suggestions.find((s) => s.csv_column === csvColumn)
  }

  // Extract sample values from preview rows for any column
  // For numeric columns: show min, max, and a middle value to better demonstrate format
  // For date columns: use sampledDateRows (from backend) which contain unambiguous dates
  const getSampleValues = (csvColumn: string, systemColumn?: SystemColumn | null): string[] => {
    // Check if this is a date column that should use sampledDateRows
    const isDateColumn = systemColumn === 'in_dt'

    // Use sampledDateRows for date columns if available (contains unambiguous dates from backend)
    const rowsToUse = (isDateColumn && sampledDateRows && sampledDateRows.length > 0)
      ? sampledDateRows
      : previewRows

    // Collect all non-empty values
    const allValues: string[] = []
    for (const row of rowsToUse) {
      if (csvColumn in row && row[csvColumn]) {
        const value = row[csvColumn].trim()
        if (value) {
          allValues.push(value)
        }
      }
    }

    if (allValues.length === 0) return []

    if (isDateColumn && allValues.length >= 1) {
      // For date columns, find unambiguous dates where day > 12
      // This helps detect DD/MM/YYYY vs MM/DD/YYYY format issues early
      const unambiguousDates: string[] = []
      const ambiguousDates: string[] = []

      for (const val of allValues) {
        // Strip time component if present
        const datePart = val.split(' ')[0]
        // Check for slash-separated dates (DD/MM/YYYY or MM/DD/YYYY)
        const slashMatch = datePart.match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})/)
        if (slashMatch) {
          const first = parseInt(slashMatch[1], 10)
          const second = parseInt(slashMatch[2], 10)

          // If first number > 12, it MUST be DD/MM/YYYY (unambiguous day)
          // If second number > 12, it MUST be MM/DD/YYYY (unambiguous day in second position)
          if (first > 12 || second > 12) {
            if (unambiguousDates.length < 3) {
              // Add label to show which part is unambiguous
              if (first > 12) {
                unambiguousDates.push(`${val} (día=${first})`)
              } else {
                unambiguousDates.push(`${val} (día=${second})`)
              }
            }
          } else {
            ambiguousDates.push(val)
          }
        } else {
          // ISO format or other - just collect
          ambiguousDates.push(val)
        }

        // Stop if we have enough samples
        if (unambiguousDates.length >= 3) break
      }

      // Prioritize unambiguous dates, fill with ambiguous if needed
      const samples = [...unambiguousDates]
      for (const val of ambiguousDates) {
        if (samples.length >= 3) break
        samples.push(val)
      }

      return samples.slice(0, 3)
    }

    // Check if this is a numeric column that would benefit from min/max display
    const numericColumns: SystemColumn[] = [
      'in_quantity',
      'in_price_total',
      'in_cost_unit',
      'in_cost_total',
      'in_price_unit',
      'in_discount_total',
      'in_commission_total',
      'in_margin',
      'in_stock',
    ]

    const isNumericColumn = systemColumn && numericColumns.includes(systemColumn)

    if (isNumericColumn && allValues.length >= 3) {
      // Parse values to find min/max (handle both Chilean and US formats)
      const parseNumericValue = (val: string): number | null => {
        // Try Chilean format first (1.234,56 -> 1234.56)
        const chileanParsed = val.replace(/\./g, '').replace(',', '.')
        const chileanNum = parseFloat(chileanParsed)
        if (!isNaN(chileanNum)) return chileanNum

        // Try US format (1,234.56 -> 1234.56)
        const usParsed = val.replace(/,/g, '')
        const usNum = parseFloat(usParsed)
        if (!isNaN(usNum)) return usNum

        return null
      }

      // Find min, max, and a middle value
      let minVal = { str: allValues[0], num: parseNumericValue(allValues[0]) ?? Infinity }
      let maxVal = { str: allValues[0], num: parseNumericValue(allValues[0]) ?? -Infinity }

      for (const val of allValues) {
        const num = parseNumericValue(val)
        if (num !== null) {
          if (num < minVal.num) {
            minVal = { str: val, num }
          }
          if (num > maxVal.num) {
            maxVal = { str: val, num }
          }
        }
      }

      // If we found valid min/max and they're different, show them with a middle sample
      if (minVal.num !== Infinity && maxVal.num !== -Infinity && minVal.str !== maxVal.str) {
        // Find a value roughly in the middle (not min or max)
        const middleTarget = (minVal.num + maxVal.num) / 2
        let middleVal = { str: allValues[0], num: parseNumericValue(allValues[0]) ?? 0, diff: Infinity }

        for (const val of allValues) {
          const num = parseNumericValue(val)
          if (num !== null && val !== minVal.str && val !== maxVal.str) {
            const diff = Math.abs(num - middleTarget)
            if (diff < middleVal.diff) {
              middleVal = { str: val, num, diff }
            }
          }
        }

        // Return min, middle (if different), max - with labels
        const samples: string[] = []
        samples.push(`${minVal.str} (mín)`)
        if (middleVal.str !== minVal.str && middleVal.str !== maxVal.str && middleVal.diff !== Infinity) {
          samples.push(middleVal.str)
        }
        samples.push(`${maxVal.str} (máx)`)

        return samples.slice(0, 3)
      }
    }

    // Default behavior: return first 3 non-empty values
    return allValues.slice(0, 3)
  }

  // Story 4.3 - Task 9: Check if column needs format detection (numeric or date columns)
  const needsFormatDetection = (systemColumn: SystemColumn | null): boolean => {
    if (!systemColumn) return false
    const numericColumns: SystemColumn[] = [
      'in_quantity',
      'in_price_total',
      'in_cost_unit',
      'in_cost_total',
      'in_price_unit',
      'in_discount_total',
      'in_commission_total',
      'in_margin',
      'in_stock',
    ]
    const dateColumns: SystemColumn[] = ['in_dt']
    return numericColumns.includes(systemColumn) || dateColumns.includes(systemColumn)
  }

  // Story 4.3 - Task 9: Detect format for a column (CLIENT-SIDE - no backend call)
  const runFormatDetection = (csvColumn: string) => {
    // Check if this column is mapped to a date system column
    const systemColumn = mapping[csvColumn]
    const isDateColumn = systemColumn === 'in_dt'

    // Use sampledDateRows for date columns (contains unambiguous dates from backend)
    const rowsToUse = (isDateColumn && sampledDateRows && sampledDateRows.length > 0)
      ? sampledDateRows
      : previewRows

    // Extract sample values from appropriate rows
    const sampleValues: string[] = []
    for (const row of rowsToUse.slice(0, 100)) {
      if (csvColumn in row && row[csvColumn]) {
        sampleValues.push(row[csvColumn])
      }
    }

    if (sampleValues.length === 0) return

    // Run client-side format detection (instant, no async needed)
    const result = detectColumnFormat(sampleValues, csvColumn)

    // Update parent state (lifted for persistence)
    onFormatDetectionChange({
      ...formatDetections,
      [csvColumn]: result,
    })

    // Only initialize format config if NOT already set (e.g., from template)
    // This preserves template settings while still allowing detection for new columns
    if (!formatConfigs[csvColumn]) {
      onFormatConfigChange({
        ...formatConfigs,
        [csvColumn]: {
          numberFormat: result.number_format,
          dateFormat: result.date_format,
        },
      })
    }

    // Show warning if mixed formats detected
    if (result.warnings.length > 0) {
      setActiveWarning(result.warnings[0])
    }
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

  // Validate a column mapping (Story 4.2 - Dynamic Validation) - CLIENT-SIDE
  // Note: Currently unused - will be integrated with column selection
  // eslint-disable-next-line @typescript-eslint/no-unused-vars
  const _validateMapping = (csvColumn: string, systemColumn: SystemColumn) => {
    // Get sample values from CSV (pass null to get raw values without min/max labels)
    const sampleValues = getSampleValues(csvColumn, null)
    if (sampleValues.length === 0) {
      onValidationResultsChange({
        ...validationResults,
        [csvColumn]: {
          confidence: null,
          reason: 'Sin datos para validar',
          expected_format: 'N/A',
          expected_example: 'N/A',
          is_valid: false,
        },
      })
      return
    }

    // Get current format config (or defaults)
    const formatConfig = formatConfigs[csvColumn] || {
      numberFormat: 'chilean',
      dateFormat: 'DD/MM/YYYY',
    }

    // Run client-side validation (instant, no async needed)
    const result = validateColumnMappingLocal(
      systemColumn,
      sampleValues.slice(0, 10), // Use up to 10 samples
      formatConfig.numberFormat as 'chilean' | 'us',
      formatConfig.dateFormat as 'DD/MM/YYYY' | 'YYYY-MM-DD' | 'MM/DD/YYYY'
    )

    onValidationResultsChange({
      ...validationResults,
      [csvColumn]: result,
    })
  }

  // Handle dropdown change (now synchronous - client-side validation is instant)
  const handleMappingChange = (csvColumn: string, systemColumn: SystemColumn | null) => {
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

        // Clear validation and format detection for the previously mapped column
        onValidationResultsChange({
          ...validationResults,
          [alreadyMappedTo[0]]: null,
          [csvColumn]: null,
        })
        // Update parent state for format detections
        onFormatDetectionChange({
          ...formatDetections,
          [alreadyMappedTo[0]]: null,
        })
      } else {
        // Normal update
        setMapping((prev) => ({
          ...prev,
          [csvColumn]: systemColumn,
        }))

        // Clear validation result before starting new validation
        onValidationResultsChange({
          ...validationResults,
          [csvColumn]: null,
        })
      }
    } else {
      // Unmapping
      setMapping((prev) => ({
        ...prev,
        [csvColumn]: systemColumn,
      }))

      // Clear validation and format detection if unmapped
      onValidationResultsChange({
        ...validationResults,
        [csvColumn]: null,
      })
      // Update parent state for format detections
      onFormatDetectionChange({
        ...formatDetections,
        [csvColumn]: null,
      })
    }

    setManuallyChanged((prev) => new Set(prev).add(csvColumn))

    // Trigger format detection and validation for the new mapping (CLIENT-SIDE - instant)
    if (systemColumn) {
      // Story 4.3 - Task 9: Run format detection FIRST for numeric/date columns
      // This ensures formatConfigs is populated before validation runs
      if (needsFormatDetection(systemColumn)) {
        runFormatDetection(csvColumn)
      }

      // Run validation AFTER format detection (use detected format if available)
      // We need to get the format that was just detected
      // Use sampledDateRows for date columns (contains unambiguous dates)
      const isDateColumn = systemColumn === 'in_dt'
      const rowsToUse = (isDateColumn && sampledDateRows && sampledDateRows.length > 0)
        ? sampledDateRows
        : previewRows

      const sampleValues: string[] = []
      for (const row of rowsToUse.slice(0, 100)) {
        if (csvColumn in row && row[csvColumn]) {
          sampleValues.push(row[csvColumn])
        }
      }

      if (sampleValues.length > 0) {
        // Detect format to get the right config for validation
        const formatResult = detectColumnFormat(sampleValues, csvColumn)
        const formatConfig = {
          numberFormat: formatResult.number_format,
          dateFormat: formatResult.date_format,
        }

        // Get sample values for validation (may have labels for display)
        const validationSamples = getSampleValues(csvColumn, null)
        if (validationSamples.length > 0) {
          const result = validateColumnMappingLocal(
            systemColumn,
            validationSamples.slice(0, 10),
            formatConfig.numberFormat as 'chilean' | 'us',
            formatConfig.dateFormat as 'DD/MM/YYYY' | 'YYYY-MM-DD' | 'MM/DD/YYYY'
          )
          onValidationResultsChange({
            ...validationResults,
            [csvColumn]: result,
          })
        }
      }
    }
  }

  // Story 4.3 - Task 9: Handle format override change
  const handleFormatChange = (
    csvColumn: string,
    numberFormat: string,
    dateFormat: string
  ) => {
    // Update parent state (lifted for persistence)
    onFormatConfigChange({
      ...formatConfigs,
      [csvColumn]: { numberFormat, dateFormat },
    })

    // Re-run validation with the new format config
    const systemColumn = mapping[csvColumn]
    if (systemColumn) {
      // Get sample values
      const sampleValues = getSampleValues(csvColumn, null)
      if (sampleValues.length > 0) {
        // Run validation with the NEW format (not from state which hasn't updated yet)
        const result = validateColumnMappingLocal(
          systemColumn,
          sampleValues.slice(0, 10),
          numberFormat as 'chilean' | 'us',
          dateFormat as 'DD/MM/YYYY' | 'YYYY-MM-DD' | 'MM/DD/YYYY'
        )
        onValidationResultsChange({
          ...validationResults,
          [csvColumn]: result,
        })
      }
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
    <div className="space-y-3">
      {/* AC#9: Column mapping interface - compact description */}
      <p className="text-sm text-gray-600">
        Asocia las columnas de tu archivo CSV con las columnas del sistema. Las sugerencias con
        alta confianza están resaltadas en verde.
      </p>

      {/* AC#14: Required columns validation */}
      {requiredColumnsInfo}

      {/* AC#9-13: Column mapping table - increase max height for better focus */}
      <div className="border border-gray-200 rounded-lg overflow-hidden max-h-[calc(100vh-280px)] overflow-y-auto">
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
              const currentMapping = mapping[csvColumn]
              const needsFormat = currentMapping && needsFormatDetection(currentMapping)
              const formatDetection = formatDetections[csvColumn]

              return (
                <React.Fragment key={csvColumn}>
                <tr className={`hover:bg-gray-50 border-l-4 ${statusColors[status]}`}>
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
                      const formatDetection = formatDetections[csvColumn]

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

                      // For date/numeric columns with format detection, show format confidence
                      // This ensures consistency between the confidence column and format panel
                      if (currentMapping && formatDetection) {
                        const isDateColumn = currentMapping === 'in_dt'
                        const confidence = isDateColumn
                          ? formatDetection.date_confidence
                          : formatDetection.number_confidence
                        return (
                          <span
                            className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${confidenceBadgeStyles[confidence]}`}
                          >
                            {confidenceLabels[confidence]}
                          </span>
                        )
                      }

                      // Show original suggestion if not manually changed and no format detection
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
                      const currentMapping = mapping[csvColumn]
                      const sampleValues = getSampleValues(csvColumn, currentMapping)
                      const validationResult = validationResults[csvColumn]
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

                {/* Story 4.3 - Task 9: Format detection row with toggle (CLIENT-SIDE - instant) */}
                {needsFormat && (
                  <tr className="bg-gray-50 border-t border-gray-100">
                    <td colSpan={4} className="px-4 py-2">
                      {formatDetection ? (
                        <div>
                          {/* Toggle button header */}
                          <button
                            onClick={() => toggleFormatPanel(csvColumn)}
                            className="flex items-center gap-2 text-sm text-gray-700 hover:text-gray-900 w-full py-1"
                          >
                            {expandedFormatPanels.has(csvColumn) ? (
                              <ChevronDown className="h-4 w-4" />
                            ) : (
                              <ChevronRight className="h-4 w-4" />
                            )}
                            <Settings className="h-4 w-4 text-gray-500" />
                            <span className="font-medium">Configuración de formato</span>
                            <span className="text-xs text-gray-500 ml-2">
                              ({SYSTEM_COLUMN_METADATA[currentMapping!].dataType === 'date' ? 'Fecha' : 'Número'}:{' '}
                              {SYSTEM_COLUMN_METADATA[currentMapping!].dataType === 'date'
                                ? (formatConfigs[csvColumn]?.dateFormat || formatDetection.date_format)
                                : (formatConfigs[csvColumn]?.numberFormat || formatDetection.number_format) === 'chilean'
                                ? 'Chileno'
                                : 'US'}
                              )
                            </span>
                          </button>

                          {/* Collapsible format override panel */}
                          {expandedFormatPanels.has(csvColumn) && (
                            <div className="mt-2">
                              <FormatOverride
                                columnName={csvColumn}
                                detectedNumberFormat={formatConfigs[csvColumn]?.numberFormat || formatDetection.number_format}
                                detectedDateFormat={formatConfigs[csvColumn]?.dateFormat || formatDetection.date_format}
                                numberConfidence={formatDetection.number_confidence}
                                dateConfidence={formatDetection.date_confidence}
                                sampleParses={formatDetection.sample_parses}
                                onFormatChange={(numberFormat, dateFormat) =>
                                  handleFormatChange(csvColumn, numberFormat, dateFormat)
                                }
                                dataType={currentMapping ? SYSTEM_COLUMN_METADATA[currentMapping].dataType : undefined}
                              />
                            </div>
                          )}
                        </div>
                      ) : (
                        // Show toggle even when format detection hasn't run yet
                        <button
                          onClick={() => {
                            runFormatDetection(csvColumn)
                            toggleFormatPanel(csvColumn)
                          }}
                          className="flex items-center gap-2 text-sm text-gray-500 hover:text-gray-700 w-full py-1"
                        >
                          <ChevronRight className="h-4 w-4" />
                          <Settings className="h-4 w-4" />
                          <span>Configuración de formato</span>
                          <span className="text-xs text-gray-400 ml-2">
                            (Click para detectar formato)
                          </span>
                        </button>
                      )}
                    </td>
                  </tr>
                )}
                </React.Fragment>
              )
            })}
          </tbody>
        </table>
      </div>

      {/* Story 4.3 - Task 9: Mixed format warning dialog */}
      {activeWarning && (
        <MixedFormatWarning
          warning={activeWarning}
          onAcknowledge={() => setActiveWarning(null)}
          onCancel={() => {
            setActiveWarning(null)
            // Optionally: Clear the mapping for the problematic column
          }}
        />
      )}
    </div>
  )
}
