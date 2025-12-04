/**
 * Demo Banner Component - Persistent banner for demo companies (AC#6)
 * Story 3.2 - Task 8
 */

import { useState } from 'react'
import { Link } from 'react-router-dom'

interface DemoBannerProps {
  companyId: number
  companyName: string
}

export function DemoBanner({ companyId, companyName }: DemoBannerProps) {
  // Initialize state from sessionStorage directly
  const [isVisible, setIsVisible] = useState(() => {
    const dismissed = sessionStorage.getItem(`demoBannerDismissed_${companyId}`)
    return dismissed !== 'true'
  })

  // Handle banner dismissal
  const handleDismiss = () => {
    sessionStorage.setItem(`demoBannerDismissed_${companyId}`, 'true')
    setIsVisible(false)
  }

  // Don't render if dismissed
  if (!isVisible) {
    return null
  }

  return (
    <div
      className="fixed top-0 left-0 right-0 z-50 bg-blue-600 text-white shadow-md"
      role="banner"
      aria-label="Demo company notification"
    >
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between py-3">
          {/* Icon + Message */}
          <div className="flex items-center flex-1 min-w-0">
            {/* Icon */}
            <svg
              className="w-6 h-6 text-blue-200 flex-shrink-0"
              fill="currentColor"
              viewBox="0 0 20 20"
              aria-hidden="true"
            >
              <path
                fillRule="evenodd"
                d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z"
                clipRule="evenodd"
              />
            </svg>

            {/* Message */}
            <div className="ml-3 flex-1 min-w-0">
              <p className="text-sm font-medium">
                <span className="hidden sm:inline">
                  Estás usando datos de demostración ({companyName}).{' '}
                </span>
                <span className="sm:hidden">Empresa demo. </span>
                <Link
                  to="/company/create"
                  className="underline hover:text-blue-100 font-semibold"
                >
                  Crea tu empresa real →
                </Link>
              </p>
            </div>
          </div>

          {/* Dismiss Button */}
          <button
            onClick={handleDismiss}
            className="ml-4 flex-shrink-0 text-blue-200 hover:text-white focus:outline-none focus:ring-2 focus:ring-white focus:ring-offset-2 focus:ring-offset-blue-600 rounded transition-colors"
            aria-label="Cerrar banner"
          >
            <svg
              className="w-5 h-5"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M6 18L18 6M6 6l12 12"
              />
            </svg>
          </button>
        </div>
      </div>
    </div>
  )
}
