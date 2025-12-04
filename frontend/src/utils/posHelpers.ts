/**
 * POS System Helper Functions
 * Story 4-10: Chilean POS Detection Badge utilities
 *
 * Extracted from POSBadge.tsx for Fast Refresh compatibility
 */

// POS System configuration (shared with POSBadge)
export const POS_SYSTEMS: Record<string, {
  displayName: string
  colorClass: string
  bgClass: string
  description: string
}> = {
  defontana: {
    displayName: 'Defontana',
    colorClass: 'text-blue-700',
    bgClass: 'bg-blue-50 border-blue-200',
    description: 'Sistema de gestión empresarial líder en Chile',
  },
  softland: {
    displayName: 'Softland',
    colorClass: 'text-emerald-700',
    bgClass: 'bg-emerald-50 border-emerald-200',
    description: 'ERP y soluciones de nómina para empresas latinoamericanas',
  },
  nubox: {
    displayName: 'Nubox',
    colorClass: 'text-purple-700',
    bgClass: 'bg-purple-50 border-purple-200',
    description: 'Facturación electrónica y contabilidad en la nube',
  },
  siigo: {
    displayName: 'Siigo',
    colorClass: 'text-orange-700',
    bgClass: 'bg-orange-50 border-orange-200',
    description: 'Software contable y administrativo para PyMEs',
  },
  generic_chilean: {
    displayName: 'Formato Chileno',
    colorClass: 'text-gray-700',
    bgClass: 'bg-gray-50 border-gray-200',
    description: 'Formato de datos con convenciones chilenas',
  },
}

/**
 * Helper function to get POS system display name
 * Useful for displaying in tables without the full badge
 */
export function getPOSDisplayName(posSystem: string | null | undefined): string {
  if (!posSystem) return '-'
  const normalizedSystem = posSystem.toLowerCase().trim()
  return POS_SYSTEMS[normalizedSystem]?.displayName || posSystem
}

/**
 * Helper function to check if a POS system is a known Chilean system
 */
export function isKnownChileanPOS(posSystem: string | null | undefined): boolean {
  if (!posSystem) return false
  const normalizedSystem = posSystem.toLowerCase().trim()
  return normalizedSystem in POS_SYSTEMS && normalizedSystem !== 'generic_chilean'
}

/**
 * Get all supported POS systems for filtering/selection
 */
export function getSupportedPOSSystems(): Array<{ value: string; label: string }> {
  return Object.entries(POS_SYSTEMS)
    .filter(([key]) => key !== 'generic_chilean')
    .map(([key, config]) => ({
      value: key,
      label: config.displayName,
    }))
}
