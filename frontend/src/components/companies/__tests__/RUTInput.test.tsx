import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { RUTInput } from '../RUTInput'

describe('RUTInput', () => {
  it('renders with label and required asterisk', () => {
    render(<RUTInput value="" onChange={() => {}} />)
    expect(screen.getByLabelText(/RUT/i)).toBeInTheDocument()
    expect(screen.getByText('*')).toHaveClass('text-red-500')
  })

  it('displays placeholder text', () => {
    render(<RUTInput value="" onChange={() => {}} />)
    expect(screen.getByPlaceholderText('12.345.678-5')).toBeInTheDocument()
  })

  it('calls onChange when user types', () => {
    const handleChange = vi.fn()
    render(<RUTInput value="" onChange={handleChange} />)

    const input = screen.getByRole('textbox')
    fireEvent.change(input, { target: { value: '12345678' } })

    expect(handleChange).toHaveBeenCalled()
  })

  it('auto-formats RUT as user types', () => {
    const handleChange = vi.fn()
    render(<RUTInput value="" onChange={handleChange} />)

    const input = screen.getByRole('textbox')
    fireEvent.change(input, { target: { value: '123456785' } })

    // Should format to XX.XXX.XXX-X pattern
    expect(handleChange).toHaveBeenCalledWith(expect.stringMatching(/\d+\.\d+\.\d+-\d/))
  })

  it('strips non-numeric characters except K', () => {
    const handleChange = vi.fn()
    render(<RUTInput value="" onChange={handleChange} />)

    const input = screen.getByRole('textbox')
    fireEvent.change(input, { target: { value: 'abc123xyz' } })

    // Should only keep numbers and format if length >= 2
    // 3 digits will format to XX-X pattern
    expect(handleChange).toHaveBeenCalledWith(expect.stringMatching(/^[0-9-]+$/))
  })

  it('allows K as check digit', () => {
    const handleChange = vi.fn()
    render(<RUTInput value="" onChange={handleChange} />)

    const input = screen.getByRole('textbox')
    fireEvent.change(input, { target: { value: '11111111K' } })

    // Should format with K
    expect(handleChange).toHaveBeenCalledWith(expect.stringContaining('K'))
  })

  it('displays error message when provided', () => {
    render(<RUTInput value="" onChange={() => {}} error="RUT inválido" />)
    expect(screen.getByText('RUT inválido')).toBeInTheDocument()
  })

  it('applies error styles when error is present', () => {
    render(<RUTInput value="" onChange={() => {}} error="Error" />)
    const input = screen.getByRole('textbox')
    expect(input).toHaveClass('border-red-300')
  })

  it('sets aria-invalid when error is present', () => {
    render(<RUTInput value="" onChange={() => {}} error="Error" />)
    const input = screen.getByRole('textbox')
    expect(input).toHaveAttribute('aria-invalid', 'true')
  })

  it('shows green checkmark for valid RUT after blur', () => {
    const { container } = render(
      <RUTInput value="12.345.678-5" onChange={() => {}} />
    )

    const input = screen.getByRole('textbox')
    fireEvent.blur(input)

    // Green checkmark should appear
    const checkmark = container.querySelector('.text-green-500')
    expect(checkmark).toBeInTheDocument()
  })

  it('applies green border for valid RUT', () => {
    render(<RUTInput value="12.345.678-5" onChange={() => {}} />)

    const input = screen.getByRole('textbox')
    fireEvent.blur(input)

    expect(input).toHaveClass('border-green-300')
  })

  it('calls onBlur callback when provided', () => {
    const handleBlur = vi.fn()
    render(<RUTInput value="12.345.678-5" onChange={() => {}} onBlur={handleBlur} />)

    const input = screen.getByRole('textbox')
    fireEvent.blur(input)

    expect(handleBlur).toHaveBeenCalled()
  })

  it('disables input when disabled prop is true', () => {
    render(<RUTInput value="" onChange={() => {}} disabled />)
    const input = screen.getByRole('textbox')
    expect(input).toBeDisabled()
  })

  it('applies disabled styles when disabled', () => {
    render(<RUTInput value="" onChange={() => {}} disabled />)
    const input = screen.getByRole('textbox')
    expect(input).toHaveClass('disabled:bg-gray-100', 'disabled:cursor-not-allowed')
  })

  it('has minimum touch target size (48px)', () => {
    render(<RUTInput value="" onChange={() => {}} />)
    const input = screen.getByRole('textbox')
    expect(input).toHaveClass('min-h-[48px]')
  })

  it('has aria-describedby linking to error message', () => {
    render(<RUTInput value="" onChange={() => {}} error="Error message" />)
    const input = screen.getByRole('textbox')
    const errorElement = screen.getByText('Error message')

    expect(input).toHaveAttribute('aria-describedby')
    const ariaDescribedBy = input.getAttribute('aria-describedby')
    expect(errorElement).toHaveAttribute('id', ariaDescribedBy)
  })

  it('error message has role alert', () => {
    render(<RUTInput value="" onChange={() => {}} error="Error" />)
    const error = screen.getByRole('alert')
    expect(error).toHaveTextContent('Error')
  })

  it('resets validation state when user starts typing again', () => {
    render(<RUTInput value="12.345.678-5" onChange={() => {}} />)

    const input = screen.getByRole('textbox')

    // Blur to trigger validation (should show green checkmark)
    fireEvent.blur(input)
    expect(input).toHaveClass('border-green-300')

    // Start typing again (should reset validation)
    fireEvent.change(input, { target: { value: '12345678' } })

    // Border should no longer be green (back to normal state)
    expect(input).not.toHaveClass('border-green-300')
  })

  it('does not show checkmark when error is present', () => {
    const { container } = render(
      <RUTInput value="12.345.678-5" onChange={() => {}} error="Some error" />
    )

    const input = screen.getByRole('textbox')
    fireEvent.blur(input)

    // Checkmark should not appear when there's an error
    const checkmark = container.querySelector('.text-green-500')
    expect(checkmark).not.toBeInTheDocument()
  })
})
