/**
 * Chilean RUT (Rol Único Tributario) validation and formatting utilities
 *
 * Implements Module 11 algorithm for check digit validation
 * RUT format: XX.XXX.XXX-X where X is the check digit (0-9 or K)
 */

/**
 * Remove formatting characters from RUT (dots and dashes)
 */
export function cleanRUT(rut: string): string {
  return rut.replace(/\./g, '').replace(/-/g, '').trim().toUpperCase()
}

/**
 * Calculate expected check digit using Module 11 algorithm
 *
 * Algorithm:
 * 1. Reverse the RUT body digits
 * 2. Multiply each digit by sequence 2,3,4,5,6,7 (cycling)
 * 3. Sum all products
 * 4. Calculate module 11 remainder
 * 5. Subtract remainder from 11
 * 6. Map result: 11->0, 10->K, otherwise->digit
 */
export function calculateCheckDigit(rutBody: string): string {
  if (!/^\d+$/.test(rutBody)) {
    throw new Error('RUT body must contain only digits')
  }

  let total = 0
  let multiplier = 2

  for (let i = rutBody.length - 1; i >= 0; i--) {
    total += parseInt(rutBody[i]) * multiplier
    multiplier = multiplier === 7 ? 2 : multiplier + 1
  }

  const remainder = total % 11
  const checkValue = 11 - remainder

  if (checkValue === 11) return '0'
  if (checkValue === 10) return 'K'
  return checkValue.toString()
}

/**
 * Validate Chilean RUT format and check digit
 *
 * @param rut - RUT string (formatted or unformatted)
 * @returns true if RUT is valid, false otherwise
 */
export function validateRUT(rut: string): boolean {
  const clean = cleanRUT(rut)

  // Minimum length check (at least 2 characters: 1 digit + check digit)
  if (clean.length < 2) {
    return false
  }

  // Split into body and check digit
  const body = clean.slice(0, -1)
  const providedDigit = clean.slice(-1)

  // Validate body contains only digits
  if (!/^\d+$/.test(body)) {
    return false
  }

  try {
    const expectedDigit = calculateCheckDigit(body)
    return providedDigit === expectedDigit
  } catch {
    return false
  }
}

/**
 * Format RUT to standard XX.XXX.XXX-X format
 *
 * @param rut - RUT string (clean or formatted)
 * @returns Formatted RUT
 */
export function formatRUT(rut: string): string {
  const clean = cleanRUT(rut)

  if (clean.length < 2) {
    return rut // Return as-is if too short
  }

  // Split into body and check digit
  const body = clean.slice(0, -1)
  const checkDigit = clean.slice(-1)

  // Add thousand separators (dots)
  let formattedBody = ''
  for (let i = 0; i < body.length; i++) {
    if (i > 0 && (body.length - i) % 3 === 0) {
      formattedBody += '.'
    }
    formattedBody += body[i]
  }

  return `${formattedBody}-${checkDigit}`
}

/**
 * Validate and format RUT in one operation
 *
 * @param rut - RUT string
 * @returns Object with validation status and formatted RUT
 */
export function validateAndFormatRUT(rut: string): {
  isValid: boolean
  formatted: string
  error?: string
} {
  const clean = cleanRUT(rut)

  // Basic format validation
  if (clean.length < 2) {
    return {
      isValid: false,
      formatted: rut,
      error: 'Formato de RUT inválido',
    }
  }

  if (!/^\d+[0-9K]$/.test(clean)) {
    return {
      isValid: false,
      formatted: rut,
      error: 'Formato de RUT inválido',
    }
  }

  // Validate check digit
  if (!validateRUT(rut)) {
    return {
      isValid: false,
      formatted: formatRUT(rut),
      error: 'Dígito verificador incorrecto',
    }
  }

  return {
    isValid: true,
    formatted: formatRUT(rut),
  }
}
