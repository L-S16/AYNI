/**
 * QuickActionsMenu Component Tests
 * Story 5.6: Hybrid Time Granularity Navigation (Task 10.4 - AC#5)
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { QuickActionsMenu } from '../QuickActionsMenu'

describe('QuickActionsMenu', () => {
  const mockOnActionSelect = vi.fn()

  beforeEach(() => {
    mockOnActionSelect.mockClear()
  })

  // ==========================================================================
  // AC#5: Quick Actions Display Tests
  // ==========================================================================

  it('should render trigger button', () => {
    render(<QuickActionsMenu onActionSelect={mockOnActionSelect} />)

    const triggerButton = screen.getByLabelText('Acciones rápidas de navegación')
    expect(triggerButton).toBeInTheDocument()
  })

  it('should NOT show menu items initially', () => {
    render(<QuickActionsMenu onActionSelect={mockOnActionSelect} />)

    expect(screen.queryByText('Hoy')).not.toBeInTheDocument()
    expect(screen.queryByText('Este Mes')).not.toBeInTheDocument()
  })

  it('should show all menu items when clicked', () => {
    render(<QuickActionsMenu onActionSelect={mockOnActionSelect} />)

    const triggerButton = screen.getByLabelText('Acciones rápidas de navegación')
    fireEvent.click(triggerButton)

    expect(screen.getByText('Hoy')).toBeInTheDocument()
    expect(screen.getByText('Este Mes')).toBeInTheDocument()
    expect(screen.getByText('Este Año')).toBeInTheDocument()
    expect(screen.getByText('Últimos 30 Días')).toBeInTheDocument()
  })

  it('should show description for each menu item', () => {
    render(<QuickActionsMenu onActionSelect={mockOnActionSelect} />)

    const triggerButton = screen.getByLabelText('Acciones rápidas de navegación')
    fireEvent.click(triggerButton)

    expect(screen.getByText('Vista del día actual')).toBeInTheDocument()
    expect(screen.getByText('Vista del mes actual')).toBeInTheDocument()
    expect(screen.getByText('Vista del año actual')).toBeInTheDocument()
  })

  // ==========================================================================
  // AC#5: Action Selection Tests
  // ==========================================================================

  it('should call onActionSelect with "this_month" when clicking Este Mes', () => {
    render(<QuickActionsMenu onActionSelect={mockOnActionSelect} disabledActions={['last_30_days']} />)

    fireEvent.click(screen.getByLabelText('Acciones rápidas de navegación'))
    fireEvent.click(screen.getByText('Este Mes'))

    expect(mockOnActionSelect).toHaveBeenCalledTimes(1)
    expect(mockOnActionSelect).toHaveBeenCalledWith(
      'this_month',
      expect.objectContaining({
        year: expect.any(Number),
        month: expect.any(Number),
      })
    )
  })

  it('should call onActionSelect with "this_year" when clicking Este Año', () => {
    render(<QuickActionsMenu onActionSelect={mockOnActionSelect} disabledActions={['last_30_days']} />)

    fireEvent.click(screen.getByLabelText('Acciones rápidas de navegación'))
    fireEvent.click(screen.getByText('Este Año'))

    expect(mockOnActionSelect).toHaveBeenCalledTimes(1)
    expect(mockOnActionSelect).toHaveBeenCalledWith(
      'this_year',
      expect.objectContaining({
        year: expect.any(Number),
      })
    )
  })

  it('should pass current year in target for Este Año', () => {
    const currentYear = new Date().getFullYear()
    render(<QuickActionsMenu onActionSelect={mockOnActionSelect} disabledActions={['last_30_days']} />)

    fireEvent.click(screen.getByLabelText('Acciones rápidas de navegación'))
    fireEvent.click(screen.getByText('Este Año'))

    expect(mockOnActionSelect).toHaveBeenCalledWith(
      'this_year',
      { year: currentYear }
    )
  })

  it('should pass current month in target for Este Mes', () => {
    const now = new Date()
    render(<QuickActionsMenu onActionSelect={mockOnActionSelect} disabledActions={['last_30_days']} />)

    fireEvent.click(screen.getByLabelText('Acciones rápidas de navegación'))
    fireEvent.click(screen.getByText('Este Mes'))

    expect(mockOnActionSelect).toHaveBeenCalledWith(
      'this_month',
      {
        year: now.getFullYear(),
        month: now.getMonth() + 1,
      }
    )
  })

  // ==========================================================================
  // AC#5: Disabled Actions Tests
  // ==========================================================================

  it('should disable "Últimos 30 Días" by default (placeholder)', () => {
    render(<QuickActionsMenu onActionSelect={mockOnActionSelect} disabledActions={['last_30_days']} />)

    fireEvent.click(screen.getByLabelText('Acciones rápidas de navegación'))

    const last30DaysItem = screen.getByText('Últimos 30 Días').closest('button')
    expect(last30DaysItem).toBeDisabled()
  })

  it('should NOT call onActionSelect when clicking disabled action', () => {
    render(<QuickActionsMenu onActionSelect={mockOnActionSelect} disabledActions={['last_30_days']} />)

    fireEvent.click(screen.getByLabelText('Acciones rápidas de navegación'))
    const last30DaysItem = screen.getByText('Últimos 30 Días').closest('button')
    if (last30DaysItem) fireEvent.click(last30DaysItem)

    expect(mockOnActionSelect).not.toHaveBeenCalled()
  })

  it('should show "Próximamente" for disabled actions', () => {
    render(<QuickActionsMenu onActionSelect={mockOnActionSelect} disabledActions={['last_30_days']} />)

    fireEvent.click(screen.getByLabelText('Acciones rápidas de navegación'))

    // The "Próximamente" badge should appear for disabled items (appears in description and badge)
    const proximamenteElements = screen.getAllByText('Próximamente')
    expect(proximamenteElements.length).toBeGreaterThan(0)
  })

  // ==========================================================================
  // Menu Behavior Tests
  // ==========================================================================

  it('should close menu after selecting an action', () => {
    render(<QuickActionsMenu onActionSelect={mockOnActionSelect} disabledActions={['last_30_days']} />)

    fireEvent.click(screen.getByLabelText('Acciones rápidas de navegación'))
    expect(screen.getByText('Este Año')).toBeInTheDocument()

    fireEvent.click(screen.getByText('Este Año'))
    expect(screen.queryByText('Este Año')).not.toBeInTheDocument()
  })

  it('should toggle menu on trigger button click', () => {
    render(<QuickActionsMenu onActionSelect={mockOnActionSelect} />)

    const triggerButton = screen.getByLabelText('Acciones rápidas de navegación')

    // Open
    fireEvent.click(triggerButton)
    expect(screen.getByText('Este Mes')).toBeInTheDocument()

    // Close
    fireEvent.click(triggerButton)
    expect(screen.queryByText('Este Mes')).not.toBeInTheDocument()
  })

  it('should close menu on Escape key', () => {
    render(<QuickActionsMenu onActionSelect={mockOnActionSelect} />)

    fireEvent.click(screen.getByLabelText('Acciones rápidas de navegación'))
    expect(screen.getByText('Este Mes')).toBeInTheDocument()

    fireEvent.keyDown(screen.getByRole('menu'), { key: 'Escape' })
    expect(screen.queryByText('Este Mes')).not.toBeInTheDocument()
  })

  // ==========================================================================
  // Accessibility Tests
  // ==========================================================================

  it('should have proper aria-haspopup on trigger', () => {
    render(<QuickActionsMenu onActionSelect={mockOnActionSelect} />)

    const triggerButton = screen.getByLabelText('Acciones rápidas de navegación')
    expect(triggerButton).toHaveAttribute('aria-haspopup', 'menu')
  })

  it('should have aria-expanded reflecting menu state', () => {
    render(<QuickActionsMenu onActionSelect={mockOnActionSelect} />)

    const triggerButton = screen.getByLabelText('Acciones rápidas de navegación')

    expect(triggerButton).toHaveAttribute('aria-expanded', 'false')

    fireEvent.click(triggerButton)
    expect(triggerButton).toHaveAttribute('aria-expanded', 'true')
  })

  it('should have menu role on dropdown', () => {
    render(<QuickActionsMenu onActionSelect={mockOnActionSelect} />)

    fireEvent.click(screen.getByLabelText('Acciones rápidas de navegación'))

    expect(screen.getByRole('menu')).toBeInTheDocument()
  })

  it('should have menuitem role on action buttons', () => {
    render(<QuickActionsMenu onActionSelect={mockOnActionSelect} />)

    fireEvent.click(screen.getByLabelText('Acciones rápidas de navegación'))

    const menuItems = screen.getAllByRole('menuitem')
    expect(menuItems.length).toBe(4) // 4 menu items
  })
})
