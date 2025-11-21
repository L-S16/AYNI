/**
 * DemoBanner Component Tests (Story 3.2 - Task 12)
 */

import { describe, it, expect, beforeEach, afterEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { BrowserRouter } from 'react-router-dom'
import { DemoBanner } from '../DemoBanner'

// Helper to render with router
function renderWithRouter(component: React.ReactElement) {
  return render(<BrowserRouter>{component}</BrowserRouter>)
}

describe('DemoBanner', () => {
  const defaultProps = {
    companyId: 123,
    companyName: 'Demo - Restaurant',
  }

  beforeEach(() => {
    // Clear sessionStorage before each test
    sessionStorage.clear()
  })

  afterEach(() => {
    sessionStorage.clear()
  })

  it('renders banner with company name and link', () => {
    renderWithRouter(<DemoBanner {...defaultProps} />)

    // Check message text
    expect(
      screen.getByText(/Estás usando datos de demostración/)
    ).toBeInTheDocument()
    expect(screen.getByText(/Demo - Restaurant/)).toBeInTheDocument()

    // Check "Create real company" link
    const link = screen.getByText('Crea tu empresa real →')
    expect(link).toBeInTheDocument()
    expect(link.closest('a')).toHaveAttribute('href', '/company/create')
  })

  it('has proper accessibility attributes', () => {
    renderWithRouter(<DemoBanner {...defaultProps} />)

    const banner = screen.getByRole('banner')
    expect(banner).toHaveAttribute('aria-label', 'Demo company notification')

    const dismissButton = screen.getByLabelText('Cerrar banner')
    expect(dismissButton).toBeInTheDocument()
  })

  it('dismisses banner and stores state in sessionStorage', () => {
    renderWithRouter(<DemoBanner {...defaultProps} />)

    // Banner is visible initially
    expect(screen.getByRole('banner')).toBeInTheDocument()

    // Click dismiss button
    const dismissButton = screen.getByLabelText('Cerrar banner')
    fireEvent.click(dismissButton)

    // Banner should be gone
    expect(screen.queryByRole('banner')).not.toBeInTheDocument()

    // Check sessionStorage
    const dismissedKey = `demoBannerDismissed_${defaultProps.companyId}`
    expect(sessionStorage.getItem(dismissedKey)).toBe('true')
  })

  it('respects sessionStorage dismissal on mount', () => {
    // Pre-dismiss in sessionStorage
    const dismissedKey = `demoBannerDismissed_${defaultProps.companyId}`
    sessionStorage.setItem(dismissedKey, 'true')

    renderWithRouter(<DemoBanner {...defaultProps} />)

    // Banner should not be visible
    expect(screen.queryByRole('banner')).not.toBeInTheDocument()
  })

  it('shows different text on mobile (responsive)', () => {
    renderWithRouter(<DemoBanner {...defaultProps} />)

    // Desktop text (hidden on mobile)
    const desktopText = screen.getByText(/Estás usando datos de demostración/)
    expect(desktopText).toHaveClass('hidden')
    expect(desktopText).toHaveClass('sm:inline')

    // Mobile text
    const mobileText = screen.getByText('Empresa demo.')
    expect(mobileText).toHaveClass('sm:hidden')
  })

  it('uses different company ID for separate dismissal states', () => {
    renderWithRouter(<DemoBanner {...defaultProps} />)

    // Dismiss first company
    const dismissButton = screen.getByLabelText('Cerrar banner')
    fireEvent.click(dismissButton)

    // Clean up and render different company - should show banner
    const { container } = renderWithRouter(
      <DemoBanner companyId={456} companyName="Demo - Distributor" />
    )

    // Banner should be visible for different company
    expect(container.querySelector('[role="banner"]')).toBeInTheDocument()
  })
})
