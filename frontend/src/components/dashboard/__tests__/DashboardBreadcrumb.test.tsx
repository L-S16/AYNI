/**
 * DashboardBreadcrumb Component Tests
 * Story 3.6: Multi-Location Dashboard View Toggle (Task 9 - AC#2, AC#5)
 */

import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { DashboardBreadcrumb } from '../DashboardBreadcrumb'

describe('DashboardBreadcrumb', () => {
  const mockOnCompanyClick = vi.fn()

  it('should render company-level breadcrumb when no location selected (AC#5)', () => {
    render(
      <DashboardBreadcrumb
        companyName="Mi Empresa"
        onCompanyClick={mockOnCompanyClick}
      />
    )

    // Should show only "Dashboard" (not clickable, current page)
    const dashboardText = screen.getByText('Dashboard')
    expect(dashboardText).toBeInTheDocument()

    // Should NOT show company name or location
    expect(screen.queryByText('Mi Empresa')).not.toBeInTheDocument()
  })

  it('should render location-level breadcrumb when location selected (AC#2)', () => {
    render(
      <DashboardBreadcrumb
        companyName="Mi Empresa"
        locationName="Sucursal Las Condes"
        onCompanyClick={mockOnCompanyClick}
      />
    )

    // Should show: Dashboard > Company > Location
    expect(screen.getByText('Dashboard')).toBeInTheDocument()
    expect(screen.getByText('Mi Empresa')).toBeInTheDocument()
    expect(screen.getByText('Sucursal Las Condes')).toBeInTheDocument()
  })

  it('should make Dashboard and Company clickable in location view', () => {
    render(
      <DashboardBreadcrumb
        companyName="Mi Empresa"
        locationName="Sucursal Las Condes"
        onCompanyClick={mockOnCompanyClick}
      />
    )

    // Find all buttons (Dashboard and Company should be clickable)
    const buttons = screen.getAllByRole('button')

    // Both Dashboard and Company buttons should exist
    expect(buttons.length).toBe(2)

    // Click Dashboard button (first button)
    fireEvent.click(buttons[0])
    expect(mockOnCompanyClick).toHaveBeenCalledTimes(1)

    // Click Company button (second button)
    fireEvent.click(buttons[1])
    expect(mockOnCompanyClick).toHaveBeenCalledTimes(2)
  })

  it('should NOT make location name clickable (current page)', () => {
    render(
      <DashboardBreadcrumb
        companyName="Mi Empresa"
        locationName="Sucursal Las Condes"
        onCompanyClick={mockOnCompanyClick}
      />
    )

    // Location name should be a span, not a button
    const locationElement = screen.getByText('Sucursal Las Condes')
    expect(locationElement.tagName).toBe('SPAN')
  })

  it('should display separator icons between breadcrumb items', () => {
    const { container } = render(
      <DashboardBreadcrumb
        companyName="Mi Empresa"
        locationName="Sucursal Las Condes"
        onCompanyClick={mockOnCompanyClick}
      />
    )

    // Should have 2 separator SVG icons (between 3 items)
    const separators = container.querySelectorAll('svg')
    expect(separators.length).toBe(2)
  })

  it('should have proper link styling for clickable items', () => {
    render(
      <DashboardBreadcrumb
        companyName="Mi Empresa"
        locationName="Sucursal Las Condes"
        onCompanyClick={mockOnCompanyClick}
      />
    )

    const companyButton = screen.getByText('Mi Empresa')
    expect(companyButton.className).toContain('text-sky-600')
    expect(companyButton.className).toContain('hover:text-sky-700')
  })

  it('should handle null location name gracefully', () => {
    render(
      <DashboardBreadcrumb
        companyName="Mi Empresa"
        locationName={null}
        onCompanyClick={mockOnCompanyClick}
      />
    )

    // Should render company-level breadcrumb
    const dashboardText = screen.getByText('Dashboard')
    expect(dashboardText).toBeInTheDocument()
    expect(screen.queryByText('Mi Empresa')).not.toBeInTheDocument()
  })
})
