/**
 * CSV Upload Page - Full implementation for Epic 4 Story 4.1 + 4.2 + 4.4
 * Includes drag-and-drop upload, column mapping, format detection, and validation
 */

import { useState, useEffect, useRef, useCallback } from 'react'
import { Link } from 'react-router-dom'
import { getMyCompany, type Company, type Location } from '../api/companies'
import { useCompanyStore } from '../store/companyStore'
import {
  previewCSV,
  validateCSV,
  downloadRejectedRows,
  uploadCSV,
  getMappingTemplates,
  createMappingTemplate,
  type UploadPreviewResponse,
  type MappingTemplate,
} from '../api/data'
import { checkDemoRestrictions, getDemoUploadTooltip } from '../utils/demoRestrictions'
import { showError, showSuccess } from '../utils/toast'
import { Button } from '../components/common/Button'
import { Spinner } from '../components/common/Spinner'
import { CSVUploadZone } from '../components/upload/CSVUploadZone'
import { UploadPreview } from '../components/upload/UploadPreview'
import { UploadModeSelector } from '../components/upload/UploadModeSelector'
import { ColumnMapper } from '../components/upload/ColumnMapper'
import { FormatDetectionDisplay } from '../components/upload/FormatDetectionDisplay'
import { ValidationStatus, type ValidationState } from '../components/upload/ValidationStatus'
import { ValidationErrorReport } from '../components/upload/ValidationErrorReport'
import { ProcessingStatus } from '../components/upload/ProcessingStatus'
import { MappingTemplateSelector } from '../components/upload/MappingTemplateSelector'
import { SaveMappingDialog } from '../components/upload/SaveMappingDialog'
import type { ColumnMapping, ValidationResult, ColumnValidationResult, SystemColumn } from '../types/column-mapping'
import { REQUIRED_COLUMNS } from '../types/column-mapping'
import type { FormatDetectionResult } from '../utils/columnValidator'

// Type for format configuration per column
export type FormatConfigMap = Record<string, { numberFormat: string; dateFormat: string }>
// Type for column validation results
export type ColumnValidationResultMap = Record<string, ColumnValidationResult | null>

export type UploadMode = 'replace' | 'append'

export default function Upload() {
  // Get selected company ID from global store
  const { selectedCompanyId } = useCompanyStore()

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
  const [formatDetectionCollapsed, setFormatDetectionCollapsed] = useState(true) // Collapsed by default

  // Story 4.3: Format configuration state (lifted from ColumnMapper for persistence)
  const [formatConfigs, setFormatConfigs] = useState<FormatConfigMap>({})
  const [formatDetections, setFormatDetections] = useState<Record<string, FormatDetectionResult | null>>({})
  // Column validation results (lifted from ColumnMapper for persistence)
  const [columnValidationResults, setColumnValidationResults] = useState<ColumnValidationResultMap>({})

  // Story 4.4: Validation state
  const [validationState, setValidationState] = useState<ValidationState>('idle')
  const [validationResult, setValidationResult] = useState<ValidationResult | null>(null)
  const [validationProgress, setValidationProgress] = useState(0)
  const [showValidation, setShowValidation] = useState(false)
  const [skipInvalidRows, setSkipInvalidRows] = useState(false)
  const [isDownloadingRejected, setIsDownloadingRejected] = useState(false)
  const validationAbortRef = useRef<AbortController | null>(null)

  // Story 4.5: Processing state
  const [uploadId, setUploadId] = useState<number | null>(null)
  const [showProcessing, setShowProcessing] = useState(false)
  const [isUploading, setIsUploading] = useState(false)

  // AC#16: Mapping template state
  const [savedTemplates, setSavedTemplates] = useState<MappingTemplate[]>([])
  const [, setLoadedTemplateId] = useState<number | null>(null)
  const [isLoadingTemplates, setIsLoadingTemplates] = useState(false)
  // Story 4.9: Save mapping dialog state
  const [showSaveDialog, setShowSaveDialog] = useState(false)
  const [isSavingTemplate, setIsSavingTemplate] = useState(false)
  const [selectedTemplateId, setSelectedTemplateId] = useState<number | null>(null)

  // Load company and locations - uses selectedCompanyId from store
  useEffect(() => {
    async function loadData() {
      try {
        // Pass selectedCompanyId to get the correct company data
        const companyData = await getMyCompany(selectedCompanyId ?? undefined)
        setCompany(companyData)

        if (companyData) {
          // Use locations embedded in company response (already included from getMyCompany)
          const locationsData = companyData.locations || []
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
  }, [selectedCompanyId]) // Re-fetch when selected company changes

  // Load mapping templates when location changes
  useEffect(() => {
    async function loadTemplates() {
      if (!selectedLocationId) {
        setSavedTemplates([])
        return
      }

      setIsLoadingTemplates(true)
      try {
        const templates = await getMappingTemplates(selectedLocationId)
        setSavedTemplates(templates)
      } catch (err) {
        console.error('Error loading mapping templates:', err)
        // Non-critical error, don't show to user
      } finally {
        setIsLoadingTemplates(false)
      }
    }

    loadTemplates()
  }, [selectedLocationId])

  const restrictions = checkDemoRestrictions(company)

  // Handle file selection
  const handleFileSelect = async (file: File) => {
    setSelectedFile(file)
    setPreviewData(null)
    setShowMapping(false)
    setIsPreviewLoading(true)

    try {
      // Call backend API for preview (AC#5, Story 4.2: AC#7)
      const preview = await previewCSV(file)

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
    // Reset format state
    setFormatConfigs({})
    setFormatDetections({})
    setColumnValidationResults({})
    // Reset validation state
    setShowValidation(false)
    setValidationState('idle')
    setValidationResult(null)
    setValidationProgress(0)
    setSkipInvalidRows(false)
    // Reset template state
    setLoadedTemplateId(null)
    setSelectedTemplateId(null)
  }

  // Story 4.2: Handle continue to mapping
  const handleContinueToMapping = () => {
    if (!selectedFile || !selectedLocationId) {
      showError('Por favor selecciona una ubicación')
      return
    }

    // AC#16: Apply saved template if one exists and matches the CSV columns
    if (savedTemplates.length > 0 && previewData) {
      // Find the default template, or the first one
      const template = savedTemplates.find(t => t.is_default) || savedTemplates[0]

      // Check if template columns match CSV columns
      const csvColumnSet = new Set(previewData.columns)
      const templateColumns = Object.keys(template.mapping_config)
      const matchingColumns = templateColumns.filter(col => csvColumnSet.has(col))

      // Apply template if at least 50% of template columns exist in CSV
      if (matchingColumns.length >= templateColumns.length * 0.5) {
        // Apply mapping config (filter to only columns that exist in this CSV)
        const applicableMapping: ColumnMapping = {}
        for (const [csvCol, systemCol] of Object.entries(template.mapping_config)) {
          if (csvColumnSet.has(csvCol)) {
            applicableMapping[csvCol] = systemCol as SystemColumn
          }
        }
        setColumnMapping(applicableMapping)

        // Apply format config
        if (template.format_config) {
          // The format_config from template is global, apply to all mapped columns
          const newFormatConfigs: FormatConfigMap = {}
          for (const csvCol of Object.keys(applicableMapping)) {
            newFormatConfigs[csvCol] = {
              numberFormat: template.format_config.number_format || 'chilean',
              dateFormat: template.format_config.date_format || 'DD/MM/YYYY',
            }
          }
          setFormatConfigs(newFormatConfigs)
        }

        setLoadedTemplateId(template.id)
        showSuccess(`Plantilla "${template.name}" aplicada automáticamente`)
      }
    }

    setShowMapping(true)
  }

  // Story 4.9: Handle template selection from dropdown
  const handleTemplateSelect = (template: MappingTemplate | null) => {
    if (!template) {
      // User chose "Auto-detect" - clear manual template selection
      setSelectedTemplateId(null)
      setLoadedTemplateId(null)
      // Reset to auto-detected mapping
      setColumnMapping({})
      setFormatConfigs({})
      showSuccess('Se usará detección automática de columnas')
      return
    }

    // Apply the selected template
    if (previewData) {
      const csvColumnSet = new Set(previewData.columns)
      const templateColumns = Object.keys(template.mapping_config)
      const matchingColumns = templateColumns.filter(col => csvColumnSet.has(col))

      if (matchingColumns.length === 0) {
        showError('Esta plantilla no coincide con las columnas del archivo')
        return
      }

      // Apply mapping config (filter to only columns that exist in this CSV)
      const applicableMapping: ColumnMapping = {}
      for (const [csvCol, systemCol] of Object.entries(template.mapping_config)) {
        if (csvColumnSet.has(csvCol)) {
          applicableMapping[csvCol] = systemCol as SystemColumn
        }
      }
      setColumnMapping(applicableMapping)

      // Apply format config
      if (template.format_config) {
        const newFormatConfigs: FormatConfigMap = {}
        for (const csvCol of Object.keys(applicableMapping)) {
          newFormatConfigs[csvCol] = {
            numberFormat: template.format_config.number_format || 'chilean',
            dateFormat: template.format_config.date_format || 'DD/MM/YYYY',
          }
        }
        setFormatConfigs(newFormatConfigs)
      }

      setSelectedTemplateId(template.id)
      setLoadedTemplateId(template.id)
      showSuccess(`Plantilla "${template.name}" aplicada`)
    }
  }

  // Story 4.9: Handle save template from dialog
  const handleSaveTemplate = async (name: string, isDefault: boolean) => {
    if (!selectedLocationId || !previewData) return

    setIsSavingTemplate(true)
    try {
      // Build mapping config from current state
      const mappingConfig: Record<string, string> = {}
      for (const [csvCol, systemCol] of Object.entries(columnMapping)) {
        if (systemCol) {
          mappingConfig[csvCol] = systemCol
        }
      }

      // Build format config
      const configuredFormats = Object.values(formatConfigs)
      const userNumberFormat = configuredFormats.find(f => f?.numberFormat)?.numberFormat
      const userDateFormat = configuredFormats.find(f => f?.dateFormat)?.dateFormat

      const formatConfig = {
        number_format: userNumberFormat ||
                       previewData.format_detection?.number_format ||
                       'chilean',
        date_format: userDateFormat ||
                     previewData.format_detection?.date_format ||
                     'DD/MM/YYYY',
      }

      // Create new template
      const newTemplate = await createMappingTemplate({
        name,
        mapping_config: mappingConfig,
        format_config: formatConfig,
        detected_pos_system: previewData.format_detection?.detected_pos_system || null,
        location_id: selectedLocationId,
        is_default: isDefault,
      })

      // Add to saved templates list
      setSavedTemplates(prev => {
        // If new template is default, clear is_default from others
        if (isDefault) {
          return [...prev.map(t => ({ ...t, is_default: false })), newTemplate]
        }
        return [...prev, newTemplate]
      })

      setSelectedTemplateId(newTemplate.id)
      setLoadedTemplateId(newTemplate.id)
      setShowSaveDialog(false)
      showSuccess(`Plantilla "${name}" guardada exitosamente`)
    } catch (err) {
      console.error('Error saving template:', err)
      showError('Error al guardar la plantilla')
    } finally {
      setIsSavingTemplate(false)
    }
  }

  // Story 4.4: Cancel validation
  const handleCancelValidation = useCallback(() => {
    if (validationAbortRef.current) {
      validationAbortRef.current.abort()
      validationAbortRef.current = null
    }
    setValidationState('idle')
    setValidationProgress(0)
    setShowValidation(false)
  }, [])

  // Story 4.4: Start validation
  const handleProceedToUpload = async () => {
    // AC#15: Check all required columns are mapped
    const mappedSystemColumns = new Set(Object.values(columnMapping).filter(Boolean))
    const allRequiredMapped = REQUIRED_COLUMNS.every((col) => mappedSystemColumns.has(col))

    if (!allRequiredMapped) {
      showError('Por favor mapea todas las columnas requeridas antes de continuar')
      return
    }

    if (!selectedFile || !selectedLocationId || !previewData) {
      showError('Información faltante para validación')
      return
    }

    // Start validation
    setShowValidation(true)
    setValidationState('validating')
    setValidationProgress(0)
    setValidationResult(null)
    setSkipInvalidRows(false)

    // Create abort controller
    validationAbortRef.current = new AbortController()

    // Simulate progress (since backend doesn't stream progress)
    const progressInterval = setInterval(() => {
      setValidationProgress((prev) => {
        if (prev >= 90) {
          clearInterval(progressInterval)
          return 90
        }
        return prev + Math.random() * 15
      })
    }, 200)

    try {
      // Build validation request - use user-configured formats if available
      // Merge all column-specific format configs into a single format config
      // Use the most recent user-configured format or fall back to detected
      const detectedFormat = previewData.format_detection || {
        detected_format: 'chilean',
        date_format: 'DD/MM/YYYY',
        number_format: 'chilean',
        confidence: 0.8,
      }

      // Check if user has overridden formats - look for any configured column
      // (When template is loaded, all mapped columns share the same format)
      const configuredFormats = Object.values(formatConfigs)
      const userNumberFormat = configuredFormats.find(f => f?.numberFormat)?.numberFormat
      const userDateFormat = configuredFormats.find(f => f?.dateFormat)?.dateFormat

      // Convert columnMapping to Record<string, string> by filtering out null values
      const mappingConfig: Record<string, string> = {}
      for (const [csvCol, systemCol] of Object.entries(columnMapping)) {
        if (systemCol) {
          mappingConfig[csvCol] = systemCol
        }
      }

      const validationRequest = {
        mapping_config: mappingConfig,
        format_config: {
          number_format: (userNumberFormat || detectedFormat.number_format) as 'chilean' | 'us',
          date_format: (userDateFormat || detectedFormat.date_format) as 'DD/MM/YYYY' | 'YYYY-MM-DD' | 'MM/DD/YYYY',
        },
        upload_mode: uploadMode,
        location_id: selectedLocationId,
      }

      const result = await validateCSV(selectedFile, validationRequest)

      clearInterval(progressInterval)
      setValidationProgress(100)
      setValidationResult(result)

      if (result.is_valid) {
        setValidationState('success')
        showSuccess(`✓ ${result.total_rows.toLocaleString('es-CL')} filas validadas exitosamente`)
      } else {
        setValidationState('error')
        showError(`Se encontraron ${result.error_count} errores de validación`)
      }
    } catch (err) {
      clearInterval(progressInterval)
      console.error('Validation error:', err)
      setValidationState('error')
      setValidationResult(null)
      showError(err instanceof Error ? err.message : 'Error al validar el archivo')
    }
  }

  // Story 4.4: Download rejected rows
  const handleDownloadRejected = async () => {
    if (!selectedFile || !selectedLocationId || !previewData) return

    setIsDownloadingRejected(true)
    try {
      // Use same format logic as validation
      const detectedFormat = previewData.format_detection || {
        detected_format: 'chilean',
        date_format: 'DD/MM/YYYY',
        number_format: 'chilean',
        confidence: 0.8,
      }
      const configuredFormats = Object.values(formatConfigs)
      const userNumberFormat = configuredFormats.find(f => f?.numberFormat)?.numberFormat
      const userDateFormat = configuredFormats.find(f => f?.dateFormat)?.dateFormat

      // Convert columnMapping to Record<string, string> by filtering out null values
      const mappingConfig: Record<string, string> = {}
      for (const [csvCol, systemCol] of Object.entries(columnMapping)) {
        if (systemCol) {
          mappingConfig[csvCol] = systemCol
        }
      }

      const validationRequest = {
        mapping_config: mappingConfig,
        format_config: {
          number_format: (userNumberFormat || detectedFormat.number_format) as 'chilean' | 'us',
          date_format: (userDateFormat || detectedFormat.date_format) as 'DD/MM/YYYY' | 'YYYY-MM-DD' | 'MM/DD/YYYY',
        },
        upload_mode: uploadMode,
        location_id: selectedLocationId,
      }

      const blob = await downloadRejectedRows(selectedFile, validationRequest)

      // Create download link
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      const timestamp = new Date().toISOString().slice(0, 19).replace(/[:-]/g, '')
      const originalName = selectedFile.name.replace('.csv', '')
      a.download = `rejected_rows_${originalName}_${timestamp}.csv`
      document.body.appendChild(a)
      a.click()
      window.URL.revokeObjectURL(url)
      document.body.removeChild(a)

      showSuccess('Archivo de filas rechazadas descargado')
    } catch (err) {
      console.error('Download error:', err)
      showError('Error al descargar filas rechazadas')
    } finally {
      setIsDownloadingRejected(false)
    }
  }

  // Story 4.4: Retry validation (go back to fix file)
  const handleRetryValidation = () => {
    setShowValidation(false)
    setValidationState('idle')
    setValidationResult(null)
    setValidationProgress(0)
    setSkipInvalidRows(false)
    // Go back to upload zone to select corrected file
    setShowMapping(false)
    setSelectedFile(null)
    setPreviewData(null)
  }

  // Story 4.5: Continue to processing - Upload CSV and show processing status
  const handleContinueToProcessing = async () => {
    if (!validationResult?.is_valid && !skipInvalidRows) {
      showError('Debe corregir los errores o seleccionar "Omitir filas inválidas"')
      return
    }

    if (!selectedFile || !selectedLocationId || !previewData) {
      showError('Falta información para procesar')
      return
    }

    try {
      setIsUploading(true)

      // Build mapping config: map CSV columns to system columns
      // columnMapping is { [csvColumn: string]: SystemColumn | null }
      // Backend expects { csv_column: system_column } format
      const mappingConfig: Record<string, string> = {}
      for (const [csvCol, systemCol] of Object.entries(columnMapping)) {
        if (systemCol) {
          mappingConfig[csvCol] = systemCol
        }
      }

      // Build format config from detected/overridden formats
      // Note: backend returns format_detection.number_format and format_detection.date_format
      // The formatConfigs keys are CSV column names, so we need to check any configured column
      const configuredFormats = Object.values(formatConfigs)
      const userNumberFormat = configuredFormats.find(f => f?.numberFormat)?.numberFormat
      const userDateFormat = configuredFormats.find(f => f?.dateFormat)?.dateFormat

      const numberFormat = userNumberFormat ||
                          previewData.format_detection?.number_format ||
                          'us'  // Default to US (period decimal)
      const dateFormat = userDateFormat ||
                        previewData.format_detection?.date_format ||
                        'DD/MM/YYYY'

      // Upload CSV file
      const response = await uploadCSV(selectedFile, {
        location_id: selectedLocationId,
        upload_mode: uploadMode.toUpperCase() as 'REPLACE' | 'APPEND',
        mapping_config: mappingConfig,
        format_config: {
          number_format: numberFormat as 'chilean' | 'us',
          date_format: dateFormat as 'DD/MM/YYYY' | 'YYYY-MM-DD' | 'MM/DD/YYYY',
        },
      })

      // Store upload ID and show processing status
      setUploadId(response.upload_id)
      setShowProcessing(true)
      setShowValidation(false)

    } catch (err) {
      console.error('Error uploading CSV:', err)
      showError('Error al subir archivo. Por favor intente nuevamente.')
    } finally {
      setIsUploading(false)
    }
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

  // Determine if we're in mapping/validation/processing view (compact mode)
  const isCompactMode = showMapping || showValidation || showProcessing

  // Determine current workflow step for breadcrumbs
  const getCurrentStep = (): 'upload' | 'mapping' | 'validation' | 'processing' => {
    if (showProcessing) return 'processing'
    if (showValidation) return 'validation'
    if (showMapping) return 'mapping'
    return 'upload'
  }
  const currentStep = getCurrentStep()

  return (
    <div className="max-w-6xl mx-auto px-4 py-8">
      {/* Breadcrumb Navigation */}
      <nav className={isCompactMode ? "mb-2" : "mb-6"} aria-label="Breadcrumb">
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

      {/* Workflow Step Indicator */}
      <div className="mb-6">
        <div className="flex items-center justify-center">
          <ol className="flex items-center space-x-2 sm:space-x-4">
            {/* Step 1: Upload */}
            <li className="flex items-center">
              <button
                onClick={() => {
                  if (currentStep !== 'upload' && previewData) {
                    setShowValidation(false)
                    setShowMapping(false)
                  }
                }}
                disabled={currentStep === 'upload' || validationState === 'validating'}
                className={`flex items-center ${currentStep !== 'upload' && previewData ? 'cursor-pointer hover:opacity-80' : 'cursor-default'}`}
              >
                <span
                  className={`flex items-center justify-center w-8 h-8 rounded-full border-2 text-sm font-medium transition-colors ${
                    currentStep === 'upload'
                      ? 'border-sky-600 bg-sky-600 text-white'
                      : 'border-sky-600 bg-sky-50 text-sky-600'
                  }`}
                >
                  {currentStep !== 'upload' ? (
                    <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                      <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
                    </svg>
                  ) : '1'}
                </span>
                <span className={`ml-2 text-sm font-medium hidden sm:inline ${
                  currentStep === 'upload' ? 'text-sky-600' : 'text-gray-600'
                }`}>
                  Subir
                </span>
              </button>
            </li>

            {/* Connector */}
            <li className="flex-shrink-0">
              <div className={`w-8 sm:w-16 h-0.5 ${currentStep !== 'upload' ? 'bg-sky-600' : 'bg-gray-300'}`} />
            </li>

            {/* Step 2: Mapping */}
            <li className="flex items-center">
              <button
                onClick={() => {
                  if ((currentStep === 'validation' || currentStep === 'processing') && validationState !== 'validating') {
                    setShowValidation(false)
                    setShowProcessing(false)
                  }
                }}
                disabled={currentStep === 'upload' || currentStep === 'mapping' || validationState === 'validating'}
                className={`flex items-center ${(currentStep === 'validation' || currentStep === 'processing') && validationState !== 'validating' ? 'cursor-pointer hover:opacity-80' : 'cursor-default'}`}
              >
                <span
                  className={`flex items-center justify-center w-8 h-8 rounded-full border-2 text-sm font-medium transition-colors ${
                    currentStep === 'mapping'
                      ? 'border-sky-600 bg-sky-600 text-white'
                      : (currentStep === 'validation' || currentStep === 'processing')
                        ? 'border-sky-600 bg-sky-50 text-sky-600'
                        : 'border-gray-300 bg-white text-gray-400'
                  }`}
                >
                  {(currentStep === 'validation' || currentStep === 'processing') ? (
                    <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                      <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
                    </svg>
                  ) : '2'}
                </span>
                <span className={`ml-2 text-sm font-medium hidden sm:inline ${
                  currentStep === 'mapping' ? 'text-sky-600' : (currentStep === 'validation' || currentStep === 'processing') ? 'text-gray-600' : 'text-gray-400'
                }`}>
                  Mapeo
                </span>
              </button>
            </li>

            {/* Connector */}
            <li className="flex-shrink-0">
              <div className={`w-8 sm:w-16 h-0.5 ${currentStep === 'validation' || currentStep === 'processing' ? 'bg-sky-600' : 'bg-gray-300'}`} />
            </li>

            {/* Step 3: Validation */}
            <li className="flex items-center">
              <span
                className={`flex items-center justify-center w-8 h-8 rounded-full border-2 text-sm font-medium transition-colors ${
                  currentStep === 'validation'
                    ? 'border-sky-600 bg-sky-600 text-white'
                    : currentStep === 'processing'
                      ? 'border-sky-600 bg-sky-50 text-sky-600'
                      : 'border-gray-300 bg-white text-gray-400'
                }`}
              >
                {currentStep === 'processing' ? (
                  <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                    <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
                  </svg>
                ) : '3'}
              </span>
              <span className={`ml-2 text-sm font-medium hidden sm:inline ${
                currentStep === 'validation' ? 'text-sky-600' : currentStep === 'processing' ? 'text-gray-600' : 'text-gray-400'
              }`}>
                Validación
              </span>
            </li>

            {/* Connector */}
            <li className="flex-shrink-0">
              <div className={`w-8 sm:w-16 h-0.5 ${currentStep === 'processing' ? 'bg-sky-600' : 'bg-gray-300'}`} />
            </li>

            {/* Step 4: Processing */}
            <li className="flex items-center">
              <span
                className={`flex items-center justify-center w-8 h-8 rounded-full border-2 text-sm font-medium transition-colors ${
                  currentStep === 'processing'
                    ? 'border-sky-600 bg-sky-600 text-white'
                    : 'border-gray-300 bg-white text-gray-400'
                }`}
              >
                4
              </span>
              <span className={`ml-2 text-sm font-medium hidden sm:inline ${
                currentStep === 'processing' ? 'text-sky-600' : 'text-gray-400'
              }`}>
                Procesar
              </span>
            </li>
          </ol>
        </div>
      </div>

      {/* Page Header - Compact in mapping view */}
      {!isCompactMode && (
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900">Subir Datos CSV</h1>
          <p className="mt-2 text-gray-600">
            Sube tus archivos CSV de transacciones para análisis
          </p>
        </div>
      )}

      {/* Company/Location Context Info - Compact single line in mapping view */}
      <div className={`${isCompactMode ? 'mb-3' : 'mb-6'} bg-gray-50 border border-gray-200 rounded-lg ${isCompactMode ? 'px-4 py-2' : 'p-4'}`}>
        <div className={`flex ${isCompactMode ? 'items-center flex-wrap gap-x-4 gap-y-1' : 'items-start'}`}>
          <svg
            className={`${isCompactMode ? 'w-4 h-4' : 'w-5 h-5'} text-gray-500 flex-shrink-0 ${isCompactMode ? '' : 'mr-3 mt-0.5'}`}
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
          {isCompactMode ? (
            <>
              <span className="text-sm text-gray-600">
                <span className="font-medium text-gray-900">{company.name}</span>
                {company.identifier && (
                  <span className="text-gray-500"> • RUT: {company.identifier}</span>
                )}
              </span>
              <span className="text-gray-300">|</span>
              <span className="text-sm text-gray-600">
                Ubicación: <span className="font-medium">{
                  locations.length === 1
                    ? locations[0].name
                    : locations.find((l) => l.id === selectedLocationId)?.name || 'No seleccionada'
                }</span>
              </span>
              {selectedFile && (
                <>
                  <span className="text-gray-300">|</span>
                  <span className="text-sm text-gray-600">
                    Archivo: <span className="font-medium">{selectedFile.name}</span>
                    <span className="text-gray-400 ml-1">({(selectedFile.size / (1024 * 1024)).toFixed(2)} MB)</span>
                  </span>
                </>
              )}
            </>
          ) : (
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
          )}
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
        {previewData && showMapping && !showValidation && !showProcessing && (
          <>
            {/* Format Detection Display (AC#7) - Collapsible */}
            {previewData.format_detection && (
              <div className="mb-4">
                <button
                  onClick={() => setFormatDetectionCollapsed(!formatDetectionCollapsed)}
                  className="flex items-center gap-2 text-sm font-medium text-gray-700 hover:text-gray-900 mb-2"
                >
                  <svg
                    className={`w-4 h-4 transition-transform ${formatDetectionCollapsed ? '' : 'rotate-90'}`}
                    fill="none"
                    viewBox="0 0 24 24"
                    stroke="currentColor"
                  >
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                  </svg>
                  <span>Formatos Detectados (AC#7)</span>
                  {formatDetectionCollapsed && (
                    <span className="text-xs text-gray-500 font-normal ml-2">
                      Números: {previewData.format_detection.number_format === 'chilean' ? 'Chileno (1.234,56)' : 'US (1,234.56)'}
                      {' • '}
                      Fechas: {previewData.format_detection.date_format}
                    </span>
                  )}
                </button>
                {!formatDetectionCollapsed && (
                  <FormatDetectionDisplay formatDetection={previewData.format_detection} />
                )}
              </div>
            )}

            {/* Story 4.9: Template Selector and Save Button */}
            <div className="mb-4 flex items-center justify-between gap-4">
              <div className="flex-1 max-w-xs">
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Plantilla de mapeo
                </label>
                <MappingTemplateSelector
                  templates={savedTemplates}
                  selectedTemplateId={selectedTemplateId}
                  onSelect={handleTemplateSelect}
                  isLoading={isLoadingTemplates}
                />
              </div>
              <div className="flex items-end">
                <Button
                  variant="secondary"
                  size="sm"
                  onClick={() => setShowSaveDialog(true)}
                  disabled={Object.keys(columnMapping).filter(k => columnMapping[k]).length === 0}
                >
                  💾 Guardar como plantilla
                </Button>
              </div>
            </div>

            {/* Column Mapper (AC#9-16) */}
            <div className="mb-4">
              <h2 className="text-base font-semibold text-gray-900 mb-2">
                Mapeo de Columnas
              </h2>
              <ColumnMapper
                csvColumns={previewData.columns}
                suggestions={previewData.mapping_suggestions}
                previewRows={previewData.preview_rows}
                sampledDateRows={previewData.sampled_date_rows}
                initialMapping={columnMapping}
                onMappingChange={setColumnMapping}
                formatConfigs={formatConfigs}
                formatDetections={formatDetections}
                onFormatConfigChange={setFormatConfigs}
                onFormatDetectionChange={setFormatDetections}
                validationResults={columnValidationResults}
                onValidationResultsChange={setColumnValidationResults}
              />
            </div>

            {/* Action Buttons - Compact */}
            <div className="flex justify-between pt-2 border-t border-gray-200">
              <Button
                variant="secondary"
                size="md"
                onClick={() => setShowMapping(false)}
              >
                ← Volver
              </Button>
              <Button
                variant="primary"
                size="md"
                onClick={handleProceedToUpload}
              >
                Validar y Procesar →
              </Button>
            </div>
          </>
        )}

        {/* Story 4.4: Step 5 - Validation Status */}
        {showValidation && !showProcessing && (
          <>
            <div className="mb-8">
              <h2 className="text-xl font-semibold text-gray-900 mb-4">
                4. Validación del Archivo
              </h2>

              {/* Validation Status Component */}
              <ValidationStatus
                state={validationState}
                result={validationResult}
                progress={validationProgress}
                onRetry={handleRetryValidation}
              />

              {/* Cancel button during validation */}
              {validationState === 'validating' && (
                <div className="mt-4 flex justify-center">
                  <Button
                    variant="secondary"
                    size="md"
                    onClick={handleCancelValidation}
                  >
                    Cancelar Validación
                  </Button>
                </div>
              )}
            </div>

            {/* Error Report (only shown when validation fails) */}
            {validationState === 'error' && validationResult && (
              <div className="mb-8">
                <ValidationErrorReport
                  result={validationResult}
                  onDownloadRejected={handleDownloadRejected}
                  isDownloading={isDownloadingRejected}
                />
              </div>
            )}

            {/* Skip Invalid Rows Checkbox (when errors exist) */}
            {validationState === 'error' && validationResult && validationResult.valid_rows > 0 && (
              <div className="mb-6 p-4 border border-yellow-200 bg-yellow-50 rounded-lg">
                <label className="flex items-start gap-3 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={skipInvalidRows}
                    onChange={(e) => setSkipInvalidRows(e.target.checked)}
                    className="mt-1 h-4 w-4 text-sky-600 border-gray-300 rounded focus:ring-sky-500"
                  />
                  <div>
                    <span className="font-medium text-yellow-900">
                      Omitir filas inválidas y continuar
                    </span>
                    <p className="text-sm text-yellow-700 mt-1">
                      Se procesarán {validationResult.valid_rows.toLocaleString('es-CL')} de{' '}
                      {validationResult.total_rows.toLocaleString('es-CL')} filas.
                      Las {(validationResult.total_rows - validationResult.valid_rows).toLocaleString('es-CL')}{' '}
                      filas con errores serán ignoradas.
                    </p>
                  </div>
                </label>
              </div>
            )}

            {/* Action Buttons */}
            <div className="flex justify-between">
              <Button
                variant="secondary"
                size="lg"
                onClick={() => {
                  setShowValidation(false)
                  setValidationState('idle')
                  setValidationResult(null)
                }}
                disabled={validationState === 'validating'}
              >
                ← Volver al Mapeo
              </Button>

              {/* Continue to Processing - only enabled when valid OR skipInvalidRows is checked */}
              {(validationState === 'success' || (validationState === 'error' && skipInvalidRows)) && (
                <Button
                  variant="primary"
                  size="lg"
                  onClick={handleContinueToProcessing}
                  disabled={isUploading}
                >
                  {isUploading ? 'Subiendo...' : 'Continuar al Procesamiento →'}
                </Button>
              )}
            </div>
          </>
        )}

        {/* Story 4.5: Step 6 - Processing Status (dedicated view) */}
        {showProcessing && uploadId && (
          <div className="bg-white rounded-lg shadow-lg p-8">
            <h2 className="text-xl font-semibold text-gray-900 mb-6 text-center">
              Procesamiento de Datos
            </h2>

            <ProcessingStatus
              uploadId={uploadId}
              onComplete={() => {
                // Processing completed - user can navigate to dashboard
                showSuccess('¡Datos procesados exitosamente!')
              }}
              onError={() => {
                // Processing failed - allow going back to retry
                // Error toast is shown by ProcessingStatus component
              }}
            />

            {/* Back button - allows going back to fix and retry on failure */}
            <div className="mt-6 pt-6 border-t border-gray-200 text-center">
              <Button
                variant="secondary"
                size="md"
                onClick={() => {
                  setShowProcessing(false)
                  setUploadId(null)
                  // Go back to validation step to review/retry
                  setShowValidation(true)
                }}
              >
                ← Volver al paso anterior
              </Button>
            </div>
          </div>
        )}
      </div>

      {/* Info Box - hide during processing for cleaner view */}
      {!showProcessing && (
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
      )}

      {/* Story 4.9: Save Mapping Dialog */}
      <SaveMappingDialog
        isOpen={showSaveDialog}
        onClose={() => setShowSaveDialog(false)}
        onSave={handleSaveTemplate}
        suggestedName={selectedFile?.name.replace(/\.csv$/i, '') || ''}
        hasExistingDefault={savedTemplates.some(t => t.is_default)}
        detectedPosSystem={previewData?.format_detection?.detected_pos_system || null}
        isSaving={isSavingTemplate}
      />
    </div>
  )
}
