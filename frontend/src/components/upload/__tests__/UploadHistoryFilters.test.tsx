/**
 * UploadHistoryFilters Component Tests
 * Story 4.8 - AC#2: History Filtering
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import UploadHistoryFilters from '../UploadHistoryFilters'
import type { UploadListFilters } from '../../../api/data'

describe('UploadHistoryFilters', () => {
  const mockLocations = [
    { id: 1, name: 'Sucursal Norte' },
    { id: 2, name: 'Sucursal Sur' },
    { id: 3, name: 'Sucursal Centro' },
  ]

  const defaultProps = {
    filters: {} as UploadListFilters,
    onFiltersChange: vi.fn(),
    locations: mockLocations,
    isLoading: false,
  }

  beforeEach(() => {
    vi.clearAllMocks()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  // Helper to get select elements by their preceding label text
  const getSelectByLabel = (container: HTMLElement, labelText: string): HTMLSelectElement => {
    const labels = container.querySelectorAll('label')
    for (const label of labels) {
      if (label.textContent?.includes(labelText)) {
        const select = label.parentElement?.querySelector('select')
        if (select) return select as HTMLSelectElement
      }
    }
    throw new Error(`Select with label "${labelText}" not found`)
  }

  // Helper to get input elements by their preceding label text
  const getInputByLabel = (container: HTMLElement, labelText: string): HTMLInputElement => {
    const labels = container.querySelectorAll('label')
    for (const label of labels) {
      if (label.textContent?.includes(labelText)) {
        const input = label.parentElement?.querySelector('input')
        if (input) return input as HTMLInputElement
      }
    }
    throw new Error(`Input with label "${labelText}" not found`)
  }

  describe('rendering', () => {
    it('renders filter toggle button', () => {
      render(<UploadHistoryFilters {...defaultProps} />)

      expect(screen.getByText('Filtros')).toBeInTheDocument()
    })

    it('shows "Mostrar" text when collapsed', () => {
      render(<UploadHistoryFilters {...defaultProps} />)

      expect(screen.getByText('Mostrar')).toBeInTheDocument()
    })

    it('expands filter panel on click', () => {
      const { container } = render(<UploadHistoryFilters {...defaultProps} />)

      fireEvent.click(screen.getByText('Filtros'))

      expect(screen.getByText('Ocultar')).toBeInTheDocument()
      expect(getSelectByLabel(container, 'Ubicacion')).toBeInTheDocument()
      expect(getSelectByLabel(container, 'Estado')).toBeInTheDocument()
      expect(getInputByLabel(container, 'Desde')).toBeInTheDocument()
      expect(getInputByLabel(container, 'Hasta')).toBeInTheDocument()
    })

    it('shows "Activos" badge when filters are active', () => {
      const activeFilters: UploadListFilters = { status: 'COMPLETED' }
      render(
        <UploadHistoryFilters
          {...defaultProps}
          filters={activeFilters}
        />
      )

      expect(screen.getByText('Activos')).toBeInTheDocument()
    })

    it('auto-expands when filters are active', () => {
      const activeFilters: UploadListFilters = { location_id: 1 }
      render(
        <UploadHistoryFilters
          {...defaultProps}
          filters={activeFilters}
        />
      )

      // Should be expanded when filters are active
      expect(screen.getByText('Ocultar')).toBeInTheDocument()
    })
  })

  describe('location filter', () => {
    it('renders all location options', () => {
      const { container } = render(<UploadHistoryFilters {...defaultProps} />)

      fireEvent.click(screen.getByText('Filtros'))

      const locationSelect = getSelectByLabel(container, 'Ubicacion')
      expect(locationSelect).toBeInTheDocument()

      // Check default option
      expect(screen.getByText('Todas las ubicaciones')).toBeInTheDocument()

      // Check location options
      expect(screen.getByText('Sucursal Norte')).toBeInTheDocument()
      expect(screen.getByText('Sucursal Sur')).toBeInTheDocument()
      expect(screen.getByText('Sucursal Centro')).toBeInTheDocument()
    })

    it('calls onFiltersChange when location is selected', () => {
      const onFiltersChange = vi.fn()
      const { container } = render(
        <UploadHistoryFilters
          {...defaultProps}
          onFiltersChange={onFiltersChange}
        />
      )

      fireEvent.click(screen.getByText('Filtros'))

      const locationSelect = getSelectByLabel(container, 'Ubicacion')
      fireEvent.change(locationSelect, { target: { value: '2' } })

      expect(onFiltersChange).toHaveBeenCalledWith({ location_id: 2 })
    })

    it('clears location filter when "Todas" is selected', () => {
      const onFiltersChange = vi.fn()
      const { container } = render(
        <UploadHistoryFilters
          {...defaultProps}
          filters={{ location_id: 1 }}
          onFiltersChange={onFiltersChange}
        />
      )

      // Auto-expands since filters are active
      const locationSelect = getSelectByLabel(container, 'Ubicacion')
      fireEvent.change(locationSelect, { target: { value: '' } })

      expect(onFiltersChange).toHaveBeenCalledWith({ location_id: undefined })
    })
  })

  describe('status filter', () => {
    it('renders all status options in Spanish', () => {
      render(<UploadHistoryFilters {...defaultProps} />)

      fireEvent.click(screen.getByText('Filtros'))

      // Check all status options are present with Spanish labels
      expect(screen.getByText('Todos los estados')).toBeInTheDocument()
      expect(screen.getByText('Pendiente')).toBeInTheDocument()
      expect(screen.getByText('Validando')).toBeInTheDocument()
      expect(screen.getByText('Procesando')).toBeInTheDocument()
      expect(screen.getByText('Agregando')).toBeInTheDocument()
      expect(screen.getByText('Completado')).toBeInTheDocument()
      expect(screen.getByText('Fallido')).toBeInTheDocument()
    })

    it('calls onFiltersChange when status is selected', () => {
      const onFiltersChange = vi.fn()
      const { container } = render(
        <UploadHistoryFilters
          {...defaultProps}
          onFiltersChange={onFiltersChange}
        />
      )

      fireEvent.click(screen.getByText('Filtros'))

      const statusSelect = getSelectByLabel(container, 'Estado')
      fireEvent.change(statusSelect, { target: { value: 'COMPLETED' } })

      expect(onFiltersChange).toHaveBeenCalledWith({ status: 'COMPLETED' })
    })
  })

  describe('date filters', () => {
    it('calls onFiltersChange when date_from is set', () => {
      const onFiltersChange = vi.fn()
      const { container } = render(
        <UploadHistoryFilters
          {...defaultProps}
          onFiltersChange={onFiltersChange}
        />
      )

      fireEvent.click(screen.getByText('Filtros'))

      const dateFromInput = getInputByLabel(container, 'Desde')
      fireEvent.change(dateFromInput, { target: { value: '2024-01-15' } })

      expect(onFiltersChange).toHaveBeenCalledWith({ date_from: '2024-01-15' })
    })

    it('calls onFiltersChange when date_to is set', () => {
      const onFiltersChange = vi.fn()
      const { container } = render(
        <UploadHistoryFilters
          {...defaultProps}
          onFiltersChange={onFiltersChange}
        />
      )

      fireEvent.click(screen.getByText('Filtros'))

      const dateToInput = getInputByLabel(container, 'Hasta')
      fireEvent.change(dateToInput, { target: { value: '2024-01-31' } })

      expect(onFiltersChange).toHaveBeenCalledWith({ date_to: '2024-01-31' })
    })

    it('preserves existing filters when adding new one', () => {
      const onFiltersChange = vi.fn()
      const existingFilters: UploadListFilters = {
        location_id: 1,
        status: 'COMPLETED',
      }
      const { container } = render(
        <UploadHistoryFilters
          {...defaultProps}
          filters={existingFilters}
          onFiltersChange={onFiltersChange}
        />
      )

      // Auto-expands since filters are active
      const dateFromInput = getInputByLabel(container, 'Desde')
      fireEvent.change(dateFromInput, { target: { value: '2024-01-01' } })

      expect(onFiltersChange).toHaveBeenCalledWith({
        location_id: 1,
        status: 'COMPLETED',
        date_from: '2024-01-01',
      })
    })
  })

  describe('clear filters', () => {
    it('shows "Limpiar filtros" button when filters are active', () => {
      const activeFilters: UploadListFilters = { status: 'FAILED' }
      render(
        <UploadHistoryFilters
          {...defaultProps}
          filters={activeFilters}
        />
      )

      // Auto-expands when filters active
      expect(screen.getByText('Limpiar filtros')).toBeInTheDocument()
    })

    it('does not show clear button when no filters are active', () => {
      render(<UploadHistoryFilters {...defaultProps} />)

      fireEvent.click(screen.getByText('Filtros'))

      expect(screen.queryByText('Limpiar filtros')).not.toBeInTheDocument()
    })

    it('calls onFiltersChange with empty object when clear is clicked', () => {
      const onFiltersChange = vi.fn()
      const activeFilters: UploadListFilters = {
        location_id: 1,
        status: 'COMPLETED',
        date_from: '2024-01-01',
        date_to: '2024-01-31',
      }
      render(
        <UploadHistoryFilters
          {...defaultProps}
          filters={activeFilters}
          onFiltersChange={onFiltersChange}
        />
      )

      fireEvent.click(screen.getByText('Limpiar filtros'))

      expect(onFiltersChange).toHaveBeenCalledWith({})
    })
  })

  describe('loading state', () => {
    it('disables all inputs when loading', () => {
      const { container } = render(
        <UploadHistoryFilters
          {...defaultProps}
          isLoading={true}
        />
      )

      fireEvent.click(screen.getByText('Filtros'))

      const locationSelect = getSelectByLabel(container, 'Ubicacion')
      const statusSelect = getSelectByLabel(container, 'Estado')
      const dateFromInput = getInputByLabel(container, 'Desde')
      const dateToInput = getInputByLabel(container, 'Hasta')

      expect(locationSelect).toBeDisabled()
      expect(statusSelect).toBeDisabled()
      expect(dateFromInput).toBeDisabled()
      expect(dateToInput).toBeDisabled()
    })

    it('disables clear button when loading', () => {
      render(
        <UploadHistoryFilters
          {...defaultProps}
          filters={{ status: 'COMPLETED' }}
          isLoading={true}
        />
      )

      const clearButton = screen.getByText('Limpiar filtros')
      expect(clearButton).toBeDisabled()
    })
  })

  describe('filter combinations', () => {
    it('shows active badge for multiple filters', () => {
      const multipleFilters: UploadListFilters = {
        location_id: 1,
        status: 'COMPLETED',
        date_from: '2024-01-01',
      }
      render(
        <UploadHistoryFilters
          {...defaultProps}
          filters={multipleFilters}
        />
      )

      expect(screen.getByText('Activos')).toBeInTheDocument()
    })

    it('correctly displays all active filter values', () => {
      const multipleFilters: UploadListFilters = {
        location_id: 2,
        status: 'FAILED',
      }
      const { container } = render(
        <UploadHistoryFilters
          {...defaultProps}
          filters={multipleFilters}
        />
      )

      // Auto-expands since filters are active
      const locationSelect = getSelectByLabel(container, 'Ubicacion')
      const statusSelect = getSelectByLabel(container, 'Estado')

      expect(locationSelect.value).toBe('2')
      expect(statusSelect.value).toBe('FAILED')
    })
  })
})
