/**
 * MappingTemplatesManager - Manage saved mapping templates from Settings page
 * Story 4.9 - Task 8: AC#5, AC#6
 *
 * Features:
 * - List all templates for the company's locations
 * - Edit template name
 * - Set/unset default template
 * - Delete templates
 * - Filter by location
 */

import { useState, useEffect } from 'react'
import { Trash2, Star, Pencil, Check, X, RefreshCw, FileSpreadsheet, Clock } from 'lucide-react'
import {
  getMappingTemplates,
  updateMappingTemplate,
  deleteMappingTemplate,
  type MappingTemplate,
} from '../../api/data'
import { getMyCompany, type Location } from '../../api/companies'
import { showSuccess, showError } from '../../utils/toast'
import { Button } from '../common/Button'
import { Spinner } from '../common/Spinner'

interface MappingTemplatesManagerProps {
  companyId: number
}

export function MappingTemplatesManager({ companyId }: MappingTemplatesManagerProps) {
  const [templates, setTemplates] = useState<MappingTemplate[]>([])
  const [locations, setLocations] = useState<Location[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [selectedLocationId, setSelectedLocationId] = useState<number | 'all'>('all')
  const [editingTemplateId, setEditingTemplateId] = useState<number | null>(null)
  const [editingName, setEditingName] = useState('')
  const [isSaving, setIsSaving] = useState(false)
  const [deletingTemplateId, setDeletingTemplateId] = useState<number | null>(null)

  // Load locations and templates
  useEffect(() => {
    async function loadData() {
      setIsLoading(true)
      try {
        // Load company with locations
        const company = await getMyCompany(companyId)
        if (!company) {
          showError('Empresa no encontrada')
          return
        }
        const locationsData = company.locations || []
        setLocations(locationsData)

        // Load templates for all locations
        const allTemplates: MappingTemplate[] = []
        for (const location of locationsData) {
          const locationTemplates = await getMappingTemplates(location.id)
          allTemplates.push(...locationTemplates)
        }
        setTemplates(allTemplates)
      } catch (err) {
        console.error('Error loading templates:', err)
        showError('Error al cargar las plantillas')
      } finally {
        setIsLoading(false)
      }
    }

    loadData()
  }, [companyId])

  // Filter templates by selected location
  const filteredTemplates = selectedLocationId === 'all'
    ? templates
    : templates.filter(t => t.location_id === selectedLocationId)

  // Format last used date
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

  // Get location name by ID
  const getLocationName = (locationId: number | null): string => {
    if (!locationId) return 'Todas las ubicaciones'
    const location = locations.find(l => l.id === locationId)
    return location?.name || 'Ubicación desconocida'
  }

  // Start editing a template name
  const handleStartEdit = (template: MappingTemplate) => {
    setEditingTemplateId(template.id)
    setEditingName(template.name)
  }

  // Cancel editing
  const handleCancelEdit = () => {
    setEditingTemplateId(null)
    setEditingName('')
  }

  // Save edited name
  const handleSaveEdit = async (template: MappingTemplate) => {
    if (!editingName.trim()) {
      showError('El nombre no puede estar vacío')
      return
    }

    setIsSaving(true)
    try {
      const updated = await updateMappingTemplate(template.id, {
        name: editingName.trim(),
      })
      setTemplates(prev => prev.map(t => t.id === updated.id ? updated : t))
      setEditingTemplateId(null)
      setEditingName('')
      showSuccess('Nombre actualizado')
    } catch (err) {
      console.error('Error updating template:', err)
      showError('Error al actualizar el nombre')
    } finally {
      setIsSaving(false)
    }
  }

  // Toggle default status
  const handleToggleDefault = async (template: MappingTemplate) => {
    setIsSaving(true)
    try {
      const updated = await updateMappingTemplate(template.id, {
        is_default: !template.is_default,
      })
      // Update templates list - if setting as default, clear other defaults for same location
      setTemplates(prev => prev.map(t => {
        if (t.id === updated.id) return updated
        if (updated.is_default && t.location_id === updated.location_id) {
          return { ...t, is_default: false }
        }
        return t
      }))
      showSuccess(updated.is_default ? 'Plantilla marcada como predeterminada' : 'Plantilla ya no es predeterminada')
    } catch (err) {
      console.error('Error toggling default:', err)
      showError('Error al cambiar estado predeterminado')
    } finally {
      setIsSaving(false)
    }
  }

  // Delete template
  const handleDelete = async (template: MappingTemplate) => {
    if (!confirm(`¿Estás seguro de eliminar la plantilla "${template.name}"?`)) {
      return
    }

    setDeletingTemplateId(template.id)
    try {
      await deleteMappingTemplate(template.id)
      setTemplates(prev => prev.filter(t => t.id !== template.id))
      showSuccess('Plantilla eliminada')
    } catch (err) {
      console.error('Error deleting template:', err)
      showError('Error al eliminar la plantilla')
    } finally {
      setDeletingTemplateId(null)
    }
  }

  // Refresh templates
  const handleRefresh = async () => {
    setIsLoading(true)
    try {
      const allTemplates: MappingTemplate[] = []
      for (const location of locations) {
        const locationTemplates = await getMappingTemplates(location.id)
        allTemplates.push(...locationTemplates)
      }
      setTemplates(allTemplates)
      showSuccess('Plantillas actualizadas')
    } catch (err) {
      console.error('Error refreshing templates:', err)
      showError('Error al actualizar las plantillas')
    } finally {
      setIsLoading(false)
    }
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-12">
        <Spinner size="lg" />
        <span className="ml-3 text-gray-600">Cargando plantillas...</span>
      </div>
    )
  }

  if (locations.length === 0) {
    return (
      <div className="text-center py-12">
        <FileSpreadsheet className="w-12 h-12 text-gray-400 mx-auto mb-4" />
        <h3 className="text-lg font-medium text-gray-900 mb-2">
          No hay ubicaciones
        </h3>
        <p className="text-gray-600">
          Primero debes crear al menos una ubicación para guardar plantillas.
        </p>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Filter and Refresh Controls */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <label className="text-sm font-medium text-gray-700">
            Filtrar por ubicación:
          </label>
          <select
            value={selectedLocationId}
            onChange={(e) => setSelectedLocationId(e.target.value === 'all' ? 'all' : Number(e.target.value))}
            className="px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-sky-500"
          >
            <option value="all">Todas las ubicaciones</option>
            {locations.map(location => (
              <option key={location.id} value={location.id}>
                {location.name}
              </option>
            ))}
          </select>
        </div>

        <Button
          variant="secondary"
          size="sm"
          onClick={handleRefresh}
          disabled={isLoading}
        >
          <RefreshCw className={`w-4 h-4 mr-2 ${isLoading ? 'animate-spin' : ''}`} />
          Actualizar
        </Button>
      </div>

      {/* Templates List */}
      {filteredTemplates.length === 0 ? (
        <div className="text-center py-12 border border-dashed border-gray-300 rounded-lg">
          <FileSpreadsheet className="w-12 h-12 text-gray-400 mx-auto mb-4" />
          <h3 className="text-lg font-medium text-gray-900 mb-2">
            No hay plantillas guardadas
          </h3>
          <p className="text-gray-600">
            Las plantillas se crean automáticamente cuando subes archivos CSV y guardas el mapeo.
          </p>
        </div>
      ) : (
        <div className="overflow-hidden border border-gray-200 rounded-lg">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Nombre
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Ubicación
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Sistema POS
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Último uso
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Predeterminada
                </th>
                <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Acciones
                </th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {filteredTemplates.map(template => (
                <tr key={template.id} className="hover:bg-gray-50">
                  {/* Name Column */}
                  <td className="px-4 py-4 whitespace-nowrap">
                    {editingTemplateId === template.id ? (
                      <div className="flex items-center gap-2">
                        <input
                          type="text"
                          value={editingName}
                          onChange={(e) => setEditingName(e.target.value)}
                          className="px-2 py-1 border border-gray-300 rounded text-sm focus:outline-none focus:ring-2 focus:ring-sky-500"
                          autoFocus
                          onKeyDown={(e) => {
                            if (e.key === 'Enter') handleSaveEdit(template)
                            if (e.key === 'Escape') handleCancelEdit()
                          }}
                        />
                        <button
                          onClick={() => handleSaveEdit(template)}
                          disabled={isSaving}
                          className="p-1 text-green-600 hover:text-green-700"
                          title="Guardar"
                        >
                          <Check className="w-4 h-4" />
                        </button>
                        <button
                          onClick={handleCancelEdit}
                          className="p-1 text-gray-400 hover:text-gray-600"
                          title="Cancelar"
                        >
                          <X className="w-4 h-4" />
                        </button>
                      </div>
                    ) : (
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-medium text-gray-900">
                          {template.name}
                        </span>
                        {template.is_default && (
                          <Star className="w-4 h-4 text-yellow-500" />
                        )}
                      </div>
                    )}
                  </td>

                  {/* Location Column */}
                  <td className="px-4 py-4 whitespace-nowrap text-sm text-gray-600">
                    {getLocationName(template.location_id)}
                  </td>

                  {/* POS System Column */}
                  <td className="px-4 py-4 whitespace-nowrap">
                    {template.detected_pos_system ? (
                      <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-blue-100 text-blue-800 capitalize">
                        {template.detected_pos_system}
                      </span>
                    ) : (
                      <span className="text-sm text-gray-400">-</span>
                    )}
                  </td>

                  {/* Last Used Column */}
                  <td className="px-4 py-4 whitespace-nowrap">
                    <div className="flex items-center gap-1 text-sm text-gray-500">
                      <Clock className="w-3.5 h-3.5" />
                      <span>{formatLastUsed(template.last_used_at)}</span>
                    </div>
                  </td>

                  {/* Default Column */}
                  <td className="px-4 py-4 whitespace-nowrap">
                    <button
                      onClick={() => handleToggleDefault(template)}
                      disabled={isSaving}
                      className={`p-1.5 rounded-full transition-colors ${
                        template.is_default
                          ? 'bg-yellow-100 text-yellow-600 hover:bg-yellow-200'
                          : 'bg-gray-100 text-gray-400 hover:bg-gray-200 hover:text-gray-600'
                      }`}
                      title={template.is_default ? 'Quitar predeterminada' : 'Marcar como predeterminada'}
                    >
                      <Star className={`w-4 h-4 ${template.is_default ? 'fill-current' : ''}`} />
                    </button>
                  </td>

                  {/* Actions Column */}
                  <td className="px-4 py-4 whitespace-nowrap text-right">
                    <div className="flex items-center justify-end gap-2">
                      <button
                        onClick={() => handleStartEdit(template)}
                        disabled={editingTemplateId !== null}
                        className="p-1.5 text-gray-400 hover:text-gray-600 transition-colors"
                        title="Editar nombre"
                      >
                        <Pencil className="w-4 h-4" />
                      </button>
                      <button
                        onClick={() => handleDelete(template)}
                        disabled={deletingTemplateId === template.id}
                        className="p-1.5 text-red-400 hover:text-red-600 transition-colors"
                        title="Eliminar"
                      >
                        {deletingTemplateId === template.id ? (
                          <RefreshCw className="w-4 h-4 animate-spin" />
                        ) : (
                          <Trash2 className="w-4 h-4" />
                        )}
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Info Box */}
      <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
        <h4 className="text-sm font-medium text-blue-900 mb-2">
          ¿Cómo funcionan las plantillas?
        </h4>
        <ul className="text-sm text-blue-800 space-y-1">
          <li>• Las plantillas guardan la configuración de mapeo de columnas para archivos CSV.</li>
          <li>• La plantilla predeterminada se aplica automáticamente cuando subes un archivo con columnas similares.</li>
          <li>• Puedes tener una plantilla predeterminada por ubicación.</li>
        </ul>
      </div>
    </div>
  )
}
