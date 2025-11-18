import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { GoogleOAuthButton } from '../GoogleOAuthButton'

describe('GoogleOAuthButton', () => {
  it('renders with default text', () => {
    render(<GoogleOAuthButton />)
    expect(screen.getByText('Continue with Google')).toBeInTheDocument()
  })

  it('renders with custom children text', () => {
    render(<GoogleOAuthButton>Sign in with Google</GoogleOAuthButton>)
    expect(screen.getByText('Sign in with Google')).toBeInTheDocument()
  })

  it('renders Google logo SVG', () => {
    const { container } = render(<GoogleOAuthButton />)
    const svg = container.querySelector('svg[width="20"][height="20"]')
    expect(svg).toBeInTheDocument()
  })

  it('shows spinner when loading', () => {
    const { container } = render(<GoogleOAuthButton loading />)
    const spinner = container.querySelector('svg.animate-spin')
    expect(spinner).toBeInTheDocument()
  })

  it('hides Google logo when loading', () => {
    const { container } = render(<GoogleOAuthButton loading />)
    const googleLogo = container.querySelector('svg[width="20"][height="20"]')
    expect(googleLogo).not.toBeInTheDocument()
  })

  it('disables button when loading', () => {
    render(<GoogleOAuthButton loading />)
    const button = screen.getByRole('button')
    expect(button).toBeDisabled()
  })

  it('disables button when disabled prop is true', () => {
    render(<GoogleOAuthButton disabled />)
    const button = screen.getByRole('button')
    expect(button).toBeDisabled()
  })

  it('applies correct button type', () => {
    render(<GoogleOAuthButton />)
    const button = screen.getByRole('button')
    expect(button).toHaveAttribute('type', 'button')
  })

  it('has correct aria-label', () => {
    render(<GoogleOAuthButton />)
    const button = screen.getByRole('button')
    expect(button).toHaveAttribute('aria-label', 'Sign in with Google')
  })

  it('calls onClick handler when clicked', async () => {
    const handleClick = vi.fn()
    const user = userEvent.setup()
    render(<GoogleOAuthButton onClick={handleClick} />)

    await user.click(screen.getByRole('button'))
    expect(handleClick).toHaveBeenCalledTimes(1)
  })

  it('does not call onClick when disabled', async () => {
    const handleClick = vi.fn()
    const user = userEvent.setup()
    render(<GoogleOAuthButton disabled onClick={handleClick} />)

    await user.click(screen.getByRole('button'))
    expect(handleClick).not.toHaveBeenCalled()
  })

  it('does not call onClick when loading', async () => {
    const handleClick = vi.fn()
    const user = userEvent.setup()
    render(<GoogleOAuthButton loading onClick={handleClick} />)

    await user.click(screen.getByRole('button'))
    expect(handleClick).not.toHaveBeenCalled()
  })

  it('applies correct styling classes', () => {
    render(<GoogleOAuthButton />)
    const button = screen.getByRole('button')
    expect(button).toHaveClass(
      'w-full',
      'flex',
      'items-center',
      'justify-center',
      'gap-3',
      'px-4',
      'py-2',
      'border',
      'border-gray-300',
      'rounded-md',
      'shadow-sm',
      'bg-white',
      'hover:bg-gray-50'
    )
  })

  it('applies disabled styling classes', () => {
    render(<GoogleOAuthButton disabled />)
    const button = screen.getByRole('button')
    expect(button).toHaveClass('disabled:opacity-50', 'disabled:cursor-not-allowed')
  })

  it('applies focus ring styles', () => {
    render(<GoogleOAuthButton />)
    const button = screen.getByRole('button')
    expect(button).toHaveClass('focus:outline-none', 'focus:ring-2', 'focus:ring-offset-2', 'focus:ring-sky-500')
  })

  it('passes through additional button props', () => {
    render(<GoogleOAuthButton data-testid="google-btn" title="Google Sign In" />)
    const button = screen.getByRole('button')
    expect(button).toHaveAttribute('data-testid', 'google-btn')
    expect(button).toHaveAttribute('title', 'Google Sign In')
  })

  it('has proper text styling', () => {
    render(<GoogleOAuthButton />)
    const text = screen.getByText('Continue with Google')
    expect(text).toHaveClass('text-sm', 'font-medium', 'text-gray-700')
  })
})
