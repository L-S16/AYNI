/**
 * TimeNavigationTabs Component Tests
 * Story 5.6: Hybrid Time Granularity Navigation (Task 10.1 - AC#1, AC#2)
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { TimeNavigationTabs } from '../TimeNavigationTabs'

describe('TimeNavigationTabs', () => {
  const mockOnViewChange = vi.fn()

  beforeEach(() => {
    mockOnViewChange.mockClear()
  })

  // ==========================================================================
  // AC#1: Tab Display Tests
  // ==========================================================================

  it('should render all three tabs: Anual, Mensual, Diario', () => {
    render(
      <TimeNavigationTabs
        activeView="annual"
        onViewChange={mockOnViewChange}
      />
    )

    expect(screen.getByText('Anual')).toBeInTheDocument()
    expect(screen.getByText('Mensual')).toBeInTheDocument()
    expect(screen.getByText('Diario')).toBeInTheDocument()
  })

  it('should visually highlight the active tab (annual)', () => {
    render(
      <TimeNavigationTabs
        activeView="annual"
        onViewChange={mockOnViewChange}
      />
    )

    const annualTab = screen.getByText('Anual')
    expect(annualTab.className).toContain('bg-white')
    expect(annualTab.className).toContain('text-sky-700')
  })

  it('should visually highlight the active tab (monthly)', () => {
    render(
      <TimeNavigationTabs
        activeView="monthly"
        onViewChange={mockOnViewChange}
      />
    )

    const monthlyTab = screen.getByText('Mensual')
    expect(monthlyTab.className).toContain('bg-white')
    expect(monthlyTab.className).toContain('text-sky-700')
  })

  it('should disable daily tab by default (placeholder)', () => {
    render(
      <TimeNavigationTabs
        activeView="annual"
        onViewChange={mockOnViewChange}
      />
    )

    const dailyTab = screen.getByText('Diario')
    expect(dailyTab).toBeDisabled()
    expect(dailyTab.className).toContain('cursor-not-allowed')
  })

  // ==========================================================================
  // AC#2: Tab Switching Tests
  // ==========================================================================

  it('should call onViewChange when clicking a tab', () => {
    render(
      <TimeNavigationTabs
        activeView="annual"
        onViewChange={mockOnViewChange}
      />
    )

    fireEvent.click(screen.getByText('Mensual'))
    expect(mockOnViewChange).toHaveBeenCalledWith('monthly')
  })

  it('should NOT call onViewChange when clicking disabled tab', () => {
    render(
      <TimeNavigationTabs
        activeView="annual"
        onViewChange={mockOnViewChange}
        disabledViews={['daily']}
      />
    )

    fireEvent.click(screen.getByText('Diario'))
    expect(mockOnViewChange).not.toHaveBeenCalled()
  })

  it('should allow clicking active tab (no change)', () => {
    render(
      <TimeNavigationTabs
        activeView="annual"
        onViewChange={mockOnViewChange}
      />
    )

    fireEvent.click(screen.getByText('Anual'))
    expect(mockOnViewChange).toHaveBeenCalledWith('annual')
  })

  // ==========================================================================
  // Accessibility Tests
  // ==========================================================================

  it('should have proper ARIA attributes for tablist', () => {
    render(
      <TimeNavigationTabs
        activeView="annual"
        onViewChange={mockOnViewChange}
      />
    )

    const tablist = screen.getByRole('tablist')
    expect(tablist).toHaveAttribute('aria-label', 'Navegación de período de tiempo')
  })

  it('should have proper aria-selected for active tab', () => {
    render(
      <TimeNavigationTabs
        activeView="monthly"
        onViewChange={mockOnViewChange}
      />
    )

    const tabs = screen.getAllByRole('tab')
    const annualTab = tabs.find(tab => tab.textContent?.includes('Anual'))
    const monthlyTab = tabs.find(tab => tab.textContent?.includes('Mensual'))

    expect(annualTab).toHaveAttribute('aria-selected', 'false')
    expect(monthlyTab).toHaveAttribute('aria-selected', 'true')
  })

  it('should have focus indicators for keyboard navigation', () => {
    render(
      <TimeNavigationTabs
        activeView="annual"
        onViewChange={mockOnViewChange}
      />
    )

    const tabs = screen.getAllByRole('tab')
    tabs.forEach(tab => {
      expect(tab.className).toContain('focus:ring-2')
      expect(tab.className).toContain('focus:ring-sky-500')
    })
  })

  // ==========================================================================
  // Custom Disabled Views Tests
  // ==========================================================================

  it('should respect custom disabledViews array', () => {
    render(
      <TimeNavigationTabs
        activeView="annual"
        onViewChange={mockOnViewChange}
        disabledViews={['monthly', 'daily']}
      />
    )

    const monthlyTab = screen.getByText('Mensual')
    const dailyTab = screen.getByText('Diario')

    expect(monthlyTab).toBeDisabled()
    expect(dailyTab).toBeDisabled()
  })

  it('should enable all tabs when disabledViews is empty', () => {
    render(
      <TimeNavigationTabs
        activeView="annual"
        onViewChange={mockOnViewChange}
        disabledViews={[]}
      />
    )

    const dailyTab = screen.getByText('Diario')
    expect(dailyTab).not.toBeDisabled()
  })
})
