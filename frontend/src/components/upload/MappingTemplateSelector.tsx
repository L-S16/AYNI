/**
 * MappingTemplateSelector - Dropdown to select and apply saved mapping templates
 * Story 4.9 - Task 6: AC#4, AC#5
 *
 * Features:
 * - Dropdown showing saved templates for the location
 * - Default template marked with star
 * - Shows last used date
 * - "Apply" button to load template
 * - Option to clear selection and use auto-detection
 */

import { useState, useRef, useEffect } from 'react'
import { ChevronDown, Star, Clock, FileSpreadsheet, RefreshCw } from 'lucide-react'
import type { MappingTemplate } from '../../api/data'
import { POSBadge } from './POSBadge'

interface MappingTemplateSelectorProps {
  /** List of available templates for the location */
  templates: MappingTemplate[]
  /** Currently selected/applied template ID */
  selectedTemplateId: number | null
  /** Callback when a template is selected */
  onSelect: (template: MappingTemplate | null) => void
  /** Whether templates are currently loading */
  isLoading?: boolean
  /** Whether the selector is disabled */
  disabled?: boolean
}

export function MappingTemplateSelector({
  templates,
  selectedTemplateId,
  onSelect,
  isLoading = false,
  disabled = false,
}: MappingTemplateSelectorProps) {
  const [isOpen, setIsOpen] = useState(false)
  const dropdownRef = useRef<HTMLDivElement>(null)

  // Close dropdown when clicking outside
  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        setIsOpen(false)
      }
    }
    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

  const selectedTemplate = templates.find((t) => t.id === selectedTemplateId)

  // Format last used date in Spanish
  const formatLastUsed = (lastUsedAt: string | null): string => {
    if (!lastUsedAt) return 'Nunca usado'

    const date = new Date(lastUsedAt)
    const now = new Date()
    const diffMs = now.getTime() - date.getTime()
    const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24))

    if (diffDays === 0) return 'Hoy'
    if (diffDays === 1) return 'Ayer'
    if (diffDays < 7) return `Hace ${diffDays} días`
    if (diffDays < 30) return `Hace ${Math.floor(diffDays / 7)} semanas`
    return date.toLocaleDateString('es-CL')
  }

  // Handle template selection
  const handleSelect = (template: MappingTemplate | null) => {
    onSelect(template)
    setIsOpen(false)
  }

  if (isLoading) {
    return (
      <div className="flex items-center gap-2 text-sm text-gray-500">
        <RefreshCw className="w-4 h-4 animate-spin" />
        <span>Cargando plantillas...</span>
      </div>
    )
  }

  if (templates.length === 0) {
    return (
      <div className="flex items-center gap-2 text-sm text-gray-500">
        <FileSpreadsheet className="w-4 h-4" />
        <span>No hay plantillas guardadas</span>
      </div>
    )
  }

  return (
    <div ref={dropdownRef} className="relative">
      {/* Trigger Button */}
      <button
        type="button"
        onClick={() => !disabled && setIsOpen(!isOpen)}
        disabled={disabled}
        className={`
          flex items-center justify-between gap-2 w-full px-3 py-2
          border rounded-lg text-sm
          ${disabled
            ? 'bg-gray-100 text-gray-400 cursor-not-allowed'
            : 'bg-white hover:bg-gray-50 cursor-pointer'
          }
          ${isOpen ? 'border-blue-500 ring-2 ring-blue-500/20' : 'border-gray-300'}
        `}
      >
        <div className="flex items-center gap-2 min-w-0 flex-1">
          <FileSpreadsheet className="w-4 h-4 text-gray-400 flex-shrink-0" />
          {selectedTemplate ? (
            <div className="flex items-center gap-2 min-w-0 flex-1">
              <div className="flex items-center gap-1 min-w-0">
                {selectedTemplate.is_default && (
                  <Star className="w-3 h-3 text-yellow-500 flex-shrink-0" />
                )}
                <span className="truncate font-medium">{selectedTemplate.name}</span>
              </div>
              {/* Story 4-10: Show POS badge in trigger button (AC#5) */}
              {selectedTemplate.detected_pos_system && (
                <POSBadge
                  posSystem={selectedTemplate.detected_pos_system}
                  variant="inline"
                  size="sm"
                />
              )}
            </div>
          ) : (
            <span className="text-gray-500">Seleccionar plantilla</span>
          )}
        </div>
        <ChevronDown
          className={`w-4 h-4 text-gray-400 transition-transform ${
            isOpen ? 'rotate-180' : ''
          }`}
        />
      </button>

      {/* Dropdown Menu */}
      {isOpen && (
        <div className="absolute z-20 mt-1 w-full bg-white border border-gray-200 rounded-lg shadow-lg max-h-64 overflow-auto">
          {/* Auto-detection option */}
          <button
            type="button"
            onClick={() => handleSelect(null)}
            className={`
              w-full px-3 py-2 text-left text-sm hover:bg-gray-50
              flex items-center gap-2
              ${selectedTemplateId === null ? 'bg-blue-50 text-blue-700' : 'text-gray-700'}
            `}
          >
            <RefreshCw className="w-4 h-4" />
            <div>
              <div className="font-medium">Auto-detectar</div>
              <div className="text-xs text-gray-500">
                Usar detección automática de columnas
              </div>
            </div>
          </button>

          <div className="border-t border-gray-100" />

          {/* Template List */}
          {templates.map((template) => (
            <button
              key={template.id}
              type="button"
              onClick={() => handleSelect(template)}
              className={`
                w-full px-3 py-2 text-left text-sm hover:bg-gray-50
                ${template.id === selectedTemplateId ? 'bg-blue-50' : ''}
              `}
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-1 min-w-0">
                  {template.is_default && (
                    <Star className="w-3 h-3 text-yellow-500 flex-shrink-0" />
                  )}
                  <span
                    className={`truncate ${
                      template.id === selectedTemplateId
                        ? 'text-blue-700 font-medium'
                        : 'text-gray-900'
                    }`}
                  >
                    {template.name}
                  </span>
                </div>
                {/* Story 4-10: Enhanced POS badge (AC#5) */}
                {template.detected_pos_system && (
                  <POSBadge
                    posSystem={template.detected_pos_system}
                    variant="inline"
                    size="sm"
                    className="ml-auto"
                  />
                )}
              </div>
              <div className="flex items-center gap-1 mt-1 text-xs text-gray-500">
                <Clock className="w-3 h-3" />
                <span>{formatLastUsed(template.last_used_at)}</span>
                {template.location_id ? (
                  <span className="ml-2 text-gray-400">Esta ubicación</span>
                ) : (
                  <span className="ml-2 text-blue-500">Todas las ubicaciones</span>
                )}
              </div>
            </button>
          ))}
        </div>
      )}
    </div>
  )
}
