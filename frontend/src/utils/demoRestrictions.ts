/**
 * Demo Company Restrictions Utilities (AC#7)
 * Story 3.2 - Task 9
 *
 * Used to check if current company is a demo and show appropriate UI restrictions
 */

import type { Company } from '../api/companies'

export interface DemoRestriction {
  isDemo: boolean
  canUploadCSV: boolean
  restrictionMessage: string
  restrictionMessageEn: string
}

/**
 * Check if company is a demo company and return restriction info
 */
export function checkDemoRestrictions(
  company: Company | null | undefined
): DemoRestriction {
  if (!company) {
    return {
      isDemo: false,
      canUploadCSV: false,
      restrictionMessage: 'No hay empresa seleccionada',
      restrictionMessageEn: 'No company selected',
    }
  }

  const isDemo = company.is_demo === true

  return {
    isDemo,
    canUploadCSV: !isDemo,
    restrictionMessage: isDemo
      ? 'Esta es una cuenta de demostración. Crea una empresa real para subir datos.'
      : '',
    restrictionMessageEn: isDemo
      ? 'This is a demo account. Create a real company to upload data.'
      : '',
  }
}

/**
 * Get tooltip message for disabled CSV upload button
 */
export function getDemoUploadTooltip(isDemo: boolean): string {
  return isDemo
    ? 'Las cuentas demo no pueden subir archivos CSV. Crea una empresa real primero.'
    : ''
}
