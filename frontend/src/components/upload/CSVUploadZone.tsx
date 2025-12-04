/**
 * CSVUploadZone Component - Drag-and-drop file upload zone
 * Story 4.1 - Task 2
 * Implements AC#1 and AC#4 (file validation)
 */

import { useState, useRef, type DragEvent, type ChangeEvent } from 'react'
import { Button } from '../common/Button'

interface CSVUploadZoneProps {
  onFileSelect: (file: File) => void
  onFileRemove: () => void
  selectedFile: File | null
  disabled?: boolean
  disabledTooltip?: string
}

const MAX_FILE_SIZE = 10 * 1024 * 1024 // 10MB in bytes

export function CSVUploadZone({
  onFileSelect,
  onFileRemove,
  selectedFile,
  disabled = false,
  disabledTooltip,
}: CSVUploadZoneProps) {
  const [isDragging, setIsDragging] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const fileInputRef = useRef<HTMLInputElement>(null)

  // Validate file (AC#4)
  const validateFile = (file: File): string | null => {
    // Check extension
    if (!file.name.toLowerCase().endsWith('.csv')) {
      return 'El archivo debe ser formato CSV (.csv)'
    }

    // Check size
    if (file.size > MAX_FILE_SIZE) {
      const sizeMB = (file.size / (1024 * 1024)).toFixed(2)
      return `El archivo es demasiado grande (${sizeMB} MB). Máximo 10 MB.`
    }

    return null
  }

  // Handle file selection from input or drag-drop
  const handleFile = (file: File) => {
    setError(null)

    const validationError = validateFile(file)
    if (validationError) {
      setError(validationError)
      return
    }

    onFileSelect(file)
  }

  // Drag event handlers (AC#1 - drag-over visual feedback)
  const handleDragEnter = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault()
    e.stopPropagation()
    if (!disabled) {
      setIsDragging(true)
    }
  }

  const handleDragOver = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault()
    e.stopPropagation()
  }

  const handleDragLeave = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault()
    e.stopPropagation()
    setIsDragging(false)
  }

  const handleDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault()
    e.stopPropagation()
    setIsDragging(false)

    if (disabled) return

    const files = e.dataTransfer.files
    if (files && files.length > 0) {
      handleFile(files[0])
    }
  }

  // File input change handler (AC#1 - file picker)
  const handleFileInputChange = (e: ChangeEvent<HTMLInputElement>) => {
    const files = e.target.files
    if (files && files.length > 0) {
      handleFile(files[0])
    }
  }

  // Trigger file input click
  const handleSelectClick = () => {
    if (!disabled && fileInputRef.current) {
      fileInputRef.current.click()
    }
  }

  // Handle retry after error
  const handleRetry = () => {
    setError(null)
    handleSelectClick()
  }

  // If file is selected, show file info
  if (selectedFile && !error) {
    const fileSizeMB = (selectedFile.size / (1024 * 1024)).toFixed(2)

    return (
      <div className="border-2 border-green-400 bg-green-50 rounded-lg p-6">
        <div className="flex items-start justify-between">
          <div className="flex items-start flex-1">
            {/* File Icon */}
            <svg
              className="w-12 h-12 text-green-600 mr-4 flex-shrink-0"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
              />
            </svg>

            {/* File Info */}
            <div className="flex-1">
              <h3 className="text-lg font-semibold text-gray-900 mb-1">
                Archivo seleccionado
              </h3>
              <p className="text-sm text-gray-700 font-medium mb-1">
                {selectedFile.name}
              </p>
              <p className="text-sm text-gray-600">
                Tamaño: {fileSizeMB} MB
              </p>
            </div>
          </div>

          {/* Remove Button */}
          <Button variant="ghost" size="sm" onClick={onFileRemove}>
            <svg
              className="w-5 h-5"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M6 18L18 6M6 6l12 12"
              />
            </svg>
          </Button>
        </div>
      </div>
    )
  }

  // Show error state with retry option (AC#4)
  if (error) {
    return (
      <div className="border-2 border-red-400 bg-red-50 rounded-lg p-6">
        <div className="flex items-start">
          {/* Error Icon */}
          <svg
            className="w-8 h-8 text-red-600 mr-3 flex-shrink-0"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
            />
          </svg>

          {/* Error Message */}
          <div className="flex-1">
            <h3 className="text-lg font-semibold text-red-900 mb-1">
              Error al cargar el archivo
            </h3>
            <p className="text-sm text-red-800 mb-4">{error}</p>
            <Button variant="primary" size="md" onClick={handleRetry}>
              Intentar de nuevo
            </Button>
          </div>
        </div>
      </div>
    )
  }

  // Default upload zone (AC#1 - drag-drop or file picker)
  return (
    <div>
      <div
        data-testid="upload-drop-zone"
        onDragEnter={handleDragEnter}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        className={`
          border-2 border-dashed rounded-lg p-12 text-center transition-colors
          ${
            disabled
              ? 'border-gray-200 bg-gray-50 cursor-not-allowed'
              : isDragging
              ? 'border-sky-600 bg-sky-50 cursor-pointer'
              : 'border-gray-300 hover:border-sky-400 cursor-pointer bg-white'
          }
        `}
        title={disabled && disabledTooltip ? disabledTooltip : ''}
      >
        {/* Hidden file input */}
        <input
          ref={fileInputRef}
          type="file"
          accept=".csv"
          onChange={handleFileInputChange}
          className="hidden"
          disabled={disabled}
        />

        {/* Upload Icon */}
        <svg
          className={`mx-auto h-16 w-16 mb-4 ${
            disabled ? 'text-gray-300' : isDragging ? 'text-sky-500' : 'text-gray-400'
          }`}
          stroke="currentColor"
          fill="none"
          viewBox="0 0 48 48"
          aria-hidden="true"
        >
          <path
            d="M28 8H12a4 4 0 00-4 4v20m32-12v8m0 0v8a4 4 0 01-4 4H12a4 4 0 01-4-4v-4m32-4l-3.172-3.172a4 4 0 00-5.656 0L28 28M8 32l9.172-9.172a4 4 0 015.656 0L28 28m0 0l4 4m4-24h8m-4-4v8m-12 4h.02"
            strokeWidth={2}
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>

        {/* Upload Text */}
        <p
          className={`text-xl font-semibold mb-2 ${
            disabled ? 'text-gray-400' : 'text-gray-700'
          }`}
        >
          {isDragging ? 'Suelta el archivo aquí' : 'Arrastra tu archivo CSV aquí'}
        </p>

        <p className={`text-sm mb-6 ${disabled ? 'text-gray-400' : 'text-gray-500'}`}>
          o haz clic para seleccionar
        </p>

        {/* Select File Button */}
        <Button
          variant="primary"
          size="lg"
          onClick={handleSelectClick}
          disabled={disabled}
        >
          Seleccionar Archivo
        </Button>

        {/* File Requirements */}
        <p className="mt-4 text-xs text-gray-500">
          CSV • Máximo 10 MB • Debe incluir encabezados
        </p>
      </div>
    </div>
  )
}
