import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { FormInput } from '../FormInput'

describe('FormInput', () => {
  it('renders with label', () => {
    render(<FormInput label="Email" />)
    expect(screen.getByLabelText('Email')).toBeInTheDocument()
  })

  it('renders without label', () => {
    render(<FormInput placeholder="Enter text" />)
    expect(screen.getByPlaceholderText('Enter text')).toBeInTheDocument()
  })

  it('shows required asterisk when required is true', () => {
    render(<FormInput label="Password" required />)
    const asterisk = screen.getByText('*')
    expect(asterisk).toBeInTheDocument()
    expect(asterisk).toHaveClass('text-red-500')
  })

  it('displays error message', () => {
    render(<FormInput label="Email" error="Invalid email" />)
    expect(screen.getByText('Invalid email')).toBeInTheDocument()
  })

  it('applies error styles when error is present', () => {
    render(<FormInput error="Error" />)
    const input = screen.getByRole('textbox')
    expect(input).toHaveClass('border-red-300', 'text-red-900')
  })

  it('sets aria-invalid when error is present', () => {
    render(<FormInput error="Error" />)
    const input = screen.getByRole('textbox')
    expect(input).toHaveAttribute('aria-invalid', 'true')
  })

  it('links error message with aria-describedby', () => {
    render(<FormInput id="test-input" error="Error message" />)
    const input = screen.getByRole('textbox')
    const errorElement = screen.getByText('Error message')

    expect(input).toHaveAttribute('aria-describedby')
    const ariaDescribedBy = input.getAttribute('aria-describedby')
    expect(errorElement).toHaveAttribute('id', ariaDescribedBy)
  })

  it('error message has role alert', () => {
    render(<FormInput error="Error" />)
    const error = screen.getByRole('alert')
    expect(error).toHaveTextContent('Error')
  })

  it('renders icon when provided', () => {
    const icon = <span data-testid="icon">📧</span>
    render(<FormInput icon={icon} />)
    expect(screen.getByTestId('icon')).toBeInTheDocument()
  })

  it('applies icon padding class when icon is provided', () => {
    const icon = <span>📧</span>
    render(<FormInput icon={icon} />)
    const input = screen.getByRole('textbox')
    expect(input).toHaveClass('pl-10')
  })

  it('generates unique id when not provided', () => {
    const { container } = render(<FormInput label="Test" />)
    const input = container.querySelector('input')
    expect(input).toHaveAttribute('id')
    expect(input?.id).toMatch(/^input-/)
  })

  it('uses provided id', () => {
    render(<FormInput id="custom-id" label="Test" />)
    expect(screen.getByLabelText('Test')).toHaveAttribute('id', 'custom-id')
  })

  it('applies custom className', () => {
    render(<FormInput className="custom-class" />)
    const input = screen.getByRole('textbox')
    expect(input).toHaveClass('custom-class')
  })

  it('forwards ref to input element', () => {
    const ref = { current: null as HTMLInputElement | null }
    render(<FormInput ref={ref} />)
    expect(ref.current).toBeInstanceOf(HTMLInputElement)
  })

  it('passes through native input attributes', () => {
    render(<FormInput type="email" placeholder="Enter email" disabled />)
    const input = screen.getByRole('textbox')
    expect(input).toHaveAttribute('type', 'email')
    expect(input).toHaveAttribute('placeholder', 'Enter email')
    expect(input).toBeDisabled()
  })

  it('applies disabled styles when disabled', () => {
    render(<FormInput disabled />)
    const input = screen.getByRole('textbox')
    expect(input).toHaveClass('disabled:bg-gray-100', 'disabled:cursor-not-allowed')
  })

  it('applies focus styles', () => {
    render(<FormInput />)
    const input = screen.getByRole('textbox')
    expect(input).toHaveClass('focus:outline-none', 'focus:ring-2', 'focus:ring-sky-500')
  })

  it('does not show aria-describedby when no error', () => {
    render(<FormInput />)
    const input = screen.getByRole('textbox')
    expect(input).not.toHaveAttribute('aria-describedby')
  })
})
