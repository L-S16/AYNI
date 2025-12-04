/**
 * Client-side Format Parser Utilities
 * Story 4.3 - Format parsing on frontend without backend calls
 *
 * Parses numbers and dates using specified format configurations.
 * Supports Chilean (1.234,56) and US (1,234.56) number formats.
 * Supports DD/MM/YYYY, MM/DD/YYYY, and YYYY-MM-DD date formats.
 */

export type NumberFormat = 'chilean' | 'us'
export type DateFormat = 'DD/MM/YYYY' | 'MM/DD/YYYY' | 'YYYY-MM-DD'
export type DataType = 'number' | 'integer' | 'date' | 'text'

export interface ParseResult {
  original: string
  parsed: number | string | null
  success: boolean
}

/**
 * Parse a number string using the specified format.
 *
 * Chilean format: 1.234,56 (period for thousands, comma for decimal)
 * US format: 1,234.56 (comma for thousands, period for decimal)
 *
 * @param value - The string value to parse
 * @param format - The number format to use
 * @returns Parsed number or null if parsing fails
 */
export function parseNumber(value: string, format: NumberFormat): number | null {
  if (!value || typeof value !== 'string') {
    return null
  }

  const trimmed = value.trim()
  if (trimmed === '') {
    return null
  }

  try {
    // First check if it looks like a number (not a date or other format)
    // Reject strings that look like dates (contain - with 4-digit year pattern or multiple /)
    if (/^\d{4}-\d{1,2}-\d{1,2}/.test(trimmed) || /^\d{1,2}\/\d{1,2}\/\d{4}$/.test(trimmed)) {
      return null  // This looks like a date, not a number
    }

    let normalized: string

    if (format === 'chilean') {
      // Chilean: 1.234,56 -> 1234.56
      // Remove thousand separators (periods), replace decimal comma with period
      normalized = trimmed
        .replace(/\./g, '')  // Remove thousand separators
        .replace(',', '.')   // Replace decimal comma with period
    } else {
      // US: 1,234.56 -> 1234.56
      // Remove thousand separators (commas), keep decimal period
      normalized = trimmed.replace(/,/g, '')  // Remove thousand separators
    }

    // Handle negative numbers with parentheses: (1234.56) -> -1234.56
    if (normalized.startsWith('(') && normalized.endsWith(')')) {
      normalized = '-' + normalized.slice(1, -1)
    }

    // Handle currency symbols and spaces
    normalized = normalized.replace(/[$€£¥\s]/g, '')

    // After normalization, should only contain digits, optional minus, and optional single decimal point
    if (!/^-?\d+(\.\d+)?$/.test(normalized)) {
      return null
    }

    const parsed = parseFloat(normalized)

    if (isNaN(parsed) || !isFinite(parsed)) {
      return null
    }

    return parsed
  } catch {
    return null
  }
}

/**
 * Parse an integer string using the specified format.
 *
 * @param value - The string value to parse
 * @param format - The number format to use
 * @returns Parsed integer or null if parsing fails
 */
export function parseInteger(value: string, format: NumberFormat): number | null {
  const num = parseNumber(value, format)
  if (num === null) {
    return null
  }
  // Check if it's actually an integer
  if (!Number.isInteger(num)) {
    return null
  }
  return num
}

/**
 * Parse a date string using the specified format.
 *
 * Supported formats:
 * - DD/MM/YYYY (Chilean standard)
 * - MM/DD/YYYY (US standard)
 * - YYYY-MM-DD (ISO 8601)
 *
 * Also handles datetime values with time component (HH:MM or HH:MM:SS).
 *
 * @param value - The date string to parse
 * @param format - The date format to use
 * @returns ISO date string or null if parsing fails
 */
export function parseDate(value: string, format: DateFormat): string | null {
  if (!value || typeof value !== 'string') {
    return null
  }

  const trimmed = value.trim()
  if (trimmed === '') {
    return null
  }

  try {
    // Split date and time parts
    const parts = trimmed.split(' ')
    const datePart = parts[0]
    // const timePart = parts.length > 1 ? parts.slice(1).join(' ') : null

    let day: number, month: number, year: number

    if (format === 'YYYY-MM-DD') {
      // ISO format: 2024-12-01
      const match = datePart.match(/^(\d{4})-(\d{1,2})-(\d{1,2})$/)
      if (!match) return null
      year = parseInt(match[1], 10)
      month = parseInt(match[2], 10)
      day = parseInt(match[3], 10)
    } else if (format === 'DD/MM/YYYY') {
      // Chilean format: 01/12/2024
      const match = datePart.match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})$/)
      if (!match) return null
      day = parseInt(match[1], 10)
      month = parseInt(match[2], 10)
      year = parseInt(match[3], 10)
    } else if (format === 'MM/DD/YYYY') {
      // US format: 12/01/2024
      const match = datePart.match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})$/)
      if (!match) return null
      month = parseInt(match[1], 10)
      day = parseInt(match[2], 10)
      year = parseInt(match[3], 10)
    } else {
      return null
    }

    // Validate date components
    if (month < 1 || month > 12) return null
    if (day < 1 || day > 31) return null
    if (year < 1900 || year > 2100) return null

    // Additional validation for days in month
    const daysInMonth = new Date(year, month, 0).getDate()
    if (day > daysInMonth) return null

    // Create date object to validate
    const date = new Date(year, month - 1, day)
    if (isNaN(date.getTime())) return null

    // Return ISO format string
    return date.toISOString().split('T')[0]
  } catch {
    return null
  }
}

/**
 * Parse a value based on data type and format configuration.
 *
 * @param value - The string value to parse
 * @param dataType - The expected data type
 * @param numberFormat - The number format to use
 * @param dateFormat - The date format to use
 * @returns ParseResult with original value, parsed value, and success flag
 */
export function parseValue(
  value: string,
  dataType: DataType,
  numberFormat: NumberFormat,
  dateFormat: DateFormat
): ParseResult {
  const original = value

  if (dataType === 'number') {
    const parsed = parseNumber(value, numberFormat)
    return {
      original,
      parsed,
      success: parsed !== null,
    }
  }

  if (dataType === 'integer') {
    const parsed = parseInteger(value, numberFormat)
    return {
      original,
      parsed,
      success: parsed !== null,
    }
  }

  if (dataType === 'date') {
    const parsed = parseDate(value, dateFormat)
    return {
      original,
      parsed,
      success: parsed !== null,
    }
  }

  // For 'text' type, try to auto-detect and parse
  // First try as number, then as date
  const numParsed = parseNumber(value, numberFormat)
  if (numParsed !== null) {
    return {
      original,
      parsed: numParsed,
      success: true,
    }
  }

  const dateParsed = parseDate(value, dateFormat)
  if (dateParsed !== null) {
    return {
      original,
      parsed: dateParsed,
      success: true,
    }
  }

  // Return as-is for text that doesn't parse as number or date
  return {
    original,
    parsed: value,
    success: true,
  }
}

/**
 * Parse multiple values using the specified format configuration.
 * This is the main function to use for reparsing samples when format changes.
 *
 * @param values - Array of string values to parse
 * @param dataType - The expected data type
 * @param numberFormat - The number format to use
 * @param dateFormat - The date format to use
 * @returns Array of ParseResult objects
 */
export function parseValues(
  values: string[],
  dataType: DataType,
  numberFormat: NumberFormat,
  dateFormat: DateFormat
): ParseResult[] {
  return values.map((value) => parseValue(value, dataType, numberFormat, dateFormat))
}
