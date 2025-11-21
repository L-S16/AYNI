/**
 * LocationFormModal Component Tests (Story 3.3 - Task 12)
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { LocationFormModal } from '../LocationFormModal'
import * as locationApi from '../../../api/locations'
import * as toast from '../../../utils/toast'

// Mock API and toast
vi.mock('../../../api/locations')
vi.mock('../../../utils/toast')

describe('LocationFormModal', () => {
  const mockOnSuccess = vi.fn()
  const mockOnClose = vi.fn()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  describe('Create Mode', () => {
    it('renders create form with empty fields', () => {
      render(
        <LocationFormModal
          companyId={123}
          onSuccess={mockOnSuccess}
          onClose={mockOnClose}
        />
      )

      expect(screen.getByText('Nueva Ubicación')).toBeInTheDocument()
      expect(screen.getByLabelText(/Nombre/)).toHaveValue('')
      expect(screen.getByLabelText(/Dirección/)).toHaveValue('')
      expect(screen.getByLabelText(/Sitio Web/)).toHaveValue('')
    })

    it('shows validation error when neither address nor website provided', async () => {
      render(
        <LocationFormModal
          companyId={123}
          onSuccess={mockOnSuccess}
          onClose={mockOnClose}
        />
      )

      // Fill only name
      fireEvent.change(screen.getByLabelText(/Nombre/), {
        target: { value: 'Test Location' },
      })

      // Submit form
      fireEvent.click(screen.getByText('Crear Ubicación'))

      await waitFor(() => {
        expect(screen.getByText('Debes proporcionar una dirección o sitio web')).toBeInTheDocument()
      })

      // API should not be called
      expect(locationApi.createLocation).not.toHaveBeenCalled()
    })

    it('creates location with address only', async () => {
      vi.mocked(locationApi.createLocation).mockResolvedValue({
        status: 'success',
        data: {
          id: 1,
          company_id: 123,
          name: 'Test Location',
          address: 'Test Address',
          website: null,
          is_primary: false,
          created_at: '2025-11-18T10:00:00Z',
          updated_at: '2025-11-18T10:00:00Z',
        },
        message: 'Ubicación creada exitosamente',
      })
      vi.mocked(toast.showSuccess).mockImplementation(() => {})

      render(
        <LocationFormModal
          companyId={123}
          onSuccess={mockOnSuccess}
          onClose={mockOnClose}
        />
      )

      fireEvent.change(screen.getByLabelText(/Nombre/), {
        target: { value: 'Test Location' },
      })
      fireEvent.change(screen.getByLabelText(/Dirección/), {
        target: { value: 'Test Address' },
      })

      fireEvent.click(screen.getByText('Crear Ubicación'))

      await waitFor(() => {
        expect(locationApi.createLocation).toHaveBeenCalledWith(123, {
          name: 'Test Location',
          address: 'Test Address',
          website: null,
        })
        expect(toast.showSuccess).toHaveBeenCalledWith('Ubicación creada exitosamente')
        expect(mockOnSuccess).toHaveBeenCalled()
      })
    })

    it('creates location with website only', async () => {
      vi.mocked(locationApi.createLocation).mockResolvedValue({
        status: 'success',
        data: {
          id: 1,
          company_id: 123,
          name: 'Online Store',
          address: null,
          website: 'https://store.example.com',
          is_primary: false,
          created_at: '2025-11-18T10:00:00Z',
          updated_at: '2025-11-18T10:00:00Z',
        },
        message: 'Ubicación creada exitosamente',
      })
      vi.mocked(toast.showSuccess).mockImplementation(() => {})

      render(
        <LocationFormModal
          companyId={123}
          onSuccess={mockOnSuccess}
          onClose={mockOnClose}
        />
      )

      fireEvent.change(screen.getByLabelText(/Nombre/), {
        target: { value: 'Online Store' },
      })
      fireEvent.change(screen.getByLabelText(/Sitio Web/), {
        target: { value: 'https://store.example.com' },
      })

      fireEvent.click(screen.getByText('Crear Ubicación'))

      await waitFor(() => {
        expect(locationApi.createLocation).toHaveBeenCalledWith(123, {
          name: 'Online Store',
          address: null,
          website: 'https://store.example.com',
        })
      })
    })

    it('shows API error message', async () => {
      vi.mocked(locationApi.createLocation).mockRejectedValue({
        response: {
          data: { detail: 'Server error' },
        },
      })
      vi.mocked(toast.showError).mockImplementation(() => {})

      render(
        <LocationFormModal
          companyId={123}
          onSuccess={mockOnSuccess}
          onClose={mockOnClose}
        />
      )

      fireEvent.change(screen.getByLabelText(/Nombre/), {
        target: { value: 'Test' },
      })
      fireEvent.change(screen.getByLabelText(/Dirección/), {
        target: { value: 'Address' },
      })

      fireEvent.click(screen.getByText('Crear Ubicación'))

      await waitFor(() => {
        expect(toast.showError).toHaveBeenCalledWith('Server error')
      })
    })
  })

  describe('Edit Mode', () => {
    const existingLocation: locationApi.Location = {
      id: 1,
      company_id: 123,
      name: 'Existing Location',
      address: 'Existing Address',
      website: 'https://existing.com',
      is_primary: true,
      created_at: '2025-11-18T10:00:00Z',
      updated_at: '2025-11-18T10:00:00Z',
    }

    it('renders edit form with pre-populated fields', () => {
      render(
        <LocationFormModal
          companyId={123}
          location={existingLocation}
          onSuccess={mockOnSuccess}
          onClose={mockOnClose}
        />
      )

      expect(screen.getByText('Editar Ubicación')).toBeInTheDocument()
      expect(screen.getByLabelText(/Nombre/)).toHaveValue('Existing Location')
      expect(screen.getByLabelText(/Dirección/)).toHaveValue('Existing Address')
      expect(screen.getByLabelText(/Sitio Web/)).toHaveValue('https://existing.com')
    })

    it('updates location on submit', async () => {
      vi.mocked(locationApi.updateLocation).mockResolvedValue({
        status: 'success',
        data: {
          ...existingLocation,
          name: 'Updated Location',
        },
        message: 'Ubicación actualizada exitosamente',
      })
      vi.mocked(toast.showSuccess).mockImplementation(() => {})

      render(
        <LocationFormModal
          companyId={123}
          location={existingLocation}
          onSuccess={mockOnSuccess}
          onClose={mockOnClose}
        />
      )

      fireEvent.change(screen.getByLabelText(/Nombre/), {
        target: { value: 'Updated Location' },
      })

      fireEvent.click(screen.getByText('Guardar Cambios'))

      await waitFor(() => {
        expect(locationApi.updateLocation).toHaveBeenCalledWith(1, {
          name: 'Updated Location',
          address: 'Existing Address',
          website: 'https://existing.com',
        })
        expect(toast.showSuccess).toHaveBeenCalledWith('Ubicación actualizada exitosamente')
        expect(mockOnSuccess).toHaveBeenCalled()
      })
    })
  })

  it('closes modal when cancel clicked', () => {
    render(
      <LocationFormModal
        companyId={123}
        onSuccess={mockOnSuccess}
        onClose={mockOnClose}
      />
    )

    fireEvent.click(screen.getByText('Cancelar'))
    expect(mockOnClose).toHaveBeenCalled()
  })

  it('closes modal when X button clicked', () => {
    render(
      <LocationFormModal
        companyId={123}
        onSuccess={mockOnSuccess}
        onClose={mockOnClose}
      />
    )

    fireEvent.click(screen.getByLabelText('Cerrar modal'))
    expect(mockOnClose).toHaveBeenCalled()
  })
})
