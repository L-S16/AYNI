/**
 * QuickActionsMenu Component
 * Story 5.6: Hybrid Time Granularity Navigation (Task 4 - AC#5)
 *
 * Dropdown menu with quick navigation shortcuts:
 * - "Hoy" (Today) - jumps to daily view for current date
 * - "Este Mes" (This Month) - jumps to monthly view for current month
 * - "Este Año" (This Year) - jumps to annual view for current year
 * - "Últimos 30 Días" (Last 30 Days) - placeholder for future
 */

import { useState, useRef, useEffect } from 'react'
import { Zap, Calendar, CalendarDays, CalendarRange, Clock } from 'lucide-react'

export type QuickAction = 'today' | 'this_month' | 'this_year' | 'last_30_days'

interface QuickActionsMenuProps {
  /** Callback when a quick action is selected */
  onActionSelect: (action: QuickAction, target: { year: number; month?: number; day?: number }) => void
  /** Optional disabled actions (e.g., last_30_days for placeholder) */
  disabledActions?: QuickAction[]
  /** Optional class name for custom styling */
  className?: string
}

interface QuickActionConfig {
  key: QuickAction
  label: string
  icon: React.ReactNode
  description: string
  getTarget: () => { year: number; month?: number; day?: number }
}

const QUICK_ACTIONS: QuickActionConfig[] = [
  {
    key: 'today',
    label: 'Hoy',
    icon: <Calendar className="w-4 h-4" />,
    description: 'Vista del día actual',
    getTarget: () => {
      const now = new Date()
      return {
        year: now.getFullYear(),
        month: now.getMonth() + 1,
        day: now.getDate(),
      }
    },
  },
  {
    key: 'this_month',
    label: 'Este Mes',
    icon: <CalendarDays className="w-4 h-4" />,
    description: 'Vista del mes actual',
    getTarget: () => {
      const now = new Date()
      return {
        year: now.getFullYear(),
        month: now.getMonth() + 1,
      }
    },
  },
  {
    key: 'this_year',
    label: 'Este Año',
    icon: <CalendarRange className="w-4 h-4" />,
    description: 'Vista del año actual',
    getTarget: () => {
      const now = new Date()
      return {
        year: now.getFullYear(),
      }
    },
  },
  {
    key: 'last_30_days',
    label: 'Últimos 30 Días',
    icon: <Clock className="w-4 h-4" />,
    description: 'Próximamente',
    getTarget: () => {
      const now = new Date()
      return {
        year: now.getFullYear(),
        month: now.getMonth() + 1,
      }
    },
  },
]

export function QuickActionsMenu({
  onActionSelect,
  disabledActions = ['last_30_days'],
  className = '',
}: QuickActionsMenuProps) {
  const [isOpen, setIsOpen] = useState(false)
  const menuRef = useRef<HTMLDivElement>(null)
  const buttonRef = useRef<HTMLButtonElement>(null)

  // Close menu when clicking outside
  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (menuRef.current && !menuRef.current.contains(event.target as Node)) {
        setIsOpen(false)
      }
    }

    if (isOpen) {
      document.addEventListener('mousedown', handleClickOutside)
    }

    return () => {
      document.removeEventListener('mousedown', handleClickOutside)
    }
  }, [isOpen])

  // Handle keyboard navigation
  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Escape') {
      setIsOpen(false)
      buttonRef.current?.focus()
    }
  }

  const handleActionClick = (action: QuickActionConfig) => {
    if (disabledActions.includes(action.key)) return

    const target = action.getTarget()
    onActionSelect(action.key, target)
    setIsOpen(false)
  }

  return (
    <div className={`relative inline-block ${className}`} ref={menuRef}>
      {/* Trigger Button */}
      <button
        ref={buttonRef}
        onClick={() => setIsOpen(!isOpen)}
        className="inline-flex items-center justify-center w-9 h-9 text-gray-600 bg-white border border-gray-300 rounded-md hover:bg-gray-50 hover:text-sky-600 transition-colors focus:outline-none focus:ring-2 focus:ring-sky-500 focus:ring-offset-1"
        type="button"
        aria-haspopup="menu"
        aria-expanded={isOpen}
        aria-label="Acciones rápidas de navegación"
        title="Acciones rápidas"
      >
        <Zap className="w-4 h-4" aria-hidden="true" />
      </button>

      {/* Dropdown Menu */}
      {isOpen && (
        <div
          className="absolute right-0 mt-2 w-56 bg-white rounded-lg shadow-lg border border-gray-200 py-1 z-50"
          role="menu"
          aria-orientation="vertical"
          onKeyDown={handleKeyDown}
        >
          <div className="px-3 py-2 border-b border-gray-100">
            <p className="text-xs font-semibold text-gray-500 uppercase tracking-wider">
              Ir a...
            </p>
          </div>

          {QUICK_ACTIONS.map((action) => {
            const isDisabled = disabledActions.includes(action.key)

            return (
              <button
                key={action.key}
                onClick={() => handleActionClick(action)}
                disabled={isDisabled}
                className={`w-full flex items-center px-3 py-2 text-sm transition-colors ${
                  isDisabled
                    ? 'text-gray-400 cursor-not-allowed'
                    : 'text-gray-700 hover:bg-gray-50 hover:text-sky-600'
                }`}
                role="menuitem"
                aria-disabled={isDisabled}
              >
                <span className={`mr-3 ${isDisabled ? 'opacity-50' : ''}`}>
                  {action.icon}
                </span>
                <span className="flex-1 text-left">
                  <span className="block font-medium">{action.label}</span>
                  <span className={`block text-xs ${isDisabled ? 'text-gray-400' : 'text-gray-500'}`}>
                    {action.description}
                  </span>
                </span>
                {isDisabled && (
                  <span className="text-xs text-gray-400 ml-2">Próximamente</span>
                )}
              </button>
            )
          })}
        </div>
      )}
    </div>
  )
}
