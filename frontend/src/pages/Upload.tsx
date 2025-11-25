/**
 * CSV Upload Page - Full implementation for Epic 4 Story 4.1 + 4.2
 * Includes drag-and-drop upload, column mapping, and format detection
 */

import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { getMyCompany, type Company } from '../api/companies'
import { listLocations, type Location } from '../api/locations'
import { previewCSV, type UploadPreviewResponse } from '../api/data'
import { checkDemoRestrictions, getDemoUploadTooltip } from '../utils/demoRestrictions'
import { showError, showSuccess } from '../utils/toast'
import { Button } from '../components/common/Button'
import { Spinner } from '../components/common/Spinner'
import { CSVUploadZone } from '../components/upload/CSVUploadZone'
import { UploadPreview } from '../components/upload/UploadPreview'
import { UploadModeSelector } from '../components/upload/UploadModeSelector'
import { ColumnMapper } from '../components/upload/ColumnMapper'
import { FormatDetectionDisplay } from '../components/upload/FormatDetectionDisplay'
import type { ColumnMapping } from '../types/column-mapping'
import { REQUIRED_COLUMNS } from '../types/column-mapping'

export type UploadMode = 'replace' | 'append'

export default function Upload() {
  const [company, setCompany] = useState<Company | null>(null)
  const [locations, setLocations] = useState<Location[]>([])
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [previewData, setPreviewData] = useState<UploadPreviewResponse | null>(null)
  const [uploadMode, setUploadMode] = useState<UploadMode>('replace')
  const [selectedLocationId, setSelectedLocationId] = useState<number | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [isPreviewLoading, setIsPreviewLoading] = useState(false)
  // Story 4.2: Column mapping state
  const [columnMapping, setColumnMapping] = useState<ColumnMapping>({})
  const [showMapping, setShowMapping] = useState(false)

  // Load company and locations
  useEffect(() => {
    async function loadData() {
      try {
        const companyData = await getMyCompany()
        setCompany(companyData)

        if (companyData) {
          const locationsData = await listLocations(companyData.id)
          setLocations(locationsData)

          // Auto-select location if only 1 exists
          if (locationsData.length === 1) {
            setSelectedLocationId(locationsData[0].id)
          }
        }
      } catch (err) {
        console.error('Error loading data:', err)
        showError('Error al cargar información')
      } finally {
        setIsLoading(false)
      }
    }

    loadData()
  }, [])

  const restrictions = checkDemoRestrictions(company)

  // Handle file selection
  const handleFileSelect = async (file: File) => {
    console.log('File selected:', file.name, file.size, 'bytes')
    setSelectedFile(file)
    setPreviewData(null)
    setShowMapping(false)
    setIsPreviewLoading(true)

    try {
      // Call backend API for preview (AC#5, Story 4.2: AC#7)
      console.log('Calling backend preview API...')
      const preview = await previewCSV(file)
      console.log('Backend preview successful:', preview)

      // Store full preview data (Story 4.2: includes mapping suggestions & format detection)
      setPreviewData(preview)
    } catch (err) {
      console.error('Error previewing CSV:', err)
      showError(`Error al procesar el archivo CSV: ${err instanceof Error ? err.message : 'Verifica que sea un archivo válido.'}`)
    } finally {
      setIsPreviewLoading(false)
    }
  }

  // Handle file removal
  const handleFileRemove = () => {
    setSelectedFile(null)
    setPreviewData(null)
    setShowMapping(false)
    setColumnMapping({})
  }

  // Story 4.2: Handle continue to mapping
  const handleContinueToMapping = () => {
    if (!selectedFile || !selectedLocationId) {
      showError('Por favor selecciona una ubicación')
      return
    }

    setShowMapping(true)
  }

  // Story 4.2: Validate mapping before proceeding to upload
  const handleProceedToUpload = () => {
    // AC#15: Check all required columns are mapped
    const mappedSystemColumns = new Set(Object.values(columnMapping).filter(Boolean))
    const allRequiredMapped = REQUIRED_COLUMNS.every((col) => mappedSystemColumns.has(col))

    if (!allRequiredMapped) {
      showError('Por favor mapea todas las columnas requeridas antes de continuar')
      return
    }

    showSuccess('Mapeo confirmado. Procesamiento disponible en Story 4.4+')
    // TODO: Call upload API in Story 4.4
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <Spinner size="lg" />
      </div>
    )
  }

  if (!company) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-12">
        <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-6 text-center">
          <svg
            className="w-12 h-12 text-yellow-600 mx-auto mb-4"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
            />
          </svg>
          <h2 className="text-xl font-bold text-gray-900 mb-2">
            No tienes ninguna empresa
          </h2>
          <p className="text-gray-600 mb-6">
            Necesitas crear una empresa para subir datos.
          </p>
          <Link to="/company/create">
            <Button variant="primary" size="lg">
              Crear Empresa
            </Button>
          </Link>
        </div>
      </div>
    )
  }

  const canContinue = selectedFile && previewData && selectedLocationId

  return (
    <div className="max-w-6xl mx-auto px-4 py-8">
      {/* Breadcrumb Navigation */}
      <nav className="mb-6" aria-label="Breadcrumb">
        <ol className="flex items-center space-x-2 text-sm">
          <li>
            <Link to="/dashboard" className="text-sky-600 hover:text-sky-700">
              Dashboard
            </Link>
          </li>
          <li className="text-gray-400">/</li>
          <li className="text-gray-900 font-medium">Subir Datos</li>
        </ol>
      </nav>

      {/* Page Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900">Subir Datos CSV</h1>
        <p className="mt-2 text-gray-600">
          Sube tus archivos CSV de transacciones para análisis
        </p>
      </div>

      {/* Company/Location Context Info */}
      <div className="mb-6 bg-gray-50 border border-gray-200 rounded-lg p-4">
        <div className="flex items-start">
          <svg
            className="w-5 h-5 text-gray-500 mr-3 flex-shrink-0 mt-0.5"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4"
            />
          </svg>
          <div className="flex-1">
            <h3 className="text-sm font-semibold text-gray-900 mb-1">
              Subiendo datos para:
            </h3>
            <p className="text-sm text-gray-700">
              <span className="font-medium">{company.name}</span>
              {company.identifier && (
                <span className="text-gray-500"> • RUT: {company.identifier}</span>
              )}
            </p>
            {locations.length === 1 && (
              <p className="text-sm text-gray-600 mt-1">
                Ubicación: {locations[0].name}
              </p>
            )}
            {locations.length > 1 && !selectedLocationId && (
              <p className="text-sm text-amber-600 mt-1">
                ⚠️ Selecciona una ubicación en la sección de configuración
              </p>
            )}
            {locations.length > 1 && selectedLocationId && (
              <p className="text-sm text-gray-600 mt-1">
                Ubicación: {locations.find((l) => l.id === selectedLocationId)?.name}
              </p>
            )}
          </div>
        </div>
      </div>

      {/* Demo Restriction Warning */}
      {restrictions.isDemo && (
        <div className="mb-8 bg-blue-50 border-l-4 border-blue-400 p-6 rounded-r-lg">
          <div className="flex items-start">
            <svg
              className="w-6 h-6 text-blue-500 mr-3 flex-shrink-0 mt-0.5"
              fill="currentColor"
              viewBox="0 0 20 20"
            >
              <path
                fillRule="evenodd"
                d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z"
                clipRule="evenodd"
              />
            </svg>
            <div className="flex-1">
              <h3 className="text-lg font-semibold text-blue-900 mb-1">
                Cuenta de Demostración
              </h3>
              <p className="text-blue-800 mb-4">{restrictions.restrictionMessage}</p>
              <Link to="/company/create">
                <Button variant="primary" size="md">
                  Crear Empresa Real
                </Button>
              </Link>
            </div>
          </div>
        </div>
      )}

      {/* Main Upload Area */}
      <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-6 mb-6">
        {/* Step 1: File Upload */}
        <div className="mb-8">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">
            1. Selecciona tu archivo CSV
          </h2>
          <CSVUploadZone
            onFileSelect={handleFileSelect}
            onFileRemove={handleFileRemove}
            selectedFile={selectedFile}
            disabled={!restrictions.canUploadCSV}
            disabledTooltip={restrictions.isDemo ? getDemoUploadTooltip(true) : undefined}
          />
        </div>

        {/* Step 2: Preview */}
        {isPreviewLoading && (
          <div className="mb-8 flex items-center justify-center py-8">
            <Spinner size="lg" />
            <span className="ml-3 text-gray-600">Procesando vista previa...</span>
          </div>
        )}

        {previewData && !isPreviewLoading && !showMapping && (
          <>
            <div className="mb-8">
              <h2 className="text-xl font-semibold text-gray-900 mb-4">
                2. Vista previa del archivo
              </h2>
              <UploadPreview
                columns={previewData.columns}
                rows={previewData.preview_rows}
                rowCount={previewData.row_count}
                fileSize={previewData.file_size_mb}
                fileName={selectedFile?.name || ''}
              />
            </div>

            {/* Step 3: Configuration */}
            <div className="mb-8">
              <h2 className="text-xl font-semibold text-gray-900 mb-4">
                3. Configura la carga
              </h2>

              {/* Upload Mode Selector */}
              <div className="mb-4">
                <UploadModeSelector
                  mode={uploadMode}
                  onChange={setUploadMode}
                />
              </div>

              {/* Location Selector (only if 2+ locations) */}
              {locations.length > 1 && (
                <div className="mb-4">
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Ubicación de destino
                  </label>
                  <select
                    value={selectedLocationId || ''}
                    onChange={(e) => setSelectedLocationId(Number(e.target.value))}
                    className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-sky-500"
                  >
                    <option value="">Selecciona una ubicación</option>
                    {locations.map((location) => (
                      <option key={location.id} value={location.id}>
                        {location.name}
                        {location.is_primary && ' (Principal)'}
                      </option>
                    ))}
                  </select>
                </div>
              )}
            </div>

            {/* Step 4: Continue Button */}
            <div className="flex justify-end">
              <Button
                variant="primary"
                size="lg"
                onClick={handleContinueToMapping}
                disabled={!canContinue}
              >
                Continuar al Mapeo →
              </Button>
            </div>
          </>
        )}

        {/* Story 4.2: Step 4 - Column Mapping & Format Detection */}
        {previewData && showMapping && (
          <>
            {/* Format Detection Display (AC#7) */}
            {previewData.format_detection && (
              <div className="mb-8">
                <h2 className="text-xl font-semibold text-gray-900 mb-4">
                  2. Detección de Formatos
                </h2>
                <FormatDetectionDisplay formatDetection={previewData.format_detection} />
              </div>
            )}

            {/* Column Mapper (AC#9-16) */}
            <div className="mb-8">
              <h2 className="text-xl font-semibold text-gray-900 mb-4">
                3. Mapeo de Columnas
              </h2>
              <ColumnMapper
                csvColumns={previewData.columns}
                suggestions={previewData.mapping_suggestions}
                previewRows={previewData.preview_rows}
                onMappingChange={setColumnMapping}
              />
            </div>

            {/* Action Buttons */}
            <div className="flex justify-between">
              <Button
                variant="secondary"
                size="lg"
                onClick={() => setShowMapping(false)}
              >
                ← Volver
              </Button>
              <Button
                variant="primary"
                size="lg"
                onClick={handleProceedToUpload}
              >
                Procesar Archivo →
              </Button>
            </div>
          </>
        )}
      </div>

      {/* Info Box */}
      <div className="bg-gray-50 border border-gray-200 rounded-lg p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-3">
          Formato de Archivo CSV
        </h3>
        <ul className="space-y-2 text-sm text-gray-700">
          <li className="flex items-start">
            <svg
              className="w-5 h-5 text-sky-500 mr-2 flex-shrink-0 mt-0.5"
              fill="currentColor"
              viewBox="0 0 20 20"
            >
              <path
                fillRule="evenodd"
                d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
                clipRule="evenodd"
              />
            </svg>
            <span>
              Debe incluir encabezados en la primera fila (columnas detectadas automáticamente)
            </span>
          </li>
          <li className="flex items-start">
            <svg
              className="w-5 h-5 text-sky-500 mr-2 flex-shrink-0 mt-0.5"
              fill="currentColor"
              viewBox="0 0 20 20"
            >
              <path
                fillRule="evenodd"
                d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
                clipRule="evenodd"
              />
            </svg>
            <span>Extensión: .csv</span>
          </li>
          <li className="flex items-start">
            <svg
              className="w-5 h-5 text-sky-500 mr-2 flex-shrink-0 mt-0.5"
              fill="currentColor"
              viewBox="0 0 20 20"
            >
              <path
                fillRule="evenodd"
                d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
                clipRule="evenodd"
              />
            </svg>
            <span>Tamaño máximo: 10 MB</span>
          </li>
          <li className="flex items-start">
            <svg
              className="w-5 h-5 text-sky-500 mr-2 flex-shrink-0 mt-0.5"
              fill="currentColor"
              viewBox="0 0 20 20"
            >
              <path
                fillRule="evenodd"
                d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
                clipRule="evenodd"
              />
            </svg>
            <span>Formato de números: Chileno (1.234,56) o US (1,234.56)</span>
          </li>
        </ul>
      </div>
    </div>
  )
}
