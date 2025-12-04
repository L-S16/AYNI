/**
 * Unit tests for formatParser utility
 * Story 4.3 - Client-side format parsing
 */

import { describe, it, expect } from 'vitest'
import {
  parseNumber,
  parseInteger,
  parseDate,
  parseValue,
  parseValues,
} from '../formatParser'

describe('formatParser', () => {
  describe('parseNumber', () => {
    describe('Chilean format (1.234,56)', () => {
      it('parses number with thousand separator and decimal', () => {
        expect(parseNumber('1.234,56', 'chilean')).toBe(1234.56)
      })

      it('parses number with multiple thousand separators', () => {
        expect(parseNumber('1.234.567,89', 'chilean')).toBe(1234567.89)
      })

      it('parses number without thousand separator', () => {
        expect(parseNumber('123,45', 'chilean')).toBe(123.45)
      })

      it('parses integer in Chilean format', () => {
        expect(parseNumber('1.234', 'chilean')).toBe(1234)
      })

      it('parses negative numbers', () => {
        expect(parseNumber('-1.234,56', 'chilean')).toBe(-1234.56)
      })

      it('parses numbers in parentheses as negative', () => {
        expect(parseNumber('(1.234,56)', 'chilean')).toBe(-1234.56)
      })

      it('handles currency symbols', () => {
        expect(parseNumber('$1.234,56', 'chilean')).toBe(1234.56)
        expect(parseNumber('€1.234,56', 'chilean')).toBe(1234.56)
      })
    })

    describe('US format (1,234.56)', () => {
      it('parses number with thousand separator and decimal', () => {
        expect(parseNumber('1,234.56', 'us')).toBe(1234.56)
      })

      it('parses number with multiple thousand separators', () => {
        expect(parseNumber('1,234,567.89', 'us')).toBe(1234567.89)
      })

      it('parses number without thousand separator', () => {
        expect(parseNumber('123.45', 'us')).toBe(123.45)
      })

      it('parses integer in US format', () => {
        expect(parseNumber('1,234', 'us')).toBe(1234)
      })

      it('parses negative numbers', () => {
        expect(parseNumber('-1,234.56', 'us')).toBe(-1234.56)
      })
    })

    describe('edge cases', () => {
      it('returns null for empty string', () => {
        expect(parseNumber('', 'chilean')).toBeNull()
        expect(parseNumber('', 'us')).toBeNull()
      })

      it('returns null for whitespace only', () => {
        expect(parseNumber('   ', 'chilean')).toBeNull()
      })

      it('returns null for invalid input', () => {
        expect(parseNumber('abc', 'chilean')).toBeNull()
        expect(parseNumber('not a number', 'us')).toBeNull()
      })

      it('handles whitespace around number', () => {
        expect(parseNumber('  1.234,56  ', 'chilean')).toBe(1234.56)
      })
    })
  })

  describe('parseInteger', () => {
    it('parses valid integers', () => {
      expect(parseInteger('1.234', 'chilean')).toBe(1234)
      expect(parseInteger('1,234', 'us')).toBe(1234)
    })

    it('returns null for decimal numbers', () => {
      expect(parseInteger('1.234,56', 'chilean')).toBeNull()
      expect(parseInteger('1,234.56', 'us')).toBeNull()
    })

    it('returns null for invalid input', () => {
      expect(parseInteger('abc', 'chilean')).toBeNull()
    })
  })

  describe('parseDate', () => {
    describe('DD/MM/YYYY format', () => {
      it('parses valid date', () => {
        expect(parseDate('01/12/2024', 'DD/MM/YYYY')).toBe('2024-12-01')
      })

      it('parses date with single digit day/month', () => {
        expect(parseDate('1/2/2024', 'DD/MM/YYYY')).toBe('2024-02-01')
      })

      it('returns null for invalid day', () => {
        expect(parseDate('32/12/2024', 'DD/MM/YYYY')).toBeNull()
      })

      it('returns null for invalid month', () => {
        expect(parseDate('01/13/2024', 'DD/MM/YYYY')).toBeNull()
      })

      it('validates days in month (February)', () => {
        expect(parseDate('30/02/2024', 'DD/MM/YYYY')).toBeNull()
        expect(parseDate('29/02/2024', 'DD/MM/YYYY')).toBe('2024-02-29') // 2024 is leap year
        expect(parseDate('29/02/2023', 'DD/MM/YYYY')).toBeNull() // 2023 is not leap year
      })
    })

    describe('MM/DD/YYYY format', () => {
      it('parses valid date', () => {
        expect(parseDate('12/01/2024', 'MM/DD/YYYY')).toBe('2024-12-01')
      })

      it('parses date with single digit day/month', () => {
        expect(parseDate('2/1/2024', 'MM/DD/YYYY')).toBe('2024-02-01')
      })
    })

    describe('YYYY-MM-DD format (ISO)', () => {
      it('parses valid date', () => {
        expect(parseDate('2024-12-01', 'YYYY-MM-DD')).toBe('2024-12-01')
      })

      it('parses date with single digit day/month', () => {
        expect(parseDate('2024-2-1', 'YYYY-MM-DD')).toBe('2024-02-01')
      })
    })

    describe('edge cases', () => {
      it('returns null for empty string', () => {
        expect(parseDate('', 'DD/MM/YYYY')).toBeNull()
      })

      it('returns null for invalid format', () => {
        expect(parseDate('not a date', 'DD/MM/YYYY')).toBeNull()
      })

      it('returns null for year out of range', () => {
        expect(parseDate('01/12/1800', 'DD/MM/YYYY')).toBeNull() // Before 1900
        expect(parseDate('01/12/2200', 'DD/MM/YYYY')).toBeNull() // After 2100
      })

      it('handles whitespace', () => {
        expect(parseDate('  01/12/2024  ', 'DD/MM/YYYY')).toBe('2024-12-01')
      })
    })
  })

  describe('parseValue', () => {
    it('parses number type', () => {
      const result = parseValue('1.234,56', 'number', 'chilean', 'DD/MM/YYYY')
      expect(result.success).toBe(true)
      expect(result.parsed).toBe(1234.56)
    })

    it('parses date type', () => {
      const result = parseValue('01/12/2024', 'date', 'chilean', 'DD/MM/YYYY')
      expect(result.success).toBe(true)
      expect(result.parsed).toBe('2024-12-01')
    })

    it('parses integer type', () => {
      const result = parseValue('1.234', 'integer', 'chilean', 'DD/MM/YYYY')
      expect(result.success).toBe(true)
      expect(result.parsed).toBe(1234)
    })

    it('returns failure for invalid number', () => {
      const result = parseValue('abc', 'number', 'chilean', 'DD/MM/YYYY')
      expect(result.success).toBe(false)
      expect(result.parsed).toBeNull()
    })

    it('returns failure for invalid date', () => {
      const result = parseValue('32/13/2024', 'date', 'chilean', 'DD/MM/YYYY')
      expect(result.success).toBe(false)
      expect(result.parsed).toBeNull()
    })

    describe('text type (auto-detect)', () => {
      it('detects and parses numbers', () => {
        const result = parseValue('1.234,56', 'text', 'chilean', 'DD/MM/YYYY')
        expect(result.success).toBe(true)
        expect(result.parsed).toBe(1234.56)
      })

      it('detects and parses dates when clearly not a number', () => {
        // Use a date string that can't be parsed as number
        const result = parseValue('2024-12-01', 'text', 'chilean', 'YYYY-MM-DD')
        expect(result.success).toBe(true)
        expect(result.parsed).toBe('2024-12-01')
      })

      it('returns text as-is when not number or date', () => {
        const result = parseValue('Hello World', 'text', 'chilean', 'DD/MM/YYYY')
        expect(result.success).toBe(true)
        expect(result.parsed).toBe('Hello World')
      })
    })
  })

  describe('parseValues', () => {
    it('parses array of values', () => {
      const values = ['1.234,56', '2.345,67', '3.456,78']
      const results = parseValues(values, 'number', 'chilean', 'DD/MM/YYYY')

      expect(results).toHaveLength(3)
      expect(results[0].parsed).toBe(1234.56)
      expect(results[1].parsed).toBe(2345.67)
      expect(results[2].parsed).toBe(3456.78)
      expect(results.every((r) => r.success)).toBe(true)
    })

    it('handles mixed valid and invalid values', () => {
      const values = ['1.234,56', 'invalid', '2.345,67']
      const results = parseValues(values, 'number', 'chilean', 'DD/MM/YYYY')

      expect(results[0].success).toBe(true)
      expect(results[1].success).toBe(false)
      expect(results[2].success).toBe(true)
    })

    it('preserves original values', () => {
      const values = ['1.234,56', '2.345,67']
      const results = parseValues(values, 'number', 'chilean', 'DD/MM/YYYY')

      expect(results[0].original).toBe('1.234,56')
      expect(results[1].original).toBe('2.345,67')
    })
  })

  describe('format switching behavior', () => {
    it('same value parses differently with different number formats', () => {
      // Chilean interprets "1.234" as 1234 (dot is thousand separator)
      // US interprets "1.234" as 1.234 (dot is decimal)
      expect(parseNumber('1.234', 'chilean')).toBe(1234)
      expect(parseNumber('1.234', 'us')).toBe(1.234)
    })

    it('same value parses differently with different date formats', () => {
      // DD/MM/YYYY: 01/12/2024 = December 1, 2024
      // MM/DD/YYYY: 01/12/2024 = January 12, 2024
      expect(parseDate('01/12/2024', 'DD/MM/YYYY')).toBe('2024-12-01')
      expect(parseDate('01/12/2024', 'MM/DD/YYYY')).toBe('2024-01-12')
    })

    it('invalid in one format may be valid in another', () => {
      // 13/01/2024 is invalid in MM/DD/YYYY (no month 13)
      // but valid in DD/MM/YYYY (day 13, month 1)
      expect(parseDate('13/01/2024', 'MM/DD/YYYY')).toBeNull()
      expect(parseDate('13/01/2024', 'DD/MM/YYYY')).toBe('2024-01-13')
    })
  })
})
