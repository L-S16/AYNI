/**
 * Client-side Column Validation Utilities
 * Story 4.2 - Column validation without backend calls
 *
 * Validates sample values against system column requirements and
 * detects number/date formats for the column mapper.
 */

import { parseNumber, parseDate, type NumberFormat, type DateFormat } from './formatParser'
import type { ConfidenceLevel, ColumnValidationResult } from '../types/column-mapping'

export type SystemColumnType = 'date' | 'number' | 'integer' | 'text'

// System column metadata for validation
// This must include ALL columns from SystemColumn type in column-mapping.ts
export const SYSTEM_COLUMN_FORMATS: Record<
  string,
  {
    type: SystemColumnType
    format: string
    example: string
  }
> = {
  // Required columns
  in_dt: { type: 'date', format: 'Fecha (DD/MM/YYYY, YYYY-MM-DD, o MM/DD/YYYY)', example: '01/12/2024' },
  in_trans_id: { type: 'text', format: 'Texto/número único', example: 'TRX-001' },
  in_product_id: { type: 'text', format: 'Texto/número', example: 'PROD-123' },
  in_quantity: { type: 'integer', format: 'Número entero', example: '10' },
  in_price_total: { type: 'number', format: 'Número decimal', example: '1.234,56' },
  // Optional columns
  in_trans_type: { type: 'text', format: 'Texto', example: 'Venta' },
  in_customer_id: { type: 'text', format: 'Texto/número', example: 'CLI-001' },
  in_description: { type: 'text', format: 'Texto', example: 'Producto ABC' },
  in_category: { type: 'text', format: 'Texto', example: 'Electrónica' },
  in_unit_type: { type: 'text', format: 'Texto', example: 'unidad' },
  in_stock: { type: 'integer', format: 'Número entero', example: '100' },
  // Inferable columns
  in_cost_unit: { type: 'number', format: 'Número decimal', example: '500,00' },
  in_cost_total: { type: 'number', format: 'Número decimal', example: '5.000,00' },
  in_price_unit: { type: 'number', format: 'Número decimal', example: '750,00' },
  in_discount_total: { type: 'number', format: 'Número decimal', example: '100,00' },
  in_commission_total: { type: 'number', format: 'Número decimal', example: '50,00' },
  in_margin: { type: 'number', format: 'Porcentaje o número', example: '15,5%' },
}

/**
 * Validate sample values against a system column's expected type.
 * Returns confidence level and validation details.
 *
 * @param systemColumn - The system column to validate against
 * @param sampleValues - Array of sample values from the CSV
 * @param numberFormat - Number format to use for parsing (default: chilean)
 * @param dateFormat - Date format to use for parsing (default: DD/MM/YYYY)
 * @returns ColumnValidationResult with confidence and details
 */
export function validateColumnMapping(
  systemColumn: string,
  sampleValues: string[],
  numberFormat: NumberFormat = 'chilean',
  dateFormat: DateFormat = 'DD/MM/YYYY'
): ColumnValidationResult {
  const columnFormat = SYSTEM_COLUMN_FORMATS[systemColumn]

  if (!columnFormat) {
    return {
      confidence: null,
      reason: 'Columna de sistema desconocida',
      expected_format: 'N/A',
      expected_example: 'N/A',
      is_valid: false,
    }
  }

  if (sampleValues.length === 0) {
    return {
      confidence: null,
      reason: 'Sin datos para validar',
      expected_format: columnFormat.format,
      expected_example: columnFormat.example,
      is_valid: false,
    }
  }

  // Filter empty values
  const nonEmptyValues = sampleValues.filter((v) => v && v.trim() !== '')
  if (nonEmptyValues.length === 0) {
    return {
      confidence: null,
      reason: 'Todos los valores están vacíos',
      expected_format: columnFormat.format,
      expected_example: columnFormat.example,
      is_valid: false,
    }
  }

  // Validate based on column type
  let successCount = 0
  const { type } = columnFormat

  for (const value of nonEmptyValues) {
    let isValid = false

    switch (type) {
      case 'date':
        isValid = parseDate(value, dateFormat) !== null
        break
      case 'number':
        isValid = parseNumber(value, numberFormat) !== null
        break
      case 'integer': {
        const num = parseNumber(value, numberFormat)
        isValid = num !== null && Number.isInteger(num)
        break
      }
      case 'text':
        // Text is always valid if non-empty
        isValid = true
        break
    }

    if (isValid) {
      successCount++
    }
  }

  const successRate = successCount / nonEmptyValues.length

  // Determine confidence based on success rate
  let confidence: ConfidenceLevel
  let isValid: boolean

  if (successRate >= 0.9) {
    confidence = 'high'
    isValid = true
  } else if (successRate >= 0.7) {
    confidence = 'medium'
    isValid = true
  } else {
    confidence = 'low'
    isValid = successRate >= 0.5
  }

  // Generate reason
  let reason: string
  if (successRate === 1) {
    reason = `Todos los ${nonEmptyValues.length} valores son válidos`
  } else if (successRate >= 0.9) {
    reason = `${successCount} de ${nonEmptyValues.length} valores son válidos (${Math.round(successRate * 100)}%)`
  } else if (successRate >= 0.5) {
    reason = `Solo ${successCount} de ${nonEmptyValues.length} valores son válidos - verifique el formato`
  } else {
    reason = `La mayoría de los valores no coinciden con el formato esperado`
  }

  return {
    confidence,
    reason,
    expected_format: columnFormat.format,
    expected_example: columnFormat.example,
    is_valid: isValid,
  }
}

export interface FormatDetectionResult {
  number_format: 'chilean' | 'us'
  number_confidence: ConfidenceLevel
  date_format: 'DD/MM/YYYY' | 'YYYY-MM-DD' | 'MM/DD/YYYY'
  date_confidence: ConfidenceLevel
  sample_parses: { original: string; parsed: string | number | null; success: boolean }[]
  warnings: { type: string; message: string; column: string }[]
  detected_pos_system: string | null
  pos_badge_eligible: boolean
}

/**
 * Detect number and date formats from sample values.
 * Runs entirely client-side without backend calls.
 *
 * @param sampleValues - Array of sample values from the CSV column
 * @param columnName - Name of the column (for warning messages)
 * @returns Format detection result with confidence levels
 */
export function detectColumnFormat(
  sampleValues: string[],
  columnName: string
): FormatDetectionResult {
  const nonEmpty = sampleValues.filter((v) => v && v.trim() !== '')

  if (nonEmpty.length === 0) {
    return {
      number_format: 'chilean',
      number_confidence: 'low',
      date_format: 'DD/MM/YYYY',
      date_confidence: 'low',
      sample_parses: [],
      warnings: [],
      detected_pos_system: null,
      pos_badge_eligible: false,
    }
  }

  // Detect number format
  const { format: numberFormat, confidence: numberConfidence } = detectNumberFormat(nonEmpty)

  // Detect date format
  const { format: dateFormat, confidence: dateConfidence } = detectDateFormat(nonEmpty)

  // Generate sample parses
  const sampleParses = nonEmpty.slice(0, 10).map((value) => {
    // Try parsing as number first
    const numResult = parseNumber(value, numberFormat)
    if (numResult !== null) {
      return { original: value, parsed: numResult, success: true }
    }

    // Try parsing as date
    const dateResult = parseDate(value, dateFormat)
    if (dateResult !== null) {
      return { original: value, parsed: dateResult, success: true }
    }

    // Return as text
    return { original: value, parsed: value, success: true }
  })

  // Generate warnings for mixed formats
  // Note: We only generate warnings for low confidence, not for high/medium confidence
  // Number format warnings are suppressed for date columns since dates won't match number patterns
  const warnings: { type: string; message: string; column: string }[] = []

  // Only warn about number format if we have medium or high date confidence
  // (i.e., this is likely a date column, not a number column)
  // If date confidence is high, we skip the number warning since it's clearly a date column
  if (numberConfidence === 'low' && dateConfidence === 'low') {
    // Both are low - might be genuinely problematic data
    warnings.push({
      type: 'mixed_number_format',
      message: 'No se pudo determinar el formato numérico con confianza. Verifique los datos.',
      column: columnName,
    })
  }
  if (dateConfidence === 'low') {
    // Low confidence means either:
    // 1. No dates found at all (testedCount === 0)
    // 2. Unambiguous dates exist but evidence is contradictory/weak
    // Note: All-ambiguous dates return 'medium' confidence, not 'low' (see detectDateFormat)
    warnings.push({
      type: 'mixed_date_format',
      message: 'No se pudo determinar el formato de fecha con confianza. Verifique los datos.',
      column: columnName,
    })
  }

  return {
    number_format: numberFormat,
    number_confidence: numberConfidence,
    date_format: dateFormat,
    date_confidence: dateConfidence,
    sample_parses: sampleParses,
    warnings,
    detected_pos_system: null,
    pos_badge_eligible: false,
  }
}

/**
 * Detect number format from sample values.
 */
function detectNumberFormat(values: string[]): { format: 'chilean' | 'us'; confidence: ConfidenceLevel } {
  let chileanScore = 0
  let usScore = 0
  let testedCount = 0

  for (const value of values) {
    const trimmed = value.trim()

    // Look for patterns that distinguish formats
    // Chilean: 1.234,56 (dot for thousands, comma for decimal)
    // US: 1,234.56 (comma for thousands, dot for decimal)

    // Pattern: digit.digit{3},digit -> Chilean
    if (/\d\.\d{3},\d/.test(trimmed)) {
      chileanScore += 2
      testedCount++
    }
    // Pattern: digit,digit{3}.digit -> US
    else if (/\d,\d{3}\.\d/.test(trimmed)) {
      usScore += 2
      testedCount++
    }
    // Pattern: ends with ,XX (comma followed by 1-2 digits at end) -> likely Chilean decimal
    else if (/,\d{1,2}$/.test(trimmed) && !/\./.test(trimmed)) {
      chileanScore += 1
      testedCount++
    }
    // Pattern: ends with .XX (dot followed by 1-2 digits at end) -> likely US decimal
    else if (/\.\d{1,2}$/.test(trimmed) && !/,/.test(trimmed)) {
      usScore += 1
      testedCount++
    }
  }

  // Default to Chilean for Chile market
  if (testedCount === 0) {
    return { format: 'chilean', confidence: 'low' }
  }

  const total = chileanScore + usScore
  const winningScore = Math.max(chileanScore, usScore)
  const confidence =
    total === 0 ? 'low' : winningScore / total >= 0.9 ? 'high' : winningScore / total >= 0.7 ? 'medium' : 'low'

  return {
    format: chileanScore >= usScore ? 'chilean' : 'us',
    confidence,
  }
}

/**
 * Detect date format from sample values.
 * Prioritizes unambiguous dates (day > 12) to determine format.
 * Handles dates with timestamps (e.g., "10/13/2025 09:02").
 */
function detectDateFormat(
  values: string[]
): { format: 'DD/MM/YYYY' | 'YYYY-MM-DD' | 'MM/DD/YYYY'; confidence: ConfidenceLevel } {
  let ddmmyyyy = 0
  let mmddyyyy = 0
  let yyyymmdd = 0
  let testedCount = 0
  let unambiguousCount = 0 // Track how many unambiguous dates we found

  for (const value of values) {
    // Strip time component if present (e.g., "10/13/2025 09:02" -> "10/13/2025")
    const trimmed = value.trim().split(' ')[0]

    // ISO format: YYYY-MM-DD
    if (/^\d{4}-\d{1,2}-\d{1,2}/.test(trimmed)) {
      yyyymmdd += 2 // ISO is always unambiguous
      testedCount++
      unambiguousCount++
      continue
    }

    // Slash-separated: need to distinguish DD/MM/YYYY from MM/DD/YYYY
    const slashMatch = trimmed.match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})/)
    if (slashMatch) {
      const first = parseInt(slashMatch[1], 10)
      const second = parseInt(slashMatch[2], 10)

      // If first > 12, must be DD/MM/YYYY (unambiguous)
      if (first > 12) {
        ddmmyyyy += 3 // Higher weight for unambiguous evidence
        testedCount++
        unambiguousCount++
      }
      // If second > 12, must be MM/DD/YYYY (unambiguous)
      else if (second > 12) {
        mmddyyyy += 3 // Higher weight for unambiguous evidence
        testedCount++
        unambiguousCount++
      }
      // Ambiguous case (both <= 12) - only add weak evidence
      else {
        // Don't add to any score - we can't determine format from ambiguous dates
        testedCount++
      }
    }
  }

  // If no dates found at all
  if (testedCount === 0) {
    return { format: 'DD/MM/YYYY', confidence: 'low' }
  }

  // If only ambiguous dates found (no unambiguous evidence), return MEDIUM confidence
  // The dates ARE valid and WILL parse correctly - we just can't auto-detect the format
  // For Chilean market, DD/MM/YYYY is the overwhelmingly common standard
  // User can easily verify/override if needed via the format dropdown
  if (unambiguousCount === 0) {
    // Default to DD/MM/YYYY for Chilean market with MEDIUM confidence
    // (not HIGH because we're guessing, not LOW because data is valid)
    return { format: 'DD/MM/YYYY', confidence: 'medium' }
  }

  const scores = { 'DD/MM/YYYY': ddmmyyyy, 'YYYY-MM-DD': yyyymmdd, 'MM/DD/YYYY': mmddyyyy }
  const maxScore = Math.max(...Object.values(scores))
  const format = (Object.entries(scores).find(([, score]) => score === maxScore)?.[0] ||
    'DD/MM/YYYY') as 'DD/MM/YYYY' | 'YYYY-MM-DD' | 'MM/DD/YYYY'

  // Calculate confidence based on unambiguous evidence
  const total = ddmmyyyy + mmddyyyy + yyyymmdd
  let confidence: ConfidenceLevel

  if (total === 0) {
    confidence = 'low'
  } else if (unambiguousCount >= 3 && maxScore / total >= 0.9) {
    confidence = 'high'
  } else if (unambiguousCount >= 1 && maxScore / total >= 0.7) {
    confidence = 'medium'
  } else {
    confidence = 'low'
  }

  return { format, confidence }
}
