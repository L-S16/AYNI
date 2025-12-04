/**
 * Column mapping types for CSV upload
 * Story 4.2 - Task 3
 */

// Confidence levels for auto-detected mappings
export type ConfidenceLevel = 'high' | 'medium' | 'low'

// System column names (matches backend enum)
export type SystemColumn =
  // Required
  | 'in_dt'
  | 'in_trans_id'
  | 'in_product_id'
  | 'in_quantity'
  | 'in_price_total'
  // Optional
  | 'in_trans_type'
  | 'in_customer_id'
  | 'in_description'
  | 'in_category'
  | 'in_unit_type'
  | 'in_stock'
  // Inferable
  | 'in_cost_unit'
  | 'in_cost_total'
  | 'in_price_unit'
  | 'in_discount_total'
  | 'in_commission_total'
  | 'in_margin'

// Column mapping suggestion from backend
export interface ColumnMappingSuggestion {
  csv_column: string
  system_column: SystemColumn
  confidence: ConfidenceLevel
  sample_values: string[]
  reason: string
}

// Format detection result
export interface FormatDetectionResult {
  number_format: 'chilean' | 'us'
  number_confidence: ConfidenceLevel
  date_format: 'DD/MM/YYYY' | 'YYYY-MM-DD' | 'MM/DD/YYYY'
  date_confidence: ConfidenceLevel
  detected_pos_system: string | null
  pos_badge_eligible: boolean
}

// Upload preview response (enhanced with Story 4.2 data)
export interface UploadPreviewData {
  columns: string[]
  preview_rows: Record<string, string>[]
  row_count: number
  file_size_mb: number
  // Story 4.2 additions
  mapping_suggestions: ColumnMappingSuggestion[]
  format_detection: FormatDetectionResult | null
  // Smart-sampled rows with unambiguous dates for format detection
  sampled_date_rows?: Record<string, string>[]
}

// Column mapping configuration (user-selected)
export interface ColumnMapping {
  [csvColumn: string]: SystemColumn | null
}

// Data types for system columns (used for format override filtering)
export type ColumnDataType = 'date' | 'number' | 'text' | 'integer'

// Metadata about system columns
export interface SystemColumnMetadata {
  name: SystemColumn
  label: string
  required: boolean
  description: string
  dataType: ColumnDataType // Used to show relevant format options
}

// Required system columns
export const REQUIRED_COLUMNS: SystemColumn[] = [
  'in_dt',
  'in_trans_id',
  'in_product_id',
  'in_quantity',
  'in_price_total',
]

// System column metadata for UI display
export const SYSTEM_COLUMN_METADATA: Record<SystemColumn, SystemColumnMetadata> = {
  // Required columns
  in_dt: {
    name: 'in_dt',
    label: 'Fecha de Transacción',
    required: true,
    description: 'Fecha y hora de la transacción',
    dataType: 'date',
  },
  in_trans_id: {
    name: 'in_trans_id',
    label: 'ID de Transacción',
    required: true,
    description: 'Identificador único de la transacción',
    dataType: 'text',
  },
  in_product_id: {
    name: 'in_product_id',
    label: 'ID de Producto',
    required: true,
    description: 'Identificador del producto vendido',
    dataType: 'text',
  },
  in_quantity: {
    name: 'in_quantity',
    label: 'Cantidad',
    required: true,
    description: 'Cantidad de unidades vendidas',
    dataType: 'number',
  },
  in_price_total: {
    name: 'in_price_total',
    label: 'Precio Total',
    required: true,
    description: 'Precio total de la transacción',
    dataType: 'number',
  },
  // Optional columns
  in_trans_type: {
    name: 'in_trans_type',
    label: 'Tipo de Transacción',
    required: false,
    description: 'Tipo de transacción (venta, devolución, etc.)',
    dataType: 'text',
  },
  in_customer_id: {
    name: 'in_customer_id',
    label: 'ID de Cliente',
    required: false,
    description: 'Identificador del cliente',
    dataType: 'text',
  },
  in_description: {
    name: 'in_description',
    label: 'Descripción',
    required: false,
    description: 'Descripción del producto o transacción',
    dataType: 'text',
  },
  in_category: {
    name: 'in_category',
    label: 'Categoría',
    required: false,
    description: 'Categoría del producto',
    dataType: 'text',
  },
  in_unit_type: {
    name: 'in_unit_type',
    label: 'Tipo de Unidad',
    required: false,
    description: 'Tipo de unidad (kg, unidades, etc.)',
    dataType: 'text',
  },
  in_stock: {
    name: 'in_stock',
    label: 'Stock',
    required: false,
    description: 'Nivel de stock del producto',
    dataType: 'integer',
  },
  // Inferable columns
  in_cost_unit: {
    name: 'in_cost_unit',
    label: 'Costo Unitario',
    required: false,
    description: 'Costo por unidad',
    dataType: 'number',
  },
  in_cost_total: {
    name: 'in_cost_total',
    label: 'Costo Total',
    required: false,
    description: 'Costo total de la transacción',
    dataType: 'number',
  },
  in_price_unit: {
    name: 'in_price_unit',
    label: 'Precio Unitario',
    required: false,
    description: 'Precio por unidad',
    dataType: 'number',
  },
  in_discount_total: {
    name: 'in_discount_total',
    label: 'Descuento Total',
    required: false,
    description: 'Descuento aplicado a la transacción',
    dataType: 'number',
  },
  in_commission_total: {
    name: 'in_commission_total',
    label: 'Comisión Total',
    required: false,
    description: 'Comisión total de la transacción',
    dataType: 'number',
  },
  in_margin: {
    name: 'in_margin',
    label: 'Margen',
    required: false,
    description: 'Margen de beneficio',
    dataType: 'number',
  },
}

// Column validation request (Story 4.2 - Dynamic Validation)
export interface ColumnValidationRequest {
  system_column: SystemColumn
  sample_values: string[]
}

// Column validation result (Story 4.2 - Dynamic Validation)
export interface ColumnValidationResult {
  confidence: ConfidenceLevel | null
  reason: string
  expected_format: string
  expected_example: string
  is_valid: boolean
}

// ============================================================================
// Validation Types (Story 4.4 - AC#2, AC#9)
// ============================================================================

// Upload mode for CSV validation
export type UploadMode = 'replace' | 'append'

// Validation error for a specific row/column
export interface ValidationError {
  row_number: number
  column: string
  value: string
  error_type: string
  message: string
  suggested_fix: string | null
}

// Result of CSV validation
export interface ValidationResult {
  is_valid: boolean
  total_rows: number
  valid_rows: number
  error_count: number
  warning_count: number
  errors: ValidationError[]
  warnings: ValidationError[]
}

// Validation request body
export interface ValidationRequest {
  mapping_config: Record<string, string>
  format_config: {
    number_format: 'chilean' | 'us'
    date_format: 'DD/MM/YYYY' | 'YYYY-MM-DD' | 'MM/DD/YYYY'
  }
  upload_mode: UploadMode
  location_id: number
}
