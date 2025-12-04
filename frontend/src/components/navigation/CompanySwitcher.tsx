/**
 * Company Switcher Component
 *
 * Story 3.4: Company Switcher for Multi-Company Users
 * AC#1: Dropdown display with current company name + chevron
 * AC#2: Company list with role badges and location counts
 * AC#7: Single company case handling
 *
 * Auto-hide demo companies: When user has at least one real company,
 * demo companies are hidden from the dropdown to reduce clutter.
 */

import { ChevronDownIcon } from '@heroicons/react/20/solid'
import { CheckIcon } from '@heroicons/react/24/outline'
import { useEffect, useState, useMemo } from 'react'
import { useNavigate } from 'react-router-dom'
import { useCompanyStore, useSelectedCompany } from '../../store/companyStore'

const roleColors = {
  owner: 'bg-blue-100 text-blue-800',
  manager: 'bg-green-100 text-green-800',
  analyst: 'bg-yellow-100 text-yellow-800',
  viewer: 'bg-gray-100 text-gray-800',
}

export function CompanySwitcher() {
  const [isOpen, setIsOpen] = useState(false)
  const navigate = useNavigate()

  const {
    companies,
    selectedCompanyId,
    isLoading,
    error,
    loadCompanies,
    switchCompany,
  } = useCompanyStore()

  const selectedCompany = useSelectedCompany()

  // Auto-hide demo companies when user has real companies
  const displayedCompanies = useMemo(() => {
    const realCompanies = companies.filter((c) => !c.is_demo)
    // If user has at least one real company, hide demo companies
    if (realCompanies.length > 0) {
      return realCompanies
    }
    // Otherwise show all companies (including demo)
    return companies
  }, [companies])

  // Load companies on mount
  useEffect(() => {
    loadCompanies()
  }, [loadCompanies])

  // Auto-switch to first real company if current selection is a hidden demo
  useEffect(() => {
    const realCompanies = companies.filter((c) => !c.is_demo)
    // Only auto-switch if:
    // 1. User has real companies
    // 2. Currently selected company is a demo (which is now hidden)
    if (realCompanies.length > 0 && selectedCompany?.is_demo) {
      // Switch to the first real company
      switchCompany(realCompanies[0].id)
    }
  }, [companies, selectedCompany, switchCompany])

  const handleCompanySwitch = async (companyId: number) => {
    if (companyId === selectedCompanyId) {
      setIsOpen(false)
      return
    }

    const success = await switchCompany(companyId)
    if (success) {
      // AC#3: Navigate to dashboard with company_id param
      // Note: Cache invalidation now happens automatically in companyStore.switchCompany()
      navigate(`/dashboard?company_id=${companyId}`)
      setIsOpen(false)
    }
  }

  if (isLoading && companies.length === 0) {
    return <div className="text-sm text-gray-500">Loading...</div>
  }

  // Only show error if we have no companies AND there's an error
  // If we have companies cached, show them even if refresh failed
  if (error && companies.length === 0) {
    return (
      <button
        onClick={() => loadCompanies()}
        className="text-sm text-red-600 hover:text-red-700"
      >
        Retry
      </button>
    )
  }

  return (
    <div className="relative">
      {/* Current Company Button */}
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="flex items-center gap-2 rounded-md bg-white px-4 py-2 text-sm font-medium text-gray-700 shadow-sm ring-1 ring-inset ring-gray-300 hover:bg-gray-50"
      >
        <span>{selectedCompany?.name || 'Select Company'}</span>
        <ChevronDownIcon className="h-5 w-5 text-gray-400" aria-hidden="true" />
      </button>

      {/* Dropdown */}
      {isOpen && (
        <div className="absolute right-0 z-10 mt-2 w-80 origin-top-right rounded-md bg-white shadow-lg ring-1 ring-black ring-opacity-5 focus:outline-none">
          <div className="max-h-96 overflow-auto py-1">
            {displayedCompanies.map((company) => (
              <button
                key={company.id}
                onClick={() => handleCompanySwitch(company.id)}
                className="flex w-full items-start px-4 py-3 text-left hover:bg-gray-50"
              >
                {/* Check icon for selected company */}
                <div className="w-6 flex-shrink-0">
                  {company.id === selectedCompanyId && (
                    <CheckIcon className="h-5 w-5 text-blue-600" />
                  )}
                </div>

                {/* Company info */}
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <p className="font-semibold text-gray-900 truncate">
                      {company.name}
                    </p>
                    {company.is_demo && (
                      <span className="inline-flex items-center rounded-full bg-purple-100 px-2 py-0.5 text-xs font-medium text-purple-800">
                        Demo
                      </span>
                    )}
                  </div>

                  <div className="mt-1 flex items-center gap-2">
                    {/* Role badge */}
                    <span
                      className={`inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium ${
                        roleColors[company.role as keyof typeof roleColors]
                      }`}
                    >
                      {company.role.charAt(0).toUpperCase() + company.role.slice(1)}
                    </span>

                    {/* Location count */}
                    <span className="text-xs text-gray-500">
                      {company.location_count}{' '}
                      {company.location_count === 1 ? 'location' : 'locations'}
                    </span>
                  </div>
                </div>
              </button>
            ))}

            {/* Create New Company button - always show in dropdown */}
            <div className="border-t border-gray-100 py-1">
              <button
                onClick={() => {
                  setIsOpen(false)
                  navigate('/company/create')
                }}
                className="flex w-full items-center px-4 py-2 text-sm text-blue-600 hover:bg-gray-50"
              >
                + Create New Company
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Click outside to close */}
      {isOpen && (
        <div
          className="fixed inset-0 z-0"
          onClick={() => setIsOpen(false)}
        />
      )}
    </div>
  )
}
