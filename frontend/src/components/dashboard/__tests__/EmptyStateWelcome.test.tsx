/**
 * EmptyStateWelcome Component Tests
 * Story 5.7: Dashboard Empty States & Error Handling (Task 12.1)
 *
 * Tests for the EmptyStateWelcome component.
 * AC#1: New User Empty State
 * AC#2: Demo Dashboard Option
 */

import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { BrowserRouter } from 'react-router-dom'
import { EmptyStateWelcome } from '../EmptyStateWelcome'

const renderWithRouter = (component: React.ReactElement) => {
  return render(<BrowserRouter>{component}</BrowserRouter>)
}

describe('EmptyStateWelcome', () => {
  // AC#1: New User Empty State
  describe('AC#1: New User Empty State', () => {
    it('renders welcome title in Spanish', () => {
      renderWithRouter(<EmptyStateWelcome />)

      expect(
        screen.getByText('¡Bienvenido a tu Dashboard!')
      ).toBeInTheDocument()
    })

    it('renders explanation text', () => {
      renderWithRouter(<EmptyStateWelcome />)

      expect(
        screen.getByText(/Aquí verás el rendimiento de tu negocio/i)
      ).toBeInTheDocument()
    })

    it('renders welcoming illustration (dashboard icon)', () => {
      const { container } = renderWithRouter(<EmptyStateWelcome />)

      // Check that SVG icon exists
      const svg = container.querySelector('svg')
      expect(svg).toBeInTheDocument()
    })

    it('renders primary CTA "Subir Datos" as Link when no callback', () => {
      renderWithRouter(<EmptyStateWelcome />)

      const uploadLink = screen.getByRole('link', { name: /subir datos/i })
      expect(uploadLink).toBeInTheDocument()
      expect(uploadLink).toHaveAttribute('href', '/upload')
    })

    it('renders primary CTA "Subir Datos" as button when callback provided', () => {
      const onUploadClick = vi.fn()
      renderWithRouter(<EmptyStateWelcome onUploadClick={onUploadClick} />)

      const uploadButton = screen.getByRole('button', { name: /subir datos/i })
      expect(uploadButton).toBeInTheDocument()

      fireEvent.click(uploadButton)
      expect(onUploadClick).toHaveBeenCalledTimes(1)
    })
  })

  // AC#2: Demo Dashboard Option
  describe('AC#2: Demo Dashboard Option', () => {
    it('renders secondary CTA "Ver Dashboard Demo" as Link when no callback', () => {
      renderWithRouter(<EmptyStateWelcome />)

      // Link accessible name comes from aria-label
      const demoLink = screen.getByRole('link', { name: /ver dashboard con datos de demostración/i })
      expect(demoLink).toBeInTheDocument()
      expect(demoLink).toHaveAttribute('href', '/dashboard?demo=true')
    })

    it('renders secondary CTA "Ver Dashboard Demo" as button when callback provided', () => {
      const onDemoClick = vi.fn()
      renderWithRouter(<EmptyStateWelcome onDemoClick={onDemoClick} />)

      // Button has aria-label for accessibility
      const demoButton = screen.getByRole('button', { name: /ver dashboard con datos de demostración/i })
      expect(demoButton).toBeInTheDocument()

      fireEvent.click(demoButton)
      expect(onDemoClick).toHaveBeenCalledTimes(1)
    })

    it('CTA buttons have accessible labels', () => {
      renderWithRouter(<EmptyStateWelcome />)

      const uploadCTA = screen.getByLabelText(/subir datos de ventas/i)
      const demoCTA = screen.getByLabelText(/ver dashboard con datos de demostración/i)

      expect(uploadCTA).toBeInTheDocument()
      expect(demoCTA).toBeInTheDocument()
    })
  })

  // AC#10: Accessibility
  describe('AC#10: Accessibility', () => {
    it('has proper ARIA role and label', () => {
      renderWithRouter(<EmptyStateWelcome />)

      const region = screen.getByRole('region')
      expect(region).toHaveAttribute('aria-labelledby', 'empty-state-title')
    })

    it('has aria-hidden on decorative icon', () => {
      const { container } = renderWithRouter(<EmptyStateWelcome />)

      const decorativeSvg = container.querySelector('svg.w-24')
      expect(decorativeSvg?.parentElement).toHaveAttribute('aria-hidden', 'true')
    })

    it('renders help link', () => {
      renderWithRouter(<EmptyStateWelcome />)

      const helpLink = screen.getByRole('link', { name: /guía de inicio rápido/i })
      expect(helpLink).toBeInTheDocument()
      expect(helpLink).toHaveAttribute('href', '/help')
    })
  })

  // Styling
  describe('Styling', () => {
    it('applies custom className', () => {
      const { container } = renderWithRouter(
        <EmptyStateWelcome className="custom-class" />
      )

      expect(container.firstChild).toHaveClass('custom-class')
    })

    it('has default styling classes', () => {
      const { container } = renderWithRouter(<EmptyStateWelcome />)

      expect(container.firstChild).toHaveClass(
        'bg-white',
        'rounded-lg',
        'shadow-lg'
      )
    })
  })
})
