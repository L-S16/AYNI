/**
 * LocationsList Component Tests (Story 3.3 - Task 12)
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { LocationsList } from '../LocationsList'
import * as locationApi from '../../../api/locations'
import * as toast from '../../../utils/toast'

// Mock API and toast
vi.mock('../../../api/locations')
vi.mock('../../../utils/toast')

const mockLocations: locationApi.Location[] = [
  {
    id: 1,
    company_id: 123,
    name: 'Casa Matriz',
    address: 'Av. Providencia 123',
    website: null,
    is_primary: true,
    created_at: '2025-11-18T10:00:00Z',
    updated_at: '2025-11-18T10:00:00Z',
  },
  {
    id: 2,
    company_id: 123,
    name: 'Sucursal Las Condes',
    address: 'Av. Las Condes 456',
    website: null,
    is_primary: false,
    created_at: '2025-11-18T11:00:00Z',
    updated_at: '2025-11-18T11:00:00Z',
  },
]

describe('LocationsList', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('renders loading skeleton while fetching', () => {
    vi.mocked(locationApi.listLocations).mockImplementation(
      () => new Promise(() => {}) // Never resolves
    )

    render(<LocationsList companyId={123} />)

    // Should show loading skeleton (animated divs)
    expect(document.querySelector('.animate-pulse')).toBeInTheDocument()
  })

  it('renders locations list after fetch', async () => {
    vi.mocked(locationApi.listLocations).mockResolvedValue(mockLocations)

    render(<LocationsList companyId={123} />)

    await waitFor(() => {
      expect(screen.getByText('Casa Matriz')).toBeInTheDocument()
      expect(screen.getByText('Sucursal Las Condes')).toBeInTheDocument()
    })

    // Primary badge should be visible
    expect(screen.getByText('Principal')).toBeInTheDocument()

    // Address should be displayed
    expect(screen.getByText('Av. Providencia 123')).toBeInTheDocument()
  })

  it('renders empty state when no locations', async () => {
    vi.mocked(locationApi.listLocations).mockResolvedValue([])

    render(<LocationsList companyId={123} />)

    await waitFor(() => {
      expect(screen.getByText('No hay ubicaciones. Agrega tu primera ubicación.')).toBeInTheDocument()
    })
  })

  it('renders error state on fetch failure', async () => {
    vi.mocked(locationApi.listLocations).mockRejectedValue(new Error('Network error'))

    render(<LocationsList companyId={123} />)

    await waitFor(() => {
      expect(screen.getByText('Error al cargar ubicaciones')).toBeInTheDocument()
      expect(screen.getByText('Reintentar')).toBeInTheDocument()
    })
  })

  it('shows "Hacer principal" button only for non-primary locations', async () => {
    vi.mocked(locationApi.listLocations).mockResolvedValue(mockLocations)

    render(<LocationsList companyId={123} />)

    await waitFor(() => {
      // Only one "Hacer principal" button (for the non-primary location)
      const setPrimaryButtons = screen.getAllByText('Hacer principal')
      expect(setPrimaryButtons).toHaveLength(1)
    })
  })

  it('calls setPrimaryLocation when "Hacer principal" clicked', async () => {
    vi.mocked(locationApi.listLocations).mockResolvedValue(mockLocations)
    vi.mocked(locationApi.setPrimaryLocation).mockResolvedValue({
      status: 'success',
      data: { ...mockLocations[1], is_primary: true },
      message: 'Ubicación principal actualizada',
    })
    vi.mocked(toast.showSuccess).mockImplementation(() => {})

    render(<LocationsList companyId={123} />)

    await waitFor(() => {
      expect(screen.getByText('Sucursal Las Condes')).toBeInTheDocument()
    })

    const setPrimaryButton = screen.getByText('Hacer principal')
    fireEvent.click(setPrimaryButton)

    await waitFor(() => {
      expect(locationApi.setPrimaryLocation).toHaveBeenCalledWith(2)
      expect(toast.showSuccess).toHaveBeenCalledWith('Ubicación principal actualizada')
    })
  })

  it('opens add modal when "+ Agregar Ubicación" clicked', async () => {
    vi.mocked(locationApi.listLocations).mockResolvedValue(mockLocations)

    render(<LocationsList companyId={123} />)

    await waitFor(() => {
      expect(screen.getByText('+ Agregar Ubicación')).toBeInTheDocument()
    })

    fireEvent.click(screen.getByText('+ Agregar Ubicación'))

    await waitFor(() => {
      expect(screen.getByText('Nueva Ubicación')).toBeInTheDocument()
    })
  })

  it('opens edit modal when edit button clicked', async () => {
    vi.mocked(locationApi.listLocations).mockResolvedValue(mockLocations)

    render(<LocationsList companyId={123} />)

    await waitFor(() => {
      expect(screen.getByText('Casa Matriz')).toBeInTheDocument()
    })

    const editButtons = screen.getAllByLabelText('Editar ubicación')
    fireEvent.click(editButtons[0])

    await waitFor(() => {
      expect(screen.getByText('Editar Ubicación')).toBeInTheDocument()
    })
  })

  it('opens delete modal when delete button clicked', async () => {
    vi.mocked(locationApi.listLocations).mockResolvedValue(mockLocations)

    render(<LocationsList companyId={123} />)

    await waitFor(() => {
      expect(screen.getByText('Casa Matriz')).toBeInTheDocument()
    })

    const deleteButtons = screen.getAllByLabelText('Eliminar ubicación')
    fireEvent.click(deleteButtons[0])

    await waitFor(() => {
      expect(screen.getByText('Eliminar Ubicación')).toBeInTheDocument()
    })
  })
})
