import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { PasswordInput } from '../PasswordInput'

describe('PasswordInput', () => {
  it('renders as password type by default', () => {
    const { container } = render(<PasswordInput />)
    const input = container.querySelector('input[type="password"]')
    expect(input).toBeInTheDocument()
  })

  it('renders with label', () => {
    render(<PasswordInput label="Password" />)
    expect(screen.getByLabelText('Password')).toBeInTheDocument()
  })

  it('shows toggle password visibility button', () => {
    render(<PasswordInput />)
    const toggleButton = screen.getByRole('button', { name: /show password/i })
    expect(toggleButton).toBeInTheDocument()
  })

  it('toggles password visibility on button click', async () => {
    const user = userEvent.setup()
    const { container } = render(<PasswordInput />)

    const input = container.querySelector('input') as HTMLInputElement
    const toggleButton = screen.getByRole('button', { name: /show password/i })

    // Initially hidden
    expect(input).toHaveAttribute('type', 'password')

    // Click to show
    await user.click(toggleButton)
    expect(input).toHaveAttribute('type', 'text')
    expect(screen.getByRole('button', { name: /hide password/i })).toBeInTheDocument()

    // Click to hide again
    await user.click(toggleButton)
    expect(input).toHaveAttribute('type', 'password')
  })

  it('displays error message', () => {
    render(<PasswordInput error="Password is required" />)
    expect(screen.getByText('Password is required')).toBeInTheDocument()
  })

  it('does not show strength indicator by default', () => {
    render(<PasswordInput value="password123" />)
    expect(screen.queryByText(/password strength/i)).not.toBeInTheDocument()
  })

  it('shows strength indicator when enabled and value exists', () => {
    render(<PasswordInput value="password" showStrengthIndicator />)
    expect(screen.getByText(/password strength/i)).toBeInTheDocument()
  })

  it('does not show strength indicator when value is empty', () => {
    render(<PasswordInput value="" showStrengthIndicator />)
    expect(screen.queryByText(/password strength/i)).not.toBeInTheDocument()
  })

  it('shows weak strength for simple password', () => {
    render(<PasswordInput value="pass" showStrengthIndicator />)
    expect(screen.getByText('Weak')).toBeInTheDocument()
  })

  it('shows medium strength for moderate password', () => {
    render(<PasswordInput value="Password1" showStrengthIndicator />)
    expect(screen.getByText('Medium')).toBeInTheDocument()
  })

  it('shows strong strength for complex password', () => {
    render(<PasswordInput value="Password123!" showStrengthIndicator />)
    expect(screen.getByText('Strong')).toBeInTheDocument()
  })

  it('renders strength indicator bars', () => {
    const { container } = render(<PasswordInput value="pass" showStrengthIndicator />)
    const bars = container.querySelectorAll('.h-1.flex-1.rounded')
    expect(bars).toHaveLength(3) // Three strength bars
  })

  it('applies correct color classes to strength bars for weak password', () => {
    const { container } = render(<PasswordInput value="weak" showStrengthIndicator />)
    const bars = container.querySelectorAll('.h-1.flex-1.rounded')

    expect(bars[0]).toHaveClass('bg-red-500') // First bar red
    expect(bars[1]).toHaveClass('bg-gray-200') // Second bar gray
    expect(bars[2]).toHaveClass('bg-gray-200') // Third bar gray
  })

  it('applies correct color classes to strength bars for medium password', () => {
    const { container } = render(<PasswordInput value="Password1" showStrengthIndicator />)
    const bars = container.querySelectorAll('.h-1.flex-1.rounded')

    expect(bars[0]).toHaveClass('bg-red-500') // First bar red (shows progression)
    expect(bars[1]).toHaveClass('bg-yellow-500') // Second bar yellow
    expect(bars[2]).toHaveClass('bg-gray-200') // Third bar gray
  })

  it('applies correct color classes to strength bars for strong password', () => {
    const { container } = render(<PasswordInput value="StrongPass123!" showStrengthIndicator />)
    const bars = container.querySelectorAll('.h-1.flex-1.rounded')

    expect(bars[0]).toHaveClass('bg-red-500') // First bar red
    expect(bars[1]).toHaveClass('bg-yellow-500') // Second bar yellow
    expect(bars[2]).toHaveClass('bg-green-500') // Third bar green
  })

  it('toggle button has tabIndex -1', () => {
    render(<PasswordInput />)
    const toggleButton = screen.getByRole('button', { name: /show password/i })
    expect(toggleButton).toHaveAttribute('tabIndex', '-1')
  })

  it('forwards ref to input element', () => {
    const ref = { current: null as HTMLInputElement | null }
    render(<PasswordInput ref={ref} />)
    expect(ref.current).toBeInstanceOf(HTMLInputElement)
  })

  it('passes through native input attributes', () => {
    render(<PasswordInput placeholder="Enter password" required disabled />)
    const input = screen.getByPlaceholderText('Enter password')
    expect(input).toHaveAttribute('placeholder', 'Enter password')
    expect(input).toBeRequired()
    expect(input).toBeDisabled()
  })

  it('renders with provided value', () => {
    const { container } = render(<PasswordInput value="mypassword" onChange={() => {}} />)
    const input = container.querySelector('input') as HTMLInputElement
    expect(input.value).toBe('mypassword')
  })
})
