/**
 * CSV Parser Utility - Client-side CSV parsing with papaparse
 * Story 4.1 - Task 3.2
 * Implements AC#2 (client-side preview)
 */

import * as Papa from 'papaparse'

export interface CSVPreviewResult {
  columns: string[]
  rows: Record<string, unknown>[]
  rowCount: number
  fileSize: number
}

/**
 * Parse first 10 rows of CSV file for preview
 * AC#2: Shows first 10 rows, detected columns, file info, loading state
 */
export async function parseCSVPreview(file: File): Promise<CSVPreviewResult> {
  return new Promise((resolve, reject) => {
    // Validate file is readable (AC#4)
    if (!file) {
      reject(new Error('No file provided'))
      return
    }

    // Calculate file size in MB
    const fileSizeMB = file.size / (1024 * 1024)

    const previewRows: Record<string, unknown>[] = []
    let columns: string[] = []
    let totalRowCount = 0
    let isHeaderProcessed = false

    Papa.parse(file, {
      header: true, // Parse with headers (AC#4 - headers detected)
      preview: 11, // Get 11 rows (1 header + 10 data rows)
      skipEmptyLines: true,
      dynamicTyping: false, // Keep as strings for preview
      step: (row, parser) => {
        totalRowCount++

        // First row with data contains the columns
        if (!isHeaderProcessed && row.meta.fields) {
          columns = row.meta.fields
          isHeaderProcessed = true
        }

        // Collect first 10 data rows (AC#2 - first 10 rows)
        if (previewRows.length < 10 && row.data) {
          previewRows.push(row.data as Record<string, unknown>)
        }

        // Stop after 10 data rows
        if (previewRows.length >= 10) {
          parser.abort()
        }
      },
      complete: () => {
        // Validation checks (AC#4)
        if (columns.length === 0) {
          reject(new Error('No se detectaron columnas. Verifica que el archivo tenga encabezados.'))
          return
        }

        if (previewRows.length === 0) {
          reject(
            new Error('No se encontraron filas de datos después de los encabezados.')
          )
          return
        }

        resolve({
          columns,
          rows: previewRows,
          rowCount: totalRowCount - 1, // Subtract header row
          fileSize: parseFloat(fileSizeMB.toFixed(2)),
        })
      },
      error: (error) => {
        console.error('CSV parsing error:', error)
        reject(
          new Error(
            `Error al leer el archivo CSV: ${error.message || 'Formato inválido'}`
          )
        )
      },
    })
  })
}

/**
 * Validate CSV file structure without full parsing
 * Used for quick validation before upload
 */
export async function validateCSVStructure(file: File): Promise<boolean> {
  try {
    const preview = await parseCSVPreview(file)
    return preview.columns.length > 0 && preview.rows.length > 0
  } catch {
    return false
  }
}
