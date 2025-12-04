/**
 * DeleteDataModal Component
 * Story 4.5.1: Data Deletion by Time Period
 *
 * Modal with multi-step flow:
 * 1. Select deletion type (month/day) and period
 * 2. Preview impact (transaction count, revenue)
 * 3. Type 'ELIMINAR' confirmation
 */

import { useState, useEffect } from 'react'
import {
  getAvailablePeriods,
  previewDeletion,
  deleteTransactions,
  getDeletionHistory,
} from '../../api/data'
import type {
  DeletionType,
  AvailablePeriod,
  DeletionPreviewResponse,
  AuditLogEntry,
} from '../../types/data-deletion'

interface DeleteDataModalProps {
  isOpen: boolean
  onClose: () => void
  locationId: number
  locationName: string
  onDeleteSuccess: () => void
}

type Step = 'select' | 'preview' | 'confirm' | 'history'

export function DeleteDataModal({
  isOpen,
  onClose,
  locationId,
  locationName,
  onDeleteSuccess,
}: DeleteDataModalProps) {
  const [step, setStep] = useState<Step>('select')
  const [deletionType, setDeletionType] = useState<DeletionType>('month')
  const [selectedPeriod, setSelectedPeriod] = useState<string | null>(null)
  const [selectedMonth, setSelectedMonth] = useState<string | null>(null)
  const [confirmationText, setConfirmationText] = useState('')

  // Data states
  const [months, setMonths] = useState<AvailablePeriod[]>([])
  const [days, setDays] = useState<AvailablePeriod[]>([])
  const [preview, setPreview] = useState<DeletionPreviewResponse | null>(null)
  const [history, setHistory] = useState<AuditLogEntry[]>([])

  // Loading/error states
  const [isLoading, setIsLoading] = useState(false)
  const [isDeleting, setIsDeleting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // Load available periods when modal opens or month changes
  useEffect(() => {
    if (isOpen && step === 'select') {
      loadAvailablePeriods()
    }
  }, [isOpen, selectedMonth, locationId])

  const loadAvailablePeriods = async () => {
    setIsLoading(true)
    setError(null)
    try {
      const response = await getAvailablePeriods(
        locationId,
        deletionType === 'day' ? selectedMonth ?? undefined : undefined
      )
      setMonths(response.months)
      setDays(response.days)
    } catch (err) {
      console.error('Error loading periods:', err)
      setError('Error al cargar los períodos disponibles')
    } finally {
      setIsLoading(false)
    }
  }

  const loadHistory = async () => {
    setIsLoading(true)
    setError(null)
    try {
      const response = await getDeletionHistory(locationId)
      setHistory(response.entries)
    } catch (err) {
      console.error('Error loading history:', err)
      setError('Error al cargar el historial')
    } finally {
      setIsLoading(false)
    }
  }

  const handlePreview = async () => {
    if (!selectedPeriod) return

    setIsLoading(true)
    setError(null)
    try {
      const response = await previewDeletion(locationId, {
        deletion_type: deletionType,
        period: selectedPeriod,
      })
      setPreview(response)
      setStep('preview')
    } catch (err) {
      console.error('Error loading preview:', err)
      setError('Error al cargar la vista previa')
    } finally {
      setIsLoading(false)
    }
  }

  const handleDelete = async () => {
    if (!selectedPeriod || confirmationText.toUpperCase() !== 'ELIMINAR') {
      setError('Para confirmar, escribe ELIMINAR')
      return
    }

    setIsDeleting(true)
    setError(null)
    try {
      await deleteTransactions(locationId, {
        deletion_type: deletionType,
        period: selectedPeriod,
        confirmation_text: confirmationText,
      })
      onDeleteSuccess()
      handleClose()
    } catch (err) {
      console.error('Delete error:', err)
      setError(
        err instanceof Error
          ? err.message
          : 'Error al eliminar los datos. Por favor, intenta nuevamente.'
      )
    } finally {
      setIsDeleting(false)
    }
  }

  const handleClose = () => {
    if (!isDeleting) {
      setStep('select')
      setDeletionType('month')
      setSelectedPeriod(null)
      setSelectedMonth(null)
      setConfirmationText('')
      setPreview(null)
      setError(null)
      onClose()
    }
  }

  const handleShowHistory = () => {
    setStep('history')
    loadHistory()
  }

  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('es-CL', {
      style: 'currency',
      currency: 'CLP',
      maximumFractionDigits: 0,
    }).format(value)
  }

  const formatDate = (dateStr: string) => {
    return new Date(dateStr).toLocaleDateString('es-CL', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    })
  }

  if (!isOpen) return null

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      <div className="flex min-h-screen items-center justify-center p-4">
        {/* Backdrop */}
        <div
          className="fixed inset-0 bg-black bg-opacity-50 transition-opacity"
          onClick={handleClose}
        />

        {/* Modal */}
        <div className="relative bg-white rounded-lg shadow-xl max-w-2xl w-full p-6">
          {/* Header */}
          <div className="flex items-start justify-between mb-6">
            <div className="flex items-center gap-3">
              <div className="w-12 h-12 bg-red-100 rounded-full flex items-center justify-center text-2xl">
                🗑️
              </div>
              <div>
                <h2 className="text-xl font-bold text-gray-900">
                  Eliminar Datos de Transacciones
                </h2>
                <p className="text-sm text-gray-600 mt-1">{locationName}</p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              {step !== 'history' && (
                <button
                  onClick={handleShowHistory}
                  className="text-sm text-gray-500 hover:text-gray-700"
                  title="Ver historial de eliminaciones"
                >
                  📋 Historial
                </button>
              )}
              {!isDeleting && (
                <button
                  onClick={handleClose}
                  className="text-gray-400 hover:text-gray-600"
                >
                  ✕
                </button>
              )}
            </div>
          </div>

          {/* Error display */}
          {error && (
            <div className="bg-red-50 border border-red-200 rounded-md p-3 mb-4">
              <p className="text-sm text-red-700">{error}</p>
            </div>
          )}

          {/* Step: Select Period */}
          {step === 'select' && (
            <div className="space-y-4">
              {/* Deletion Type Toggle */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Eliminar por:
                </label>
                <div className="flex gap-2">
                  <button
                    onClick={() => {
                      setDeletionType('month')
                      setSelectedPeriod(null)
                      setSelectedMonth(null)
                    }}
                    className={`flex-1 px-4 py-2 text-sm rounded-md transition-colors ${
                      deletionType === 'month'
                        ? 'bg-red-600 text-white'
                        : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                    }`}
                  >
                    Mes Completo
                  </button>
                  <button
                    onClick={() => {
                      setDeletionType('day')
                      setSelectedPeriod(null)
                    }}
                    className={`flex-1 px-4 py-2 text-sm rounded-md transition-colors ${
                      deletionType === 'day'
                        ? 'bg-red-600 text-white'
                        : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                    }`}
                  >
                    Día Específico
                  </button>
                </div>
              </div>

              {/* Month Selection (for both types) */}
              {deletionType === 'month' && (
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Selecciona el mes a eliminar:
                  </label>
                  {isLoading ? (
                    <div className="text-center py-4 text-gray-500">
                      Cargando períodos...
                    </div>
                  ) : months.length === 0 ? (
                    <div className="text-center py-4 text-gray-500">
                      No hay datos para eliminar
                    </div>
                  ) : (
                    <div className="grid grid-cols-2 gap-2 max-h-64 overflow-y-auto">
                      {months.map((month) => (
                        <button
                          key={month.period}
                          onClick={() => setSelectedPeriod(month.period)}
                          className={`p-3 text-left rounded-md border transition-colors ${
                            selectedPeriod === month.period
                              ? 'border-red-500 bg-red-50'
                              : 'border-gray-200 hover:border-gray-300'
                          }`}
                        >
                          <div className="font-medium text-gray-900">
                            {month.label}
                          </div>
                          <div className="text-sm text-gray-500">
                            {month.transaction_count.toLocaleString()} transacciones
                          </div>
                          <div className="text-sm text-gray-500">
                            {formatCurrency(month.revenue_total)}
                          </div>
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {/* Day Selection */}
              {deletionType === 'day' && (
                <>
                  {/* First select month */}
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      Primero, selecciona el mes:
                    </label>
                    <select
                      value={selectedMonth || ''}
                      onChange={(e) => {
                        setSelectedMonth(e.target.value || null)
                        setSelectedPeriod(null)
                      }}
                      className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-red-500"
                    >
                      <option value="">-- Seleccionar mes --</option>
                      {months.map((month) => (
                        <option key={month.period} value={month.period}>
                          {month.label} ({month.transaction_count.toLocaleString()} transacciones)
                        </option>
                      ))}
                    </select>
                  </div>

                  {/* Then select day */}
                  {selectedMonth && (
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2">
                        Selecciona el día a eliminar:
                      </label>
                      {isLoading ? (
                        <div className="text-center py-4 text-gray-500">
                          Cargando días...
                        </div>
                      ) : days.length === 0 ? (
                        <div className="text-center py-4 text-gray-500">
                          No hay días con datos en este mes
                        </div>
                      ) : (
                        <div className="grid grid-cols-3 gap-2 max-h-48 overflow-y-auto">
                          {days.map((day) => (
                            <button
                              key={day.period}
                              onClick={() => setSelectedPeriod(day.period)}
                              className={`p-2 text-left rounded-md border transition-colors ${
                                selectedPeriod === day.period
                                  ? 'border-red-500 bg-red-50'
                                  : 'border-gray-200 hover:border-gray-300'
                              }`}
                            >
                              <div className="font-medium text-gray-900 text-sm">
                                {day.label}
                              </div>
                              <div className="text-xs text-gray-500">
                                {day.transaction_count.toLocaleString()} trans.
                              </div>
                            </button>
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                </>
              )}

              {/* Actions */}
              <div className="flex justify-end gap-3 pt-4 border-t">
                <button
                  onClick={handleClose}
                  className="px-4 py-2 text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50 transition-colors"
                >
                  Cancelar
                </button>
                <button
                  onClick={handlePreview}
                  disabled={!selectedPeriod || isLoading}
                  className="px-4 py-2 bg-red-600 text-white rounded-md hover:bg-red-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
                >
                  Ver Vista Previa →
                </button>
              </div>
            </div>
          )}

          {/* Step: Preview */}
          {step === 'preview' && preview && (
            <div className="space-y-4">
              <div className="bg-red-50 border border-red-200 rounded-lg p-4">
                <h3 className="text-sm font-semibold text-red-900 mb-2">
                  Vista Previa de Eliminación
                </h3>
                <p className="text-sm text-red-800">{preview.warning_message}</p>
              </div>

              <div className="bg-gray-50 rounded-lg p-4 space-y-3">
                <div className="flex justify-between">
                  <span className="text-gray-600">Período:</span>
                  <span className="font-medium">{preview.period_label}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600">Rango de fechas:</span>
                  <span className="font-medium">{preview.date_range}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600">Transacciones a eliminar:</span>
                  <span className="font-bold text-red-600">
                    {preview.transaction_count.toLocaleString()}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600">Ingresos afectados:</span>
                  <span className="font-bold text-red-600">
                    {formatCurrency(preview.revenue_total)}
                  </span>
                </div>
              </div>

              <div className="flex justify-end gap-3 pt-4 border-t">
                <button
                  onClick={() => setStep('select')}
                  className="px-4 py-2 text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50 transition-colors"
                >
                  ← Atrás
                </button>
                <button
                  onClick={() => setStep('confirm')}
                  className="px-4 py-2 bg-red-600 text-white rounded-md hover:bg-red-700 transition-colors"
                >
                  Continuar →
                </button>
              </div>
            </div>
          )}

          {/* Step: Confirm */}
          {step === 'confirm' && preview && (
            <div className="space-y-4">
              <div className="bg-red-50 border border-red-200 rounded-lg p-4">
                <h3 className="text-sm font-semibold text-red-900 mb-2">
                  Confirmación Final
                </h3>
                <p className="text-sm text-red-800">
                  Estás a punto de eliminar permanentemente{' '}
                  <strong>{preview.transaction_count.toLocaleString()}</strong>{' '}
                  transacciones del período <strong>{preview.period_label}</strong>.
                </p>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Para confirmar, escribe <span className="font-bold">ELIMINAR</span>:
                </label>
                <input
                  type="text"
                  value={confirmationText}
                  onChange={(e) => setConfirmationText(e.target.value)}
                  placeholder="Escribe ELIMINAR para confirmar"
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-red-500"
                  autoFocus
                />
              </div>

              <div className="flex justify-end gap-3 pt-4 border-t">
                <button
                  onClick={() => {
                    setStep('preview')
                    setConfirmationText('')
                    setError(null)
                  }}
                  disabled={isDeleting}
                  className="px-4 py-2 text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                >
                  ← Atrás
                </button>
                <button
                  onClick={handleDelete}
                  disabled={
                    confirmationText.toUpperCase() !== 'ELIMINAR' || isDeleting
                  }
                  className="px-4 py-2 bg-red-600 text-white rounded-md hover:bg-red-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors flex items-center gap-2"
                >
                  {isDeleting ? (
                    <>
                      <span className="inline-block w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                      <span>Eliminando...</span>
                    </>
                  ) : (
                    <>
                      <span>🗑️</span>
                      <span>Eliminar Datos</span>
                    </>
                  )}
                </button>
              </div>
            </div>
          )}

          {/* Step: History */}
          {step === 'history' && (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="font-semibold text-gray-900">
                  Historial de Eliminaciones
                </h3>
                <button
                  onClick={() => setStep('select')}
                  className="text-sm text-gray-500 hover:text-gray-700"
                >
                  ← Volver
                </button>
              </div>

              {isLoading ? (
                <div className="text-center py-8 text-gray-500">
                  Cargando historial...
                </div>
              ) : history.length === 0 ? (
                <div className="text-center py-8 text-gray-500">
                  No hay eliminaciones registradas
                </div>
              ) : (
                <div className="max-h-80 overflow-y-auto">
                  <table className="w-full text-sm">
                    <thead className="bg-gray-50">
                      <tr>
                        <th className="px-3 py-2 text-left font-medium text-gray-600">
                          Fecha
                        </th>
                        <th className="px-3 py-2 text-left font-medium text-gray-600">
                          Período
                        </th>
                        <th className="px-3 py-2 text-right font-medium text-gray-600">
                          Eliminados
                        </th>
                        <th className="px-3 py-2 text-left font-medium text-gray-600">
                          Usuario
                        </th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-100">
                      {history.map((entry) => (
                        <tr key={entry.id}>
                          <td className="px-3 py-2 text-gray-900">
                            {formatDate(entry.created_at)}
                          </td>
                          <td className="px-3 py-2 text-gray-600">
                            {entry.period}
                          </td>
                          <td className="px-3 py-2 text-right font-medium text-red-600">
                            {entry.rows_deleted.toLocaleString()}
                          </td>
                          <td className="px-3 py-2 text-gray-600">
                            {entry.user_email || '-'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              <div className="flex justify-end pt-4 border-t">
                <button
                  onClick={handleClose}
                  className="px-4 py-2 text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50 transition-colors"
                >
                  Cerrar
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
