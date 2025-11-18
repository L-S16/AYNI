import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { AuthLayout } from '../AuthLayout'

describe('AuthLayout', () => {
  it('renders with title', () => {
    render(
      <AuthLayout title="Sign In">
        <div>Content</div>
      </AuthLayout>
    )
    expect(screen.getByText('Sign In')).toBeInTheDocument()
  })

  it('renders with subtitle', () => {
    render(
      <AuthLayout title="Sign In" subtitle="Welcome back">
        <div>Content</div>
      </AuthLayout>
    )
    expect(screen.getByText('Welcome back')).toBeInTheDocument()
  })

  it('does not render subtitle when not provided', () => {
    const { container } = render(
      <AuthLayout title="Sign In">
        <div>Content</div>
      </AuthLayout>
    )
    const subtitle = container.querySelector('p.text-sm.text-gray-600')
    expect(subtitle).not.toBeInTheDocument()
  })

  it('renders children content', () => {
    render(
      <AuthLayout title="Sign In">
        <div data-testid="child-content">Form content here</div>
      </AuthLayout>
    )
    expect(screen.getByTestId('child-content')).toBeInTheDocument()
    expect(screen.getByText('Form content here')).toBeInTheDocument()
  })

  it('renders Ayni branding logo', () => {
    render(
      <AuthLayout title="Sign In">
        <div>Content</div>
      </AuthLayout>
    )
    expect(screen.getByText('Ayni')).toBeInTheDocument()
  })

  it('applies correct branding color', () => {
    render(
      <AuthLayout title="Sign In">
        <div>Content</div>
      </AuthLayout>
    )
    const logo = screen.getByText('Ayni')
    expect(logo).toHaveClass('text-sky-500')
  })

  it('renders footer links', () => {
    render(
      <AuthLayout title="Sign In">
        <div>Content</div>
      </AuthLayout>
    )
    expect(screen.getByText('Privacy')).toBeInTheDocument()
    expect(screen.getByText('Terms')).toBeInTheDocument()
    expect(screen.getByText('Help')).toBeInTheDocument()
  })

  it('footer links have correct href', () => {
    const { container } = render(
      <AuthLayout title="Sign In">
        <div>Content</div>
      </AuthLayout>
    )
    const links = container.querySelectorAll('a')
    expect(links[0]).toHaveAttribute('href', '#')
    expect(links[1]).toHaveAttribute('href', '#')
    expect(links[2]).toHaveAttribute('href', '#')
  })

  it('applies responsive container classes', () => {
    const { container } = render(
      <AuthLayout title="Sign In">
        <div>Content</div>
      </AuthLayout>
    )
    const mainDiv = container.querySelector('.min-h-screen')
    expect(mainDiv).toHaveClass('flex', 'items-center', 'justify-center', 'bg-gray-50')
  })

  it('applies max width constraint', () => {
    const { container } = render(
      <AuthLayout title="Sign In">
        <div>Content</div>
      </AuthLayout>
    )
    const contentDiv = container.querySelector('.max-w-md')
    expect(contentDiv).toBeInTheDocument()
    expect(contentDiv).toHaveClass('w-full')
  })

  it('applies card styling to form container', () => {
    const { container } = render(
      <AuthLayout title="Sign In">
        <div>Content</div>
      </AuthLayout>
    )
    const formCard = container.querySelector('.bg-white.shadow')
    expect(formCard).toBeInTheDocument()
    expect(formCard).toHaveClass('py-8', 'px-4', 'sm:rounded-lg', 'sm:px-10')
  })

  it('title has correct styling', () => {
    render(
      <AuthLayout title="Sign In">
        <div>Content</div>
      </AuthLayout>
    )
    const title = screen.getByText('Sign In')
    expect(title).toHaveClass('text-center', 'text-3xl', 'font-extrabold', 'text-gray-900')
  })

  it('subtitle has correct styling', () => {
    render(
      <AuthLayout title="Sign In" subtitle="Welcome back">
        <div>Content</div>
      </AuthLayout>
    )
    const subtitle = screen.getByText('Welcome back')
    expect(subtitle).toHaveClass('mt-2', 'text-center', 'text-sm', 'text-gray-600')
  })

  it('logo has correct sizing', () => {
    render(
      <AuthLayout title="Sign In">
        <div>Content</div>
      </AuthLayout>
    )
    const logo = screen.getByText('Ayni')
    expect(logo).toHaveClass('text-4xl', 'font-bold')
  })
})
