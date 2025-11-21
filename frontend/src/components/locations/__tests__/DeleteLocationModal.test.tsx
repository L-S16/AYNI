/**
 * DeleteLocationModal Component Tests (Story 3.3 - Task 12)
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { DeleteLocationModal } from '../DeleteLocationModal'
import * as locationApi from '../../../api/locations'
import * as toast from '../../../utils/toast'

// Mock API and toast
vi.mock('../../../api/locations')
vi.mock('../../../utils/toast')

const mockLocation: locationApi.Location = {
  id: 1,
  company_id: 123,
  name: 'Test Location',
  address: 'Test Address',
  website: null,
  is_primary: false,
  created_at: '2025-11-18T10:00:00Z',
  updated_at: '2025-11-18T10:00:00Z',
}

const mockPrimaryLocation: locationApi.Location = {
  ...mockLocation,
  is_primary: true,
  name: 'Primary Location',
}

describe('DeleteLocationModal', () => {
  const mockOnSuccess = vi.fn()
  const mockOnClose = vi.fn()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('renders confirmation modal with location name', () => {
    render(
      <DeleteLocationModal
        location={mockLocation}
        onSuccess={mockOnSuccess}
        onClose={mockOnClose}
      />
    )

    expect(screen.getByText('Eliminar Ubicación')).toBeInTheDocument()
    expect(screen.getByText(/Test Location/)).toBeInTheDocument()
    expect(screen.getByText(/Esta acción no se puede deshacer/)).toBeInTheDocument()
  })

  it('shows primary location warning when deleting primary', () => {
    render(
      <DeleteLocationModal
        location={mockPrimaryLocation}
        onSuccess={mockOnSuccess}
        onClose={mockOnClose}
      />
    )

    expect(screen.getByText(/Esta es la ubicación principal/)).toBeInTheDocument()
  })

  it('does not show primary warning for non-primary location', () => {
    render(
      <DeleteLocationModal
        location={mockLocation}
        onSuccess={mockOnSuccess}
        onClose={mockOnClose}
      />
    )

    expect(screen.queryByText(/Esta es la ubicación principal/)).not.toBeInTheDocument()
  })

  it('deletes location on confirm', async () => {
    vi.mocked(locationApi.deleteLocation).mockResolvedValue(undefined)
    vi.mocked(toast.showSuccess).mockImplementation(() => {})

    render(
      <DeleteLocationModal
        location={mockLocation}
        onSuccess={mockOnSuccess}
        onClose={mockOnClose}
      />
    )

    fireEvent.click(screen.getByText('Eliminar'))

    await waitFor(() => {
      expect(locationApi.deleteLocation).toHaveBeenCalledWith(1)
      expect(toast.showSuccess).toHaveBeenCalledWith('Ubicación eliminada exitosamente')
      expect(mockOnSuccess).toHaveBeenCalled()
    })
  })

  it('shows error for last location (AC#6)', async () => {
    vi.mocked(locationApi.deleteLocation).mockRejectedValue({
      response: {
        status: 400,
        data: {
          detail: 'No puedes eliminar la última ubicación. Una empresa debe tener al menos una ubicación.',
        },
      },
    })
    vi.mocked(toast.showError).mockImplementation(() => {})

    render(
      <DeleteLocationModal
        location={mockLocation}
        onSuccess={mockOnSuccess}
        onClose={mockOnClose}
      />
    )

    fireEvent.click(screen.getByText('Eliminar'))

    await waitFor(() => {
      expect(toast.showError).toHaveBeenCalledWith(
        'No puedes eliminar la última ubicación. Una empresa debe tener al menos una ubicación.'
      )
      // Modal should remain open (onSuccess not called)
      expect(mockOnSuccess).not.toHaveBeenCalled()
    })
  })

  it('closes modal when cancel clicked', () => {
    render(
      <DeleteLocationModal
        location={mockLocation}
        onSuccess={mockOnSuccess}
        onClose={mockOnClose}
      />
    )

    fireEvent.click(screen.getByText('Cancelar'))
    expect(mockOnClose).toHaveBeenCalled()
  })

  it('disables buttons while deleting', async () => {
    vi.mocked(locationApi.deleteLocation).mockImplementation(
      () => new Promise(() => {}) // Never resolves
    )

    render(
      <DeleteLocationModal
        location={mockLocation}
        onSuccess={mockOnSuccess}
        onClose={mockOnClose}
      />
    )

    fireEvent.click(screen.getByText('Eliminar'))

    await waitFor(() => {
      expect(screen.getByText('Cancelar')).toBeDisabled()
    })
  })
})
