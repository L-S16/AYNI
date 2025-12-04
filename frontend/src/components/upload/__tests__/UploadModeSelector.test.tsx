/**
 * UploadModeSelector Component Tests
 * Story 4.1 - Task 6.3 (H3 Fix)
 * Tests mode selector (Replace/Append) functionality
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { UploadModeSelector } from '../UploadModeSelector'

describe('UploadModeSelector', () => {
  const mockOnChange = vi.fn()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  describe('Mode Options Display (AC#3)', () => {
    it('should render "Replace" option', () => {
      render(<UploadModeSelector mode="replace" onChange={mockOnChange} />)

      expect(screen.getByText(/Reemplazar|Replace/i)).toBeInTheDocument()
    })

    it('should render "Append" option', () => {
      render(<UploadModeSelector mode="append" onChange={mockOnChange} />)

      expect(screen.getByText(/Agregar|Append/i)).toBeInTheDocument()
    })

    it('should show descriptions for both modes', () => {
      render(<UploadModeSelector mode="replace" onChange={mockOnChange} />)

      // Replace description
      expect(
        screen.getByText(/borrar datos existentes|overwrite existing/i)
      ).toBeInTheDocument()

      // Append description
      expect(screen.getByText(/agregar a los datos|add to existing/i)).toBeInTheDocument()
    })
  })

  describe('Mode Selection (AC#3)', () => {
    it('should highlight "replace" mode when selected', () => {
      const { container } = render(
        <UploadModeSelector mode="replace" onChange={mockOnChange} />
      )

      const replaceButton = container.querySelector('[data-mode="replace"]')
      expect(replaceButton).toHaveClass('border-sky-600')
    })

    it('should highlight "append" mode when selected', () => {
      const { container } = render(
        <UploadModeSelector mode="append" onChange={mockOnChange} />
      )

      const appendButton = container.querySelector('[data-mode="append"]')
      expect(appendButton).toHaveClass('border-sky-600')
    })

    it('should call onChange with "replace" when Replace is clicked', () => {
      const { container } = render(
        <UploadModeSelector mode="append" onChange={mockOnChange} />
      )

      const replaceButton = container.querySelector('[data-mode="replace"]')
      fireEvent.click(replaceButton!)

      expect(mockOnChange).toHaveBeenCalledWith('replace')
    })

    it('should call onChange with "append" when Append is clicked', () => {
      const { container } = render(
        <UploadModeSelector mode="replace" onChange={mockOnChange} />
      )

      const appendButton = container.querySelector('[data-mode="append"]')
      fireEvent.click(appendButton!)

      expect(mockOnChange).toHaveBeenCalledWith('append')
    })
  })

  describe('Visual Feedback', () => {
    it('should show different styles for selected vs unselected modes', () => {
      const { container } = render(
        <UploadModeSelector mode="replace" onChange={mockOnChange} />
      )

      const replaceButton = container.querySelector('[data-mode="replace"]')
      const appendButton = container.querySelector('[data-mode="append"]')

      // Selected (replace) should have sky-600 border
      expect(replaceButton).toHaveClass('border-sky-600')

      // Unselected (append) should have gray border
      expect(appendButton).toHaveClass('border-gray-300')
    })
  })

  describe('Accessibility', () => {
    it('should have proper role attributes for buttons', () => {
      render(<UploadModeSelector mode="replace" onChange={mockOnChange} />)

      const buttons = screen.getAllByRole('button')
      expect(buttons).toHaveLength(2)
    })

    it('should be keyboard navigable', () => {
      const { container } = render(
        <UploadModeSelector mode="replace" onChange={mockOnChange} />
      )

      const replaceButton = container.querySelector('[data-mode="replace"]')
      expect(replaceButton).toHaveAttribute('tabIndex', '0')
    })
  })
})
