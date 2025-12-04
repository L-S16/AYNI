/**
 * DeleteDataModal Component Tests
 * Story 4.5.1: Data Deletion by Time Period
 *
 * Test Coverage:
 * - AC#2: Available periods display (months/days with data)
 * - AC#3: Deletion preview with impact summary
 * - AC#4: Spanish UI labels
 * - AC#5: Two-step confirmation (type "ELIMINAR")
 * - AC#6: Execute deletion and show success
 * - AC#7: View deletion history
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { DeleteDataModal } from '../DeleteDataModal'
import * as dataApi from '../../../api/data'
import type {
  AvailablePeriodsResponse,
  DeletionPreviewResponse,
  DeletionResultResponse,
  DeletionHistoryResponse,
} from '../../../types/data-deletion'

// Mock the API functions
vi.mock('../../../api/data')

// Mock responses
const mockAvailablePeriods: AvailablePeriodsResponse = {
  location_id: 1,
  location_name: 'Test Location',
  months: [
    {
      period: '2024-01',
      label: 'Enero 2024',
      transaction_count: 100,
      revenue_total: 50000,
    },
    {
      period: '2024-02',
      label: 'Febrero 2024',
      transaction_count: 150,
      revenue_total: 75000,
    },
  ],
  days: [],
  selected_month: null,
}

const mockAvailablePeriodsWithDays: AvailablePeriodsResponse = {
  ...mockAvailablePeriods,
  days: [
    {
      period: '2024-01-15',
      label: '15 de Enero, 2024',
      transaction_count: 10,
      revenue_total: 5000,
    },
    {
      period: '2024-01-16',
      label: '16 de Enero, 2024',
      transaction_count: 12,
      revenue_total: 6000,
    },
  ],
  selected_month: '2024-01',
}

const mockPreviewResponse: DeletionPreviewResponse = {
  location_id: 1,
  location_name: 'Test Location',
  deletion_type: 'month',
  period: '2024-01',
  period_label: 'Enero 2024',
  transaction_count: 100,
  revenue_total: 50000,
  date_range: '1-31 de Enero 2024',
  warning_message:
    'Esta acción eliminará permanentemente 100 transacciones con un total de $50,000 CLP. Esta operación no se puede deshacer.',
}

const mockDeletionResult: DeletionResultResponse = {
  success: true,
  location_id: 1,
  deletion_type: 'month',
  period: '2024-01',
  rows_deleted: 100,
  audit_log_id: 1,
  message: 'Se eliminaron 100 transacciones exitosamente',
}

const mockHistoryResponse: DeletionHistoryResponse = {
  location_id: 1,
  entries: [
    {
      id: 1,
      action: 'data_deletion',
      user_email: 'test@example.com',
      location_name: 'Test Location',
      deletion_type: 'month',
      period: '2024-01',
      rows_deleted: 100,
      created_at: '2024-01-15T10:00:00Z',
    },
  ],
  total: 1,
}

describe('DeleteDataModal', () => {
  const defaultProps = {
    isOpen: true,
    onClose: vi.fn(),
    locationId: 1,
    locationName: 'Test Location',
    onDeleteSuccess: vi.fn(),
  }

  beforeEach(() => {
    vi.clearAllMocks()
    vi.spyOn(dataApi, 'getAvailablePeriods').mockResolvedValue(mockAvailablePeriods)
    vi.spyOn(dataApi, 'previewDeletion').mockResolvedValue(mockPreviewResponse)
    vi.spyOn(dataApi, 'deleteTransactions').mockResolvedValue(mockDeletionResult)
    vi.spyOn(dataApi, 'getDeletionHistory').mockResolvedValue(mockHistoryResponse)
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  describe('Rendering', () => {
    it('renders nothing when isOpen is false', () => {
      render(<DeleteDataModal {...defaultProps} isOpen={false} />)
      expect(screen.queryByText('Eliminar Datos de Transacciones')).not.toBeInTheDocument()
    })

    it('renders modal when isOpen is true', async () => {
      render(<DeleteDataModal {...defaultProps} />)

      await waitFor(() => {
        expect(screen.getByText('Eliminar Datos de Transacciones')).toBeInTheDocument()
      })
    })

    it('shows Spanish UI labels (AC#4)', async () => {
      render(<DeleteDataModal {...defaultProps} />)

      await waitFor(() => {
        expect(screen.getByText('Eliminar Datos de Transacciones')).toBeInTheDocument()
        expect(screen.getByText('Test Location')).toBeInTheDocument()
        // Deletion type labels
        expect(screen.getByText('Mes Completo')).toBeInTheDocument()
        expect(screen.getByText('Día Específico')).toBeInTheDocument()
      })
    })
  })

  describe('AC#2: Available Periods Display', () => {
    it('loads and displays available months', async () => {
      render(<DeleteDataModal {...defaultProps} />)

      await waitFor(() => {
        expect(screen.getByText('Enero 2024')).toBeInTheDocument()
        expect(screen.getByText('Febrero 2024')).toBeInTheDocument()
      })

      expect(dataApi.getAvailablePeriods).toHaveBeenCalledWith(1, undefined)
    })

    it('displays transaction count and revenue for each period', async () => {
      render(<DeleteDataModal {...defaultProps} />)

      await waitFor(() => {
        expect(screen.getByText(/100 transacciones/)).toBeInTheDocument()
        expect(screen.getByText(/150 transacciones/)).toBeInTheDocument()
      })
    })

    it('loads days when selecting day deletion type and a month', async () => {
      const user = userEvent.setup()

      // First call returns months, second call (after selecting month) returns days
      vi.spyOn(dataApi, 'getAvailablePeriods')
        .mockResolvedValueOnce(mockAvailablePeriods)
        .mockResolvedValueOnce(mockAvailablePeriodsWithDays)

      render(<DeleteDataModal {...defaultProps} />)

      // Wait for initial load
      await waitFor(() => {
        expect(screen.getByText('Mes Completo')).toBeInTheDocument()
      })

      // Click on "Día Específico" toggle
      const dayToggle = screen.getByText('Día Específico')
      await user.click(dayToggle)

      // Need to select a month first for days to show
      const monthSelect = screen.getByRole('combobox')
      await user.selectOptions(monthSelect, '2024-01')

      await waitFor(() => {
        expect(screen.getByText('15 de Enero, 2024')).toBeInTheDocument()
      })
    })

    it('shows loading state while fetching periods', async () => {
      vi.spyOn(dataApi, 'getAvailablePeriods').mockImplementation(
        () => new Promise(() => {}) // Never resolves
      )

      render(<DeleteDataModal {...defaultProps} />)

      expect(screen.getByText('Cargando períodos...')).toBeInTheDocument()
    })

    it('shows error when period loading fails', async () => {
      vi.spyOn(dataApi, 'getAvailablePeriods').mockRejectedValue(
        new Error('Network error')
      )

      render(<DeleteDataModal {...defaultProps} />)

      await waitFor(() => {
        expect(
          screen.getByText('Error al cargar los períodos disponibles')
        ).toBeInTheDocument()
      })
    })

    it('shows empty state when no periods available', async () => {
      vi.spyOn(dataApi, 'getAvailablePeriods').mockResolvedValue({
        ...mockAvailablePeriods,
        months: [],
      })

      render(<DeleteDataModal {...defaultProps} />)

      await waitFor(() => {
        expect(
          screen.getByText('No hay datos para eliminar')
        ).toBeInTheDocument()
      })
    })
  })

  describe('AC#3: Deletion Preview', () => {
    it('shows preview when period is selected and Continue clicked', async () => {
      const user = userEvent.setup()
      render(<DeleteDataModal {...defaultProps} />)

      // Wait for periods to load
      await waitFor(() => {
        expect(screen.getByText('Enero 2024')).toBeInTheDocument()
      })

      // Select a period
      await user.click(screen.getByText('Enero 2024'))

      // Click continue ("Ver Vista Previa →")
      await user.click(screen.getByText('Ver Vista Previa →'))

      await waitFor(() => {
        expect(screen.getByText(/100 transacciones/)).toBeInTheDocument()
        expect(
          screen.getByText(/Esta acción eliminará permanentemente/)
        ).toBeInTheDocument()
      })
    })

    it('displays preview with warning message', async () => {
      const user = userEvent.setup()
      render(<DeleteDataModal {...defaultProps} />)

      await waitFor(() => {
        expect(screen.getByText('Enero 2024')).toBeInTheDocument()
      })

      await user.click(screen.getByText('Enero 2024'))
      await user.click(screen.getByText('Ver Vista Previa →'))

      await waitFor(() => {
        expect(
          screen.getByText(mockPreviewResponse.warning_message)
        ).toBeInTheDocument()
      })
    })

    it('shows preview loading state', async () => {
      const user = userEvent.setup()
      vi.spyOn(dataApi, 'previewDeletion').mockImplementation(
        () => new Promise(() => {}) // Never resolves
      )

      render(<DeleteDataModal {...defaultProps} />)

      await waitFor(() => {
        expect(screen.getByText('Enero 2024')).toBeInTheDocument()
      })

      await user.click(screen.getByText('Enero 2024'))
      await user.click(screen.getByText('Ver Vista Previa →'))

      // Button shows disabled state, loading is in the form
      expect(screen.getByText('Ver Vista Previa →')).toBeDisabled()
    })
  })

  describe('AC#5: Two-Step Confirmation', () => {
    async function goToConfirmStep() {
      const user = userEvent.setup()
      render(<DeleteDataModal {...defaultProps} />)

      await waitFor(() => {
        expect(screen.getByText('Enero 2024')).toBeInTheDocument()
      })

      await user.click(screen.getByText('Enero 2024'))
      await user.click(screen.getByText('Ver Vista Previa →'))

      await waitFor(() => {
        expect(
          screen.getByText(/Esta acción eliminará permanentemente/)
        ).toBeInTheDocument()
      })

      // Click Continuar button to go to confirm step (from preview)
      await user.click(screen.getByText('Continuar →'))

      return user
    }

    it('requires typing ELIMINAR to confirm deletion', async () => {
      const user = await goToConfirmStep()

      await waitFor(() => {
        expect(screen.getByText('Confirmación Final')).toBeInTheDocument()
      })

      // Find the input field
      const input = screen.getByPlaceholderText('Escribe ELIMINAR para confirmar')
      expect(input).toBeInTheDocument()

      // The delete button should be disabled
      const deleteButton = screen.getByRole('button', {
        name: /Eliminar Datos/i,
      })
      expect(deleteButton).toBeDisabled()

      // Type ELIMINAR
      await user.type(input, 'ELIMINAR')

      // Button should now be enabled
      expect(deleteButton).not.toBeDisabled()
    })

    it('allows lowercase eliminar', async () => {
      const user = await goToConfirmStep()

      await waitFor(() => {
        expect(screen.getByPlaceholderText('Escribe ELIMINAR para confirmar')).toBeInTheDocument()
      })

      const input = screen.getByPlaceholderText('Escribe ELIMINAR para confirmar')
      await user.type(input, 'eliminar')

      const deleteButton = screen.getByRole('button', {
        name: /Eliminar Datos/i,
      })
      expect(deleteButton).not.toBeDisabled()
    })

    it('does not enable button with wrong text', async () => {
      const user = await goToConfirmStep()

      await waitFor(() => {
        expect(screen.getByPlaceholderText('Escribe ELIMINAR para confirmar')).toBeInTheDocument()
      })

      const input = screen.getByPlaceholderText('Escribe ELIMINAR para confirmar')
      await user.type(input, 'DELETE')

      const deleteButton = screen.getByRole('button', {
        name: /Eliminar Datos/i,
      })
      expect(deleteButton).toBeDisabled()
    })
  })

  describe('AC#6: Execute Deletion', () => {
    it('calls deleteTransactions API and onDeleteSuccess', async () => {
      const user = userEvent.setup()
      const onDeleteSuccess = vi.fn()

      render(<DeleteDataModal {...defaultProps} onDeleteSuccess={onDeleteSuccess} />)

      // Navigate to confirm step
      await waitFor(() => {
        expect(screen.getByText('Enero 2024')).toBeInTheDocument()
      })

      await user.click(screen.getByText('Enero 2024'))
      await user.click(screen.getByText('Ver Vista Previa →'))

      await waitFor(() => {
        expect(screen.getByText('Vista Previa de Eliminación')).toBeInTheDocument()
      })

      await user.click(screen.getByText('Continuar →'))

      await waitFor(() => {
        expect(screen.getByPlaceholderText('Escribe ELIMINAR para confirmar')).toBeInTheDocument()
      })

      const input = screen.getByPlaceholderText('Escribe ELIMINAR para confirmar')
      await user.type(input, 'ELIMINAR')

      // Find button by text (includes emoji)
      const deleteButtons = screen.getAllByRole('button')
      const deleteBtn = deleteButtons.find(btn => btn.textContent?.includes('Eliminar Datos'))
      expect(deleteBtn).toBeDefined()
      await user.click(deleteBtn!)

      await waitFor(() => {
        expect(dataApi.deleteTransactions).toHaveBeenCalledWith(1, {
          deletion_type: 'month',
          period: '2024-01',
          confirmation_text: 'ELIMINAR',
        })
      })

      await waitFor(() => {
        expect(onDeleteSuccess).toHaveBeenCalled()
      })
    })

    it('shows error when deletion fails', async () => {
      const user = userEvent.setup()
      vi.spyOn(dataApi, 'deleteTransactions').mockRejectedValue(
        new Error('Delete failed')
      )

      render(<DeleteDataModal {...defaultProps} />)

      await waitFor(() => {
        expect(screen.getByText('Enero 2024')).toBeInTheDocument()
      })

      await user.click(screen.getByText('Enero 2024'))
      await user.click(screen.getByText('Ver Vista Previa →'))

      await waitFor(() => {
        expect(screen.getByText('Vista Previa de Eliminación')).toBeInTheDocument()
      })

      await user.click(screen.getByText('Continuar →'))

      await waitFor(() => {
        expect(screen.getByPlaceholderText('Escribe ELIMINAR para confirmar')).toBeInTheDocument()
      })

      const input = screen.getByPlaceholderText('Escribe ELIMINAR para confirmar')
      await user.type(input, 'ELIMINAR')

      // Find button by text (includes emoji)
      const deleteButtons = screen.getAllByRole('button')
      const deleteBtn = deleteButtons.find(btn => btn.textContent?.includes('Eliminar Datos'))
      expect(deleteBtn).toBeDefined()
      await user.click(deleteBtn!)

      await waitFor(() => {
        expect(screen.getByText('Delete failed')).toBeInTheDocument()
      })
    })
  })

  describe('AC#7: Deletion History', () => {
    it('shows history when Historial button is clicked', async () => {
      const user = userEvent.setup()
      render(<DeleteDataModal {...defaultProps} />)

      await waitFor(() => {
        expect(screen.getByText('📋 Historial')).toBeInTheDocument()
      })

      await user.click(screen.getByText('📋 Historial'))

      await waitFor(() => {
        expect(screen.getByText('Historial de Eliminaciones')).toBeInTheDocument()
        expect(screen.getByText('test@example.com')).toBeInTheDocument()
        // History shows rows_deleted count, not with "transacciones" text
        expect(screen.getByText('100')).toBeInTheDocument()
      })
    })

    it('shows empty state when no history', async () => {
      const user = userEvent.setup()
      vi.spyOn(dataApi, 'getDeletionHistory').mockResolvedValue({
        location_id: 1,
        entries: [],
        total: 0,
      })

      render(<DeleteDataModal {...defaultProps} />)

      await waitFor(() => {
        expect(screen.getByText('📋 Historial')).toBeInTheDocument()
      })

      await user.click(screen.getByText('📋 Historial'))

      await waitFor(() => {
        expect(screen.getByText('No hay eliminaciones registradas')).toBeInTheDocument()
      })
    })
  })

  describe('Navigation', () => {
    it('closes modal when X button is clicked', async () => {
      const user = userEvent.setup()
      const onClose = vi.fn()

      render(<DeleteDataModal {...defaultProps} onClose={onClose} />)

      await waitFor(() => {
        expect(screen.getByText('Eliminar Datos de Transacciones')).toBeInTheDocument()
      })

      // Find close button (✕)
      const closeButton = screen.getByText('✕')
      await user.click(closeButton)

      expect(onClose).toHaveBeenCalled()
    })

    it('navigates back from preview to select', async () => {
      const user = userEvent.setup()
      render(<DeleteDataModal {...defaultProps} />)

      await waitFor(() => {
        expect(screen.getByText('Enero 2024')).toBeInTheDocument()
      })

      await user.click(screen.getByText('Enero 2024'))
      await user.click(screen.getByText('Ver Vista Previa →'))

      await waitFor(() => {
        expect(
          screen.getByText(/Esta acción eliminará permanentemente/)
        ).toBeInTheDocument()
      })

      // Click back button
      await user.click(screen.getByText('← Atrás'))

      await waitFor(() => {
        // Should be back on select screen
        expect(screen.getByText('Mes Completo')).toBeInTheDocument()
      })
    })

    it('navigates back from history to select', async () => {
      const user = userEvent.setup()
      render(<DeleteDataModal {...defaultProps} />)

      await waitFor(() => {
        expect(screen.getByText('📋 Historial')).toBeInTheDocument()
      })

      await user.click(screen.getByText('📋 Historial'))

      await waitFor(() => {
        expect(screen.getByText('Historial de Eliminaciones')).toBeInTheDocument()
      })

      await user.click(screen.getByText('← Volver'))

      await waitFor(() => {
        expect(screen.getByText('Mes Completo')).toBeInTheDocument()
      })
    })
  })

  describe('Deletion Type Toggle', () => {
    it('switches between month and day deletion types', async () => {
      const user = userEvent.setup()

      vi.spyOn(dataApi, 'getAvailablePeriods')
        .mockResolvedValueOnce(mockAvailablePeriods)
        .mockResolvedValueOnce(mockAvailablePeriodsWithDays)

      render(<DeleteDataModal {...defaultProps} />)

      await waitFor(() => {
        expect(screen.getByText('Mes Completo')).toBeInTheDocument()
      })

      // Check that month is selected by default (uses bg-red-600 for selected state)
      const monthButton = screen.getByText('Mes Completo')
      expect(monthButton).toHaveClass('bg-red-600')

      // Switch to day
      await user.click(screen.getByText('Día Específico'))

      // Day button should now be selected
      const dayButton = screen.getByText('Día Específico')
      expect(dayButton).toHaveClass('bg-red-600')
    })

    it('clears selected period when switching types', async () => {
      const user = userEvent.setup()

      vi.spyOn(dataApi, 'getAvailablePeriods')
        .mockResolvedValue(mockAvailablePeriods)

      render(<DeleteDataModal {...defaultProps} />)

      await waitFor(() => {
        expect(screen.getByText('Enero 2024')).toBeInTheDocument()
      })

      // Select a month
      await user.click(screen.getByText('Enero 2024'))

      // Continue button should be enabled
      expect(screen.getByText('Ver Vista Previa →')).not.toBeDisabled()

      // Switch to day mode
      await user.click(screen.getByText('Día Específico'))

      // Continue should be disabled since no period is selected
      await waitFor(() => {
        expect(screen.getByText('Ver Vista Previa →')).toBeDisabled()
      })
    })
  })
})
