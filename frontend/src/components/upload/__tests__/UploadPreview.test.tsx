/**
 * UploadPreview Component Tests
 * Story 4.1 - Task 6.3 (H3 Fix)
 * Tests preview table rendering, file info display
 */

import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { UploadPreview } from '../UploadPreview'

describe('UploadPreview', () => {
  const mockPreviewData = {
    columns: ['Fecha', 'Producto', 'Cantidad', 'Total'],
    rows: [
      { Fecha: '2024-01-01', Producto: 'Item A', Cantidad: '10', Total: '15000' },
      { Fecha: '2024-01-02', Producto: 'Item B', Cantidad: '5', Total: '7500' },
      { Fecha: '2024-01-03', Producto: 'Item C', Cantidad: '20', Total: '30000' },
    ],
    rowCount: 3421,
    fileSize: 2.5,
    fileName: 'transacciones.csv',
  }

  describe('Preview Table Rendering (AC#2)', () => {
    it('should render column headers', () => {
      render(<UploadPreview {...mockPreviewData} />)

      expect(screen.getByText('Fecha')).toBeInTheDocument()
      expect(screen.getByText('Producto')).toBeInTheDocument()
      expect(screen.getByText('Cantidad')).toBeInTheDocument()
      expect(screen.getByText('Total')).toBeInTheDocument()
    })

    it('should render preview rows', () => {
      render(<UploadPreview {...mockPreviewData} />)

      // Check first row
      expect(screen.getByText('2024-01-01')).toBeInTheDocument()
      expect(screen.getByText('Item A')).toBeInTheDocument()
      expect(screen.getByText('10')).toBeInTheDocument()
      expect(screen.getByText('15000')).toBeInTheDocument()

      // Check second row
      expect(screen.getByText('2024-01-02')).toBeInTheDocument()
      expect(screen.getByText('Item B')).toBeInTheDocument()

      // Check third row
      expect(screen.getByText('2024-01-03')).toBeInTheDocument()
      expect(screen.getByText('Item C')).toBeInTheDocument()
    })

    it('should limit display to provided rows (max 10)', () => {
      render(<UploadPreview {...mockPreviewData} />)

      // Should show 3 data rows (not 3421 total rows)
      const tableRows = screen.getAllByRole('row')
      expect(tableRows).toHaveLength(4) // 1 header + 3 data rows
    })
  })

  describe('File Info Display (AC#2)', () => {
    it('should display file name', () => {
      render(<UploadPreview {...mockPreviewData} />)

      expect(screen.getByText(/transacciones\.csv/i)).toBeInTheDocument()
    })

    it('should display file size in MB', () => {
      render(<UploadPreview {...mockPreviewData} />)

      expect(screen.getByText(/2\.5 MB/i)).toBeInTheDocument()
    })

    it('should display total row count', () => {
      render(<UploadPreview {...mockPreviewData} />)

      expect(screen.getByText(/3,421/i)).toBeInTheDocument()
    })

    it('should show preview indicator (first 10 rows)', () => {
      render(<UploadPreview {...mockPreviewData} />)

      expect(screen.getByText(/primeras 10 filas|preview|vista previa/i)).toBeInTheDocument()
    })
  })

  describe('Empty Data Handling', () => {
    it('should handle empty columns array gracefully', () => {
      render(
        <UploadPreview
          columns={[]}
          rows={[]}
          rowCount={0}
          fileSize={0.1}
          fileName="empty.csv"
        />
      )

      expect(screen.getByText('empty.csv')).toBeInTheDocument()
    })

    it('should handle zero row count', () => {
      render(
        <UploadPreview
          columns={['Column']}
          rows={[]}
          rowCount={0}
          fileSize={0.1}
          fileName="no-data.csv"
        />
      )

      expect(screen.getByText(/0/)).toBeInTheDocument()
    })
  })

  describe('Large File Handling', () => {
    it('should display large file size correctly', () => {
      render(
        <UploadPreview
          columns={['Col']}
          rows={[{ Col: 'val' }]}
          rowCount={1000000}
          fileSize={9.8}
          fileName="large.csv"
        />
      )

      expect(screen.getByText(/9\.8 MB/i)).toBeInTheDocument()
      expect(screen.getByText(/1,000,000/i)).toBeInTheDocument()
    })

    it('should format row count with thousands separators', () => {
      render(
        <UploadPreview
          columns={['Col']}
          rows={[{ Col: 'val' }]}
          rowCount={123456}
          fileSize={5.0}
          fileName="test.csv"
        />
      )

      // Should show formatted number (123,456)
      expect(screen.getByText(/123,456/i)).toBeInTheDocument()
    })
  })
})
