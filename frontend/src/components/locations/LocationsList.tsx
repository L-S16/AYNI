/**
 * Location List Component - Displays list of company locations (AC#1)
 * Story 3.3 - Tasks 6, 9
 * Story 4.5.1 - Data Deletion by Time Period
 */

import { useState, useEffect, useCallback } from 'react'
import * as locationApi from '../../api/locations'
import { showSuccess, showError } from '../../utils/toast'
import { Button } from '../common/Button'
import { LocationFormModal } from './LocationFormModal'
import { DeleteLocationModal } from './DeleteLocationModal'
import { DeleteDataModal } from '../data/DeleteDataModal'

interface LocationsListProps {
  companyId: number
}

export function LocationsList({ companyId }: LocationsListProps) {
  const [locations, setLocations] = useState<locationApi.Location[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  // Modal states
  const [isAddModalOpen, setIsAddModalOpen] = useState(false)
  const [editingLocation, setEditingLocation] = useState<locationApi.Location | null>(null)
  const [deletingLocation, setDeletingLocation] = useState<locationApi.Location | null>(null)
  const [deletingDataLocation, setDeletingDataLocation] = useState<locationApi.Location | null>(null)
  const [settingPrimaryId, setSettingPrimaryId] = useState<number | null>(null)

  const fetchLocations = useCallback(async () => {
    try {
      setIsLoading(true)
      setError(null)
      const data = await locationApi.listLocations(companyId)
      setLocations(data)
    } catch (err) {
      console.error('Error fetching locations:', err)
      setError('Error al cargar ubicaciones')
    } finally {
      setIsLoading(false)
    }
  }, [companyId])

  useEffect(() => {
    fetchLocations()
  }, [fetchLocations])

  const handleSetPrimary = async (locationId: number) => {
    setSettingPrimaryId(locationId)
    try {
      const response = await locationApi.setPrimaryLocation(locationId)
      showSuccess(response.message || 'Ubicación principal actualizada')
      await fetchLocations()
    } catch (err) {
      console.error('Error setting primary:', err)
      showError('Error al actualizar ubicación principal')
    } finally {
      setSettingPrimaryId(null)
    }
  }

  const handleAddSuccess = () => {
    setIsAddModalOpen(false)
    fetchLocations()
  }

  const handleEditSuccess = () => {
    setEditingLocation(null)
    fetchLocations()
  }

  const handleDeleteSuccess = () => {
    setDeletingLocation(null)
    fetchLocations()
  }

  const handleDataDeleteSuccess = () => {
    setDeletingDataLocation(null)
    showSuccess('Datos eliminados exitosamente')
    // Note: No need to fetch locations since we're just deleting transaction data
  }

  // Loading state
  if (isLoading) {
    return (
      <div className="animate-pulse space-y-4">
        <div className="h-12 bg-gray-200 rounded w-48" />
        <div className="space-y-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-20 bg-gray-200 rounded" />
          ))}
        </div>
      </div>
    )
  }

  // Error state
  if (error) {
    return (
      <div className="text-center py-8">
        <p className="text-red-600 mb-4">{error}</p>
        <Button onClick={fetchLocations} variant="outline">
          Reintentar
        </Button>
      </div>
    )
  }

  // Empty state
  if (locations.length === 0) {
    return (
      <div className="text-center py-8">
        <p className="text-gray-500 mb-4">
          No hay ubicaciones. Agrega tu primera ubicación.
        </p>
        <Button onClick={() => setIsAddModalOpen(true)}>
          + Agregar Ubicación
        </Button>

        {isAddModalOpen && (
          <LocationFormModal
            companyId={companyId}
            onSuccess={handleAddSuccess}
            onClose={() => setIsAddModalOpen(false)}
          />
        )}
      </div>
    )
  }

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex justify-between items-center">
        <h2 className="text-lg font-semibold text-gray-900">Ubicaciones</h2>
        <Button onClick={() => setIsAddModalOpen(true)} size="sm">
          + Agregar Ubicación
        </Button>
      </div>

      {/* Locations List */}
      <div className="divide-y divide-gray-200 border border-gray-200 rounded-lg overflow-hidden">
        {locations.map((location) => (
          <div
            key={location.id}
            className="p-4 bg-white hover:bg-gray-50 transition-colors"
          >
            <div className="flex items-start justify-between">
              {/* Location Info */}
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2">
                  <h3 className="text-base font-medium text-gray-900 truncate">
                    {location.name}
                  </h3>
                  {location.is_primary && (
                    <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-sky-100 text-sky-800">
                      Principal
                    </span>
                  )}
                </div>
                <div className="mt-1 text-sm text-gray-500">
                  {location.address && (
                    <p className="flex items-center gap-1">
                      <span className="text-gray-400">📍</span>
                      {location.address}
                    </p>
                  )}
                  {location.website && (
                    <p className="flex items-center gap-1">
                      <span className="text-gray-400">🌐</span>
                      {location.website}
                    </p>
                  )}
                </div>
              </div>

              {/* Actions */}
              <div className="flex items-center gap-2 ml-4">
                {!location.is_primary && (
                  <button
                    onClick={() => handleSetPrimary(location.id)}
                    disabled={settingPrimaryId === location.id}
                    className="text-sm text-sky-600 hover:text-sky-800 disabled:opacity-50"
                    title="Establecer como principal"
                  >
                    {settingPrimaryId === location.id ? 'Actualizando...' : 'Hacer principal'}
                  </button>
                )}
                <button
                  onClick={() => setDeletingDataLocation(location)}
                  className="p-2 text-gray-400 hover:text-orange-600 transition-colors"
                  title="Eliminar datos de transacciones"
                  aria-label="Eliminar datos de transacciones"
                >
                  <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 17v-2m3 2v-4m3 4v-6m2 10H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                  </svg>
                </button>
                <button
                  onClick={() => setEditingLocation(location)}
                  className="p-2 text-gray-400 hover:text-gray-600 transition-colors"
                  title="Editar ubicación"
                  aria-label="Editar ubicación"
                >
                  <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
                  </svg>
                </button>
                <button
                  onClick={() => setDeletingLocation(location)}
                  className="p-2 text-gray-400 hover:text-red-600 transition-colors"
                  title="Eliminar ubicación"
                  aria-label="Eliminar ubicación"
                >
                  <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                  </svg>
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Modals */}
      {isAddModalOpen && (
        <LocationFormModal
          companyId={companyId}
          onSuccess={handleAddSuccess}
          onClose={() => setIsAddModalOpen(false)}
        />
      )}

      {editingLocation && (
        <LocationFormModal
          companyId={companyId}
          location={editingLocation}
          onSuccess={handleEditSuccess}
          onClose={() => setEditingLocation(null)}
        />
      )}

      {deletingLocation && (
        <DeleteLocationModal
          location={deletingLocation}
          onSuccess={handleDeleteSuccess}
          onClose={() => setDeletingLocation(null)}
        />
      )}

      {deletingDataLocation && (
        <DeleteDataModal
          isOpen={true}
          locationId={deletingDataLocation.id}
          locationName={deletingDataLocation.name}
          onDeleteSuccess={handleDataDeleteSuccess}
          onClose={() => setDeletingDataLocation(null)}
        />
      )}
    </div>
  )
}
