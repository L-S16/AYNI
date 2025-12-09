/**
 * DemoBanner Component Tests
 * Story 5.7: Dashboard Empty States & Error Handling (Task 2)
 *
 * Tests for the DemoBanner component.
 * AC#2: Demo Dashboard Option
 */

import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { BrowserRouter } from 'react-router-dom'
import { DemoBanner, DemoBadge } from '../DemoBanner'

// Wrapper component for router context
function renderWithRouter(ui: React.ReactElement) {
  return render(<BrowserRouter>{ui}</BrowserRouter>)
}

describe('DemoBanner', () => {
  // AC#2: Demo Dashboard Option
  describe('AC#2: Demo Dashboard Option', () => {
    it('displays "Modo demostración" text', () => {
      renderWithRouter(<DemoBanner />)

      expect(screen.getByText(/modo demostración/i)).toBeInTheDocument()
    })

    it('displays demo badge', () => {
      renderWithRouter(<DemoBanner />)

      expect(screen.getByText('Demo')).toBeInTheDocument()
    })

    it('displays message about sample data', () => {
      renderWithRouter(<DemoBanner />)

      expect(
        screen.getByText(/estás viendo datos de ejemplo/i)
      ).toBeInTheDocument()
    })

    it('displays "Subir Datos" link to upload page', () => {
      renderWithRouter(<DemoBanner />)

      const uploadLink = screen.getByRole('link', { name: /subir mis datos de ventas/i })
      expect(uploadLink).toBeInTheDocument()
      expect(uploadLink).toHaveAttribute('href', '/upload')
    })

    it('displays "Salir Demo" button when onExitDemo provided', () => {
      const onExitDemo = vi.fn()
      renderWithRouter(<DemoBanner onExitDemo={onExitDemo} />)

      expect(
        screen.getByRole('button', { name: /salir del modo demostración/i })
      ).toBeInTheDocument()
    })

    it('calls onExitDemo when exit button clicked', () => {
      const onExitDemo = vi.fn()
      renderWithRouter(<DemoBanner onExitDemo={onExitDemo} />)

      fireEvent.click(screen.getByRole('button', { name: /salir del modo demostración/i }))
      expect(onExitDemo).toHaveBeenCalledTimes(1)
    })

    it('does not show exit button when onExitDemo not provided', () => {
      renderWithRouter(<DemoBanner />)

      expect(
        screen.queryByRole('button', { name: /salir del modo demostración/i })
      ).not.toBeInTheDocument()
    })
  })

  // AC#10: Accessibility
  describe('AC#10: Accessibility', () => {
    it('has status role', () => {
      renderWithRouter(<DemoBanner />)

      expect(screen.getByRole('status')).toBeInTheDocument()
    })

    it('has aria-live polite', () => {
      renderWithRouter(<DemoBanner />)

      expect(screen.getByRole('status')).toHaveAttribute('aria-live', 'polite')
    })

    it('upload link has accessible label', () => {
      renderWithRouter(<DemoBanner />)

      expect(screen.getByLabelText(/subir mis datos de ventas/i)).toBeInTheDocument()
    })

    it('exit button has accessible label', () => {
      renderWithRouter(<DemoBanner onExitDemo={() => {}} />)

      expect(screen.getByLabelText(/salir del modo demostración/i)).toBeInTheDocument()
    })
  })

  // Styling
  describe('Styling', () => {
    it('applies custom className', () => {
      const { container } = renderWithRouter(<DemoBanner className="custom-class" />)

      expect(container.firstChild).toHaveClass('custom-class')
    })

    it('has amber warning styling', () => {
      const { container } = renderWithRouter(<DemoBanner />)

      expect(container.firstChild).toHaveClass('bg-amber-50', 'border-amber-200')
    })
  })
})

describe('DemoBadge', () => {
  it('displays "Demo" text', () => {
    render(<DemoBadge />)

    expect(screen.getByText('Demo')).toBeInTheDocument()
  })

  it('has tooltip with description', () => {
    const { container } = render(<DemoBadge />)

    expect(container.firstChild).toHaveAttribute('title', 'Modo demostración - Datos de ejemplo')
  })

  it('applies custom className', () => {
    const { container } = render(<DemoBadge className="custom-class" />)

    expect(container.firstChild).toHaveClass('custom-class')
  })

  it('has amber badge styling', () => {
    const { container } = render(<DemoBadge />)

    expect(container.firstChild).toHaveClass('bg-amber-100', 'text-amber-800')
  })
})
