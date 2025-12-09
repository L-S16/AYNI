/**
 * DashboardBreadcrumb Component Tests
 * Story 3.6: Multi-Location Dashboard View Toggle (Task 9 - AC#2, AC#5)
 * Story 5.2: Annual Dashboard Frontend UI (extended tests for year/month views)
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { DashboardBreadcrumb } from '../DashboardBreadcrumb'

describe('DashboardBreadcrumb', () => {
  const mockOnCompanyClick = vi.fn()
  const mockOnYearClick = vi.fn()

  beforeEach(() => {
    mockOnCompanyClick.mockClear()
    mockOnYearClick.mockClear()
  })

  // ==========================================================================
  // Story 3.6: Company/Location View Tests
  // ==========================================================================

  it('should render company-level breadcrumb when no location selected (AC#5)', () => {
    render(
      <DashboardBreadcrumb
        companyName="Mi Empresa"
        view="company"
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
        view="location"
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
        view="location"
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
        view="location"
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
        view="location"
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
        view="location"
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
        view="company"
        onCompanyClick={mockOnCompanyClick}
      />
    )

    // Should render company-level breadcrumb
    const dashboardText = screen.getByText('Dashboard')
    expect(dashboardText).toBeInTheDocument()
    expect(screen.queryByText('Mi Empresa')).not.toBeInTheDocument()
  })

  // ==========================================================================
  // Story 5.2: Annual/Monthly View Tests
  // ==========================================================================

  it('should render annual view breadcrumb with year', () => {
    render(
      <DashboardBreadcrumb
        companyName="Mi Empresa"
        year={2024}
        view="annual"
        onCompanyClick={mockOnCompanyClick}
      />
    )

    // Should show: Dashboard > 2024
    expect(screen.getByText('Dashboard')).toBeInTheDocument()
    expect(screen.getByText('2024')).toBeInTheDocument()
  })

  it('should render monthly view breadcrumb with year and month', () => {
    render(
      <DashboardBreadcrumb
        companyName="Mi Empresa"
        year={2024}
        monthName="Enero"
        view="monthly"
        onCompanyClick={mockOnCompanyClick}
        onYearClick={mockOnYearClick}
      />
    )

    // Should show: Dashboard > 2024 > Enero
    expect(screen.getByText('Dashboard')).toBeInTheDocument()
    expect(screen.getByText('2024')).toBeInTheDocument()
    expect(screen.getByText('Enero')).toBeInTheDocument()
  })

  it('should make year clickable in monthly view', () => {
    render(
      <DashboardBreadcrumb
        companyName="Mi Empresa"
        year={2024}
        monthName="Enero"
        view="monthly"
        onCompanyClick={mockOnCompanyClick}
        onYearClick={mockOnYearClick}
      />
    )

    // Year should be a button
    const yearButton = screen.getByText('2024')
    expect(yearButton.tagName).toBe('BUTTON')

    fireEvent.click(yearButton)
    expect(mockOnYearClick).toHaveBeenCalledTimes(1)
  })

  it('should NOT make year clickable in annual view (current page)', () => {
    render(
      <DashboardBreadcrumb
        companyName="Mi Empresa"
        year={2024}
        view="annual"
        onCompanyClick={mockOnCompanyClick}
      />
    )

    // Year should be a span, not a button (current page)
    const yearElement = screen.getByText('2024')
    expect(yearElement.tagName).toBe('SPAN')
  })

  it('should NOT make month name clickable (current page)', () => {
    render(
      <DashboardBreadcrumb
        companyName="Mi Empresa"
        year={2024}
        monthName="Marzo"
        view="monthly"
        onCompanyClick={mockOnCompanyClick}
        onYearClick={mockOnYearClick}
      />
    )

    // Month should be a span, not a button
    const monthElement = screen.getByText('Marzo')
    expect(monthElement.tagName).toBe('SPAN')
  })

  // ==========================================================================
  // Story 5.6: Enhanced Navigation Tests (AC#3, AC#8)
  // ==========================================================================

  it('should show location filter indicator in annual view with location', () => {
    render(
      <DashboardBreadcrumb
        companyName="Mi Empresa"
        year={2024}
        locationName="Sucursal Centro"
        view="annual"
        onCompanyClick={mockOnCompanyClick}
      />
    )

    // Should show location as a filter indicator, not as a path segment
    expect(screen.getByText('2024')).toBeInTheDocument()
    expect(screen.getByText('Sucursal Centro')).toBeInTheDocument()
  })

  it('should show location filter indicator in monthly view with location', () => {
    const mockOnYearClick = vi.fn()
    render(
      <DashboardBreadcrumb
        companyName="Mi Empresa"
        year={2024}
        monthName="Diciembre"
        locationName="Sucursal Norte"
        view="monthly"
        onCompanyClick={mockOnCompanyClick}
        onYearClick={mockOnYearClick}
      />
    )

    // Should show full path + location indicator
    expect(screen.getByText('Dashboard')).toBeInTheDocument()
    expect(screen.getByText('2024')).toBeInTheDocument()
    expect(screen.getByText('Diciembre')).toBeInTheDocument()
    expect(screen.getByText('Sucursal Norte')).toBeInTheDocument()
  })

  it('should make Dashboard clickable from monthly view (AC#3)', () => {
    const mockOnYearClick = vi.fn()
    render(
      <DashboardBreadcrumb
        companyName="Mi Empresa"
        year={2024}
        monthName="Enero"
        view="monthly"
        onCompanyClick={mockOnCompanyClick}
        onYearClick={mockOnYearClick}
      />
    )

    const dashboardButton = screen.getByText('Dashboard')
    expect(dashboardButton.tagName).toBe('BUTTON')

    fireEvent.click(dashboardButton)
    expect(mockOnCompanyClick).toHaveBeenCalledTimes(1)
  })

  it('should have accessible aria-current on current page segment', () => {
    render(
      <DashboardBreadcrumb
        companyName="Mi Empresa"
        year={2024}
        view="annual"
        onCompanyClick={mockOnCompanyClick}
      />
    )

    const yearElement = screen.getByText('2024')
    expect(yearElement).toHaveAttribute('aria-current', 'page')
  })

  it('should have focus indicators on clickable elements', () => {
    const mockOnYearClick = vi.fn()
    render(
      <DashboardBreadcrumb
        companyName="Mi Empresa"
        year={2024}
        monthName="Enero"
        view="monthly"
        onCompanyClick={mockOnCompanyClick}
        onYearClick={mockOnYearClick}
      />
    )

    const buttons = screen.getAllByRole('button')
    buttons.forEach(button => {
      expect(button.className).toContain('focus:ring-2')
    })
  })
})
