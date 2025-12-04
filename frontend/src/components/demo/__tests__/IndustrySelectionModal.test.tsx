/**
 * IndustrySelectionModal Component Tests (Story 3.2 - Task 12)
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { IndustrySelectionModal } from '../IndustrySelectionModal'
import * as demoApi from '../../../api/demo'
import * as toast from '../../../utils/toast'

// Mock API and toast
vi.mock('../../../api/demo')
vi.mock('../../../utils/toast')

describe('IndustrySelectionModal', () => {
  const mockOnSuccess = vi.fn()
  const mockOnClose = vi.fn()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('renders modal with all 5 industry options', () => {
    render(
      <IndustrySelectionModal onSuccess={mockOnSuccess} onClose={mockOnClose} />
    )

    // Check title
    expect(screen.getByText('Bienvenido a MasMeCrece')).toBeInTheDocument()

    // Check all 5 industries are rendered
    expect(screen.getByText('Restaurante')).toBeInTheDocument()
    expect(screen.getByText('Distribuidor')).toBeInTheDocument()
    expect(screen.getByText('Vestuario')).toBeInTheDocument()
    expect(screen.getByText('Electrónica')).toBeInTheDocument()
    expect(screen.getByText('Salud')).toBeInTheDocument()

    // Check info box
    expect(screen.getByText('Tu empresa demo incluirá:')).toBeInTheDocument()
    expect(
      screen.getByText(/10,000 transacciones de los últimos 12 meses/)
    ).toBeInTheDocument()
  })

  it('allows selecting an industry', () => {
    render(
      <IndustrySelectionModal onSuccess={mockOnSuccess} onClose={mockOnClose} />
    )

    const restaurantButton = screen.getByText('Restaurante').closest('button')
    fireEvent.click(restaurantButton!)

    // Button should be selected (aria-pressed)
    expect(restaurantButton).toHaveAttribute('aria-pressed', 'true')
  })

  it('disables submit button when no industry selected', () => {
    render(
      <IndustrySelectionModal onSuccess={mockOnSuccess} onClose={mockOnClose} />
    )

    const submitButton = screen.getByText('Crear Empresa Demo')
    expect(submitButton).toBeDisabled()
  })

  it('enables submit button when industry selected', () => {
    render(
      <IndustrySelectionModal onSuccess={mockOnSuccess} onClose={mockOnClose} />
    )

    // Select Restaurant
    const restaurantButton = screen.getByText('Restaurante').closest('button')
    fireEvent.click(restaurantButton!)

    // Submit button should be enabled
    const submitButton = screen.getByText('Crear Empresa Demo')
    expect(submitButton).not.toBeDisabled()
  })

  it('calls createDemoCompany API on submit', async () => {
    const mockResponse = {
      status: 'success',
      message: 'Empresa demo creada exitosamente',
      access_token: 'new_token',
      refresh_token: 'new_refresh_token',
      data: {
        id: 1,
        name: 'Demo - Restaurant',
        is_demo: true,
      },
    }

    vi.mocked(demoApi.createDemoCompany).mockResolvedValue(mockResponse as demoApi.DemoCreateResponse)
    vi.mocked(toast.showSuccess).mockImplementation(() => {})

    render(
      <IndustrySelectionModal onSuccess={mockOnSuccess} onClose={mockOnClose} />
    )

    // Select Restaurant
    const restaurantButton = screen.getByText('Restaurante').closest('button')
    fireEvent.click(restaurantButton!)

    // Submit
    const submitButton = screen.getByText('Crear Empresa Demo')
    fireEvent.click(submitButton)

    // Wait for API call
    await waitFor(() => {
      expect(demoApi.createDemoCompany).toHaveBeenCalledWith('Restaurant')
    })

    // Success toast shown
    expect(toast.showSuccess).toHaveBeenCalledWith('Empresa demo creada exitosamente')
  })

  it('shows error message on API failure', async () => {
    const errorMessage = 'Demo company already created for this user'
    vi.mocked(demoApi.createDemoCompany).mockRejectedValue({
      response: {
        data: {
          detail: errorMessage,
        },
      },
    })
    vi.mocked(toast.showError).mockImplementation(() => {})

    render(
      <IndustrySelectionModal onSuccess={mockOnSuccess} onClose={mockOnClose} />
    )

    // Select and submit
    const restaurantButton = screen.getByText('Restaurante').closest('button')
    fireEvent.click(restaurantButton!)
    const submitButton = screen.getByText('Crear Empresa Demo')
    fireEvent.click(submitButton)

    // Wait for error toast
    await waitFor(() => {
      expect(toast.showError).toHaveBeenCalledWith(errorMessage)
    })
  })

  it('calls onClose when close button clicked', () => {
    render(
      <IndustrySelectionModal onSuccess={mockOnSuccess} onClose={mockOnClose} />
    )

    const closeButton = screen.getByLabelText('Cerrar modal')
    fireEvent.click(closeButton)

    expect(mockOnClose).toHaveBeenCalled()
  })

  it('calls onClose when "Crear empresa real después" clicked', () => {
    render(
      <IndustrySelectionModal onSuccess={mockOnSuccess} onClose={mockOnClose} />
    )

    const skipButton = screen.getByText('Crear empresa real después')
    fireEvent.click(skipButton)

    expect(mockOnClose).toHaveBeenCalled()
  })
})
