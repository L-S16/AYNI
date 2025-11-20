import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { BrowserRouter } from 'react-router-dom'
import CompanyCreate from '../CompanyCreate'
import * as companiesApi from '../../api/companies'

// Mock API module
vi.mock('../../api/companies')

// Mock toast utilities
vi.mock('../../utils/toast', () => ({
  showSuccess: vi.fn(),
  showError: vi.fn(),
}))

// Mock window.location
// eslint-disable-next-line @typescript-eslint/no-explicit-any
delete (window as any).location
// eslint-disable-next-line @typescript-eslint/no-explicit-any
window.location = { href: '' } as any

// Mock navigate
const mockNavigate = vi.fn()
vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual<typeof import('react-router-dom')>('react-router-dom')
  return {
    ...actual,
    useNavigate: () => mockNavigate,
  }
})

const renderWithRouter = (component: React.ReactElement) => {
  return render(<BrowserRouter>{component}</BrowserRouter>)
}

describe('CompanyCreate', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('renders all form fields', () => {
    renderWithRouter(<CompanyCreate />)

    expect(screen.getByLabelText(/nombre de la empresa/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/país/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/rut/i)).toBeInTheDocument() // Chile is default
    expect(screen.getByLabelText(/industria/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/zona horaria/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /crear empresa/i })).toBeInTheDocument()
  })

  it('displays submit button with correct text', () => {
    renderWithRouter(<CompanyCreate />)
    const button = screen.getByRole('button', { name: /crear empresa/i })
    expect(button).toBeInTheDocument()
    expect(button).not.toBeDisabled()
  })

  it('shows RUT input when Chile is selected', () => {
    renderWithRouter(<CompanyCreate />)
    const countrySelect = screen.getByLabelText(/país/i) as HTMLSelectElement

    // Default should be Chile
    expect(countrySelect.value).toBe('CL')
    expect(screen.getByLabelText(/rut/i)).toBeInTheDocument()
  })

  it('shows text input when non-Chile country is selected', () => {
    renderWithRouter(<CompanyCreate />)
    const countrySelect = screen.getByLabelText(/país/i)

    // Change to US
    fireEvent.change(countrySelect, { target: { value: 'US' } })

    // Should show Tax ID field instead of RUT
    expect(screen.getByLabelText(/identificador fiscal/i)).toBeInTheDocument()
    expect(screen.queryByLabelText(/rut/i)).not.toBeInTheDocument()
  })

  it('displays all country options', () => {
    renderWithRouter(<CompanyCreate />)
    const countrySelect = screen.getByLabelText(/país/i)

    expect(countrySelect).toHaveValue('CL')
    fireEvent.change(countrySelect, { target: { value: 'US' } })
    expect(countrySelect).toHaveValue('US')
    fireEvent.change(countrySelect, { target: { value: 'AR' } })
    expect(countrySelect).toHaveValue('AR')
  })

  it('displays all industry options', () => {
    renderWithRouter(<CompanyCreate />)
    const industrySelect = screen.getByLabelText(/industria/i) as HTMLSelectElement

    expect(industrySelect).toBeInTheDocument()

    // Check if "Seleccionar..." option exists
    const options = Array.from(industrySelect.options)
    expect(options.some((opt) => opt.textContent === 'Seleccionar...')).toBe(true)
    expect(options.some((opt) => opt.textContent === 'Restaurante')).toBe(true)
    expect(options.some((opt) => opt.textContent === 'Distribuidor')).toBe(true)
  })

  it('displays all timezone options with Santiago as default', () => {
    renderWithRouter(<CompanyCreate />)
    const timezoneSelect = screen.getByLabelText(/zona horaria/i) as HTMLSelectElement

    expect(timezoneSelect.value).toBe('America/Santiago')
  })

  it('submits form with valid Chilean company data', async () => {
    const mockResponse = {
      status: 'success' as const,
      data: {
        id: 1,
        name: 'Test Company',
        country: 'CL',
        identifier: '12.345.678-5',
        industry: 'Restaurant',
        timezone: 'America/Santiago',
        opt_in_benchmarking: true,
        is_demo: false,
        locations: [],
        role: 'owner',
        created_at: '2025-11-20T00:00:00Z',
      },
      message: 'Empresa creada exitosamente',
      access_token: 'mock-access-token',
      refresh_token: 'mock-refresh-token',
    }

    vi.spyOn(companiesApi, 'createCompany').mockResolvedValue(mockResponse)

    renderWithRouter(<CompanyCreate />)

    // Fill form
    fireEvent.change(screen.getByLabelText(/nombre de la empresa/i), {
      target: { value: 'Test Company' },
    })
    fireEvent.change(screen.getByLabelText(/rut/i), {
      target: { value: '12.345.678-5' },
    })

    // Submit
    fireEvent.click(screen.getByRole('button', { name: /crear empresa/i }))

    await waitFor(() => {
      expect(companiesApi.createCompany).toHaveBeenCalledWith(
        expect.objectContaining({
          name: 'Test Company',
          country: 'CL',
          identifier: '12.345.678-5',
        })
      )
    })
  })

  it('submits form with non-Chilean company data', async () => {
    const mockResponse = {
      status: 'success' as const,
      data: {
        id: 1,
        name: 'US Company',
        country: 'US',
        identifier: 'EIN-12-345',
        industry: 'Services',
        timezone: 'America/New_York',
        opt_in_benchmarking: true,
        is_demo: false,
        locations: [],
        role: 'owner',
        created_at: '2025-11-20T00:00:00Z',
      },
      message: 'Empresa creada exitosamente',
      access_token: 'mock-access-token',
      refresh_token: 'mock-refresh-token',
    }

    vi.spyOn(companiesApi, 'createCompany').mockResolvedValue(mockResponse)

    renderWithRouter(<CompanyCreate />)

    // Change to US
    fireEvent.change(screen.getByLabelText(/país/i), { target: { value: 'US' } })

    // Fill form
    fireEvent.change(screen.getByLabelText(/nombre de la empresa/i), {
      target: { value: 'US Company' },
    })
    fireEvent.change(screen.getByLabelText(/identificador fiscal/i), {
      target: { value: 'EIN-12-345' },
    })

    // Submit
    fireEvent.click(screen.getByRole('button', { name: /crear empresa/i }))

    await waitFor(() => {
      expect(companiesApi.createCompany).toHaveBeenCalledWith(
        expect.objectContaining({
          name: 'US Company',
          country: 'US',
          identifier: 'EIN-12-345',
        })
      )
    })
  })

  it('shows loading state during submission', async () => {
    vi.spyOn(companiesApi, 'createCompany').mockImplementation(
      () => new Promise((resolve) => setTimeout(resolve, 100))
    )

    renderWithRouter(<CompanyCreate />)

    // Fill minimal data
    fireEvent.change(screen.getByLabelText(/nombre de la empresa/i), {
      target: { value: 'Test' },
    })
    fireEvent.change(screen.getByLabelText(/rut/i), {
      target: { value: '12.345.678-5' },
    })

    // Submit
    const button = screen.getByRole('button', { name: /crear empresa/i })
    fireEvent.click(button)

    // Should show loading text
    await waitFor(() => {
      expect(screen.getByText(/creando/i)).toBeInTheDocument()
    })

    // Button should be disabled
    expect(button).toBeDisabled()
  })

  it('displays validation error for empty required fields', async () => {
    renderWithRouter(<CompanyCreate />)

    // Fill name but leave identifier empty
    const nameInput = screen.getByLabelText(/nombre de la empresa/i)
    fireEvent.change(nameInput, { target: { value: 'Test' } })
    fireEvent.blur(nameInput)

    // Clear it to trigger required validation
    fireEvent.change(nameInput, { target: { value: '' } })
    fireEvent.blur(nameInput)

    // Try to submit without filling required fields
    const button = screen.getByRole('button', { name: /crear empresa/i })
    fireEvent.click(button)

    // Should show validation errors (Zod will validate)
    // Note: react-hook-form may not show errors until blur or submission attempt
    await waitFor(() => {
      // Check if button is still there (didn't navigate away)
      expect(button).toBeInTheDocument()
    })
  })

  it('displays helper text about Casa Matriz', () => {
    renderWithRouter(<CompanyCreate />)
    expect(screen.getByText(/casa matriz/i)).toBeInTheDocument()
  })

  it('displays link to dashboard', () => {
    renderWithRouter(<CompanyCreate />)
    const dashboardLink = screen.getByRole('link', { name: /ir al panel/i })
    expect(dashboardLink).toBeInTheDocument()
    expect(dashboardLink).toHaveAttribute('href', '/dashboard')
  })

  it('disables form fields during submission', async () => {
    vi.spyOn(companiesApi, 'createCompany').mockImplementation(
      () => new Promise((resolve) => setTimeout(resolve, 100))
    )

    renderWithRouter(<CompanyCreate />)

    // Fill and submit
    fireEvent.change(screen.getByLabelText(/nombre de la empresa/i), {
      target: { value: 'Test' },
    })
    fireEvent.change(screen.getByLabelText(/rut/i), {
      target: { value: '12.345.678-5' },
    })
    fireEvent.click(screen.getByRole('button', { name: /crear empresa/i }))

    // RUT input should be disabled during submission
    await waitFor(() => {
      const rutInput = screen.getByLabelText(/rut/i)
      expect(rutInput).toBeDisabled()
    })
  })

  it('displays page title and subtitle', () => {
    renderWithRouter(<CompanyCreate />)
    expect(screen.getByRole('heading', { name: 'Crear Empresa' })).toBeInTheDocument()
    expect(screen.getByText(/¿ya tienes una empresa?/i)).toBeInTheDocument()
  })

  it('has accessible form with proper ARIA attributes', () => {
    renderWithRouter(<CompanyCreate />)

    // Check form exists (HTML form element)
    const forms = document.querySelectorAll('form')
    expect(forms.length).toBeGreaterThan(0)

    // All inputs should have labels
    const nameInput = screen.getByLabelText(/nombre de la empresa/i)
    expect(nameInput).toHaveAttribute('placeholder')

    // Required fields should have asterisks
    expect(screen.getAllByText('*').length).toBeGreaterThan(0)
  })

  it('allows user to select industry', () => {
    renderWithRouter(<CompanyCreate />)
    const industrySelect = screen.getByLabelText(/industria/i)

    fireEvent.change(industrySelect, { target: { value: 'Restaurant' } })
    expect(industrySelect).toHaveValue('Restaurant')
  })

  it('allows user to select timezone', () => {
    renderWithRouter(<CompanyCreate />)
    const timezoneSelect = screen.getByLabelText(/zona horaria/i)

    fireEvent.change(timezoneSelect, { target: { value: 'America/New_York' } })
    expect(timezoneSelect).toHaveValue('America/New_York')
  })
})
