/**
 * POS Badge Component
 * Story 4-10 - Chilean POS Detection Badge
 *
 * Reusable badge component that displays:
 * - System-specific branding for known Chilean POS systems (Defontana, Softland, Nubox, Siigo)
 * - Generic "Chilean Format" badge when POS not detected but format is Chilean
 *
 * Used across: ColumnMapper, ProcessingStatus, UploadHistory, UploadDetailModal
 */

import { BadgeCheck, FileSpreadsheet, Building2 } from 'lucide-react'

// POS system configuration with branding
const POS_SYSTEMS: Record<
  string,
  {
    name: string
    displayName: string
    bgColor: string
    borderColor: string
    textColor: string
    iconBgColor: string
    description: string
  }
> = {
  defontana: {
    name: 'defontana',
    displayName: 'Defontana',
    bgColor: 'bg-gradient-to-r from-blue-50 to-indigo-50',
    borderColor: 'border-blue-500',
    textColor: 'text-blue-900',
    iconBgColor: 'text-blue-600',
    description: 'Sistema ERP chileno',
  },
  softland: {
    name: 'softland',
    displayName: 'Softland',
    bgColor: 'bg-gradient-to-r from-purple-50 to-violet-50',
    borderColor: 'border-purple-500',
    textColor: 'text-purple-900',
    iconBgColor: 'text-purple-600',
    description: 'Sistema POS retail chileno',
  },
  nubox: {
    name: 'nubox',
    displayName: 'Nubox',
    bgColor: 'bg-gradient-to-r from-orange-50 to-amber-50',
    borderColor: 'border-orange-500',
    textColor: 'text-orange-900',
    iconBgColor: 'text-orange-600',
    description: 'Facturación electrónica',
  },
  siigo: {
    name: 'siigo',
    displayName: 'Siigo',
    bgColor: 'bg-gradient-to-r from-teal-50 to-cyan-50',
    borderColor: 'border-teal-500',
    textColor: 'text-teal-900',
    iconBgColor: 'text-teal-600',
    description: 'POS en la nube',
  },
  generic_chilean: {
    name: 'generic_chilean',
    displayName: 'Formato Chileno',
    bgColor: 'bg-gradient-to-r from-gray-50 to-slate-50',
    borderColor: 'border-gray-400',
    textColor: 'text-gray-800',
    iconBgColor: 'text-gray-500',
    description: 'Formato chileno detectado',
  },
}

// Default verified POS styling (fallback for unknown systems)
const DEFAULT_VERIFIED_POS = {
  name: 'verified',
  displayName: 'POS Verificado',
  bgColor: 'bg-gradient-to-r from-green-50 to-emerald-50',
  borderColor: 'border-green-500',
  textColor: 'text-green-900',
  iconBgColor: 'text-green-600',
  description: 'Sistema POS chileno verificado',
}

export type POSBadgeSize = 'sm' | 'md' | 'lg'
export type POSBadgeVariant = 'full' | 'compact' | 'inline'

interface POSBadgeProps {
  /** The detected POS system name (e.g., 'defontana', 'softland', 'nubox', 'siigo', 'generic_chilean') */
  posSystem: string | null | undefined
  /** Whether the badge should display as a verified POS badge (true) or generic Chilean (false) */
  isVerified?: boolean
  /** Size of the badge */
  size?: POSBadgeSize
  /** Display variant */
  variant?: POSBadgeVariant
  /** Additional CSS classes */
  className?: string
  /** Show description text */
  showDescription?: boolean
}

/**
 * Returns the appropriate badge configuration based on POS system and verification status
 */
function getBadgeConfig(posSystem: string | null | undefined, isVerified: boolean) {
  if (!posSystem) return null

  const normalizedSystem = posSystem.toLowerCase().trim()

  // Check if it's a known system
  if (POS_SYSTEMS[normalizedSystem]) {
    return {
      ...POS_SYSTEMS[normalizedSystem],
      isVerified: normalizedSystem !== 'generic_chilean' && isVerified,
    }
  }

  // Unknown but verified POS system
  if (isVerified) {
    return {
      ...DEFAULT_VERIFIED_POS,
      displayName: posSystem,
      isVerified: true,
    }
  }

  // Fallback to generic Chilean
  return {
    ...POS_SYSTEMS.generic_chilean,
    isVerified: false,
  }
}

/**
 * POSBadge Component
 *
 * Displays a badge indicating the detected Chilean POS system with system-specific branding.
 */
export function POSBadge({
  posSystem,
  isVerified = true,
  size = 'md',
  variant = 'full',
  className = '',
  showDescription = true,
}: POSBadgeProps) {
  const config = getBadgeConfig(posSystem, isVerified)

  if (!config) return null

  // Size-based classes
  const sizeClasses = {
    sm: {
      container: 'p-2',
      icon: 'w-5 h-5',
      title: 'text-sm font-semibold',
      description: 'text-xs',
    },
    md: {
      container: 'p-3',
      icon: 'w-6 h-6',
      title: 'text-base font-semibold',
      description: 'text-sm',
    },
    lg: {
      container: 'p-4',
      icon: 'w-8 h-8',
      title: 'text-lg font-bold',
      description: 'text-sm',
    },
  }

  const sizes = sizeClasses[size]

  // Inline variant - minimal badge for tables/lists
  if (variant === 'inline') {
    return (
      <span
        className={`inline-flex items-center gap-1.5 px-2 py-1 rounded-full text-xs font-medium ${config.bgColor} border ${config.borderColor} ${config.textColor} ${className}`}
      >
        {config.isVerified ? (
          <BadgeCheck className="w-3.5 h-3.5" />
        ) : (
          <FileSpreadsheet className="w-3.5 h-3.5" />
        )}
        <span>{config.displayName}</span>
      </span>
    )
  }

  // Compact variant - smaller card without description
  if (variant === 'compact') {
    return (
      <div
        className={`${config.bgColor} border ${config.borderColor} rounded-lg ${sizes.container} ${className}`}
      >
        <div className="flex items-center gap-2">
          <div className={`flex-shrink-0 ${config.iconBgColor}`}>
            {config.isVerified ? (
              <BadgeCheck className={sizes.icon} />
            ) : (
              <FileSpreadsheet className={sizes.icon} />
            )}
          </div>
          <div className="flex-1 min-w-0">
            <span className={`${sizes.title} ${config.textColor} flex items-center gap-1.5`}>
              {config.displayName}
              {config.isVerified && <span className="text-green-600">✓</span>}
            </span>
          </div>
        </div>
      </div>
    )
  }

  // Full variant - complete card with all details
  return (
    <div
      className={`${config.bgColor} border-2 ${config.borderColor} rounded-lg ${sizes.container} ${className}`}
    >
      <div className="flex items-center gap-3">
        <div className={`flex-shrink-0 ${config.iconBgColor}`}>
          {config.isVerified ? (
            <BadgeCheck className={sizes.icon} />
          ) : (
            <Building2 className={sizes.icon} />
          )}
        </div>
        <div className="flex-1 min-w-0">
          <h4 className={`${sizes.title} ${config.textColor} flex items-center gap-2`}>
            {config.isVerified ? 'POS Chileno Verificado' : 'Formato Chileno'}
            {config.isVerified && <span className="text-green-600">✓</span>}
          </h4>
          <p className={`${sizes.description} ${config.textColor} opacity-80 mt-0.5`}>
            Sistema: <span className="font-semibold">{config.displayName}</span>
          </p>
          {showDescription && (
            <p className={`${sizes.description} ${config.textColor} opacity-60 mt-1`}>
              {config.description}
            </p>
          )}
        </div>
      </div>
    </div>
  )
}

export default POSBadge
