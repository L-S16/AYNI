/**
 * UploadPreview Component - Display CSV preview with file info
 * Story 4.1 - Task 3.4
 * Implements AC#2 (preview table with columns and sample data)
 */

interface UploadPreviewProps {
  columns: string[]
  rows: Record<string, unknown>[]
  rowCount: number
  fileSize: number
  fileName: string
}

export function UploadPreview({
  columns,
  rows,
  rowCount,
  fileSize,
  fileName,
}: UploadPreviewProps) {
  return (
    <div>
      {/* File Info Card (AC#2 - file info: name, size, row count) */}
      <div className="bg-gray-50 border border-gray-200 rounded-lg p-4 mb-4">
        <div className="grid grid-cols-3 gap-4 text-sm">
          <div>
            <p className="text-gray-600 mb-1">Archivo</p>
            <p className="font-semibold text-gray-900 truncate" title={fileName}>
              {fileName}
            </p>
          </div>
          <div>
            <p className="text-gray-600 mb-1">Tamaño</p>
            <p className="font-semibold text-gray-900">{fileSize} MB</p>
          </div>
          <div>
            <p className="text-gray-600 mb-1">Filas estimadas</p>
            <p className="font-semibold text-gray-900">
              {rowCount.toLocaleString('es-CL')}
            </p>
          </div>
        </div>
      </div>

      {/* Preview Table (AC#2 - preview table with detected columns and sample data) */}
      <div className="border border-gray-200 rounded-lg overflow-hidden">
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  #
                </th>
                {columns.map((column, index) => (
                  <th
                    key={index}
                    className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider"
                  >
                    {column}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {rows.map((row, rowIndex) => (
                <tr key={rowIndex} className="hover:bg-gray-50">
                  <td className="px-4 py-3 whitespace-nowrap text-sm text-gray-500">
                    {rowIndex + 1}
                  </td>
                  {columns.map((column, colIndex) => (
                    <td
                      key={colIndex}
                      className="px-4 py-3 whitespace-nowrap text-sm text-gray-900"
                    >
                      {String(row[column] ?? '')}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Preview Notice */}
      <p className="mt-3 text-sm text-gray-600 text-center">
        Mostrando las primeras {rows.length} filas de {rowCount.toLocaleString('es-CL')}
      </p>
    </div>
  )
}
