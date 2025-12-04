/**
 * Settings Page - Company settings and location management
 * Story 3.3: Location management
 * Story 3.5: Company settings management
 * Story 3.7: Data retention & privacy compliance display
 * Story 4.9: Mapping templates management
 */

import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { apiClient } from '../api/client'
import type { Company } from '../api/companies'
import { Spinner } from '../components/common/Spinner'
import { LocationsList } from '../components/locations/LocationsList'
import { CompanySettingsForm } from '../components/company/CompanySettingsForm'
import { DataPrivacy } from '../components/company/DataPrivacy'
import { MappingTemplatesManager } from '../components/upload/MappingTemplatesManager'
import { useAuth } from '../hooks/useAuth'
import { useCompanyStore } from '../store/companyStore'

type TabType = 'company' | 'locations' | 'templates' | 'data-privacy'

export default function Settings() {
  const { logout } = useAuth()
  const { selectedCompanyId } = useCompanyStore()
  const queryClient = useQueryClient()
  const [activeTab, setActiveTab] = useState<TabType>('company')

  // Fetch full company data (Story 3.5 needs currency and fiscal_year_start)
  const { data: company, isLoading } = useQuery<Company>({
    queryKey: ['company', selectedCompanyId],
    queryFn: async () => {
      const response = await apiClient.get<Company>(
        `/companies/${selectedCompanyId}`
      )
      return response.data
    },
    enabled: !!selectedCompanyId,
  })

  const handleCompanyUpdate = (updatedCompany: Company) => {
    // Update React Query cache
    queryClient.setQueryData(['company', selectedCompanyId], updatedCompany)
  }

  if (isLoading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <Spinner size="lg" />
      </div>
    )
  }

  if (!company) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <h2 className="text-2xl font-bold text-gray-900 mb-4">
            Empresa no encontrada
          </h2>
          <Link
            to="/dashboard"
            className="text-sky-600 hover:text-sky-700 font-medium"
          >
            Volver al Dashboard
          </Link>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">
                Configuración
              </h1>
              <p className="mt-1 text-sm text-gray-600">{company.name}</p>
            </div>
            <div className="flex items-center gap-4">
              <Link
                to="/dashboard"
                className="text-sky-600 hover:text-sky-700 font-medium"
              >
                ← Volver al Dashboard
              </Link>
              <button
                onClick={() => {
                  logout()
                  window.location.href = '/login'
                }}
                className="px-4 py-2 bg-sky-600 text-white rounded-md hover:bg-sky-700 transition-colors"
              >
                Cerrar Sesión
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        {/* Tabs */}
        <div className="mb-8">
          <nav className="flex space-x-4 border-b border-gray-200">
            <button
              onClick={() => setActiveTab('company')}
              className={`px-4 py-2 text-sm font-medium ${
                activeTab === 'company'
                  ? 'text-sky-600 border-b-2 border-sky-600'
                  : 'text-gray-500 hover:text-gray-700'
              }`}
            >
              Información General
            </button>
            <button
              onClick={() => setActiveTab('locations')}
              className={`px-4 py-2 text-sm font-medium ${
                activeTab === 'locations'
                  ? 'text-sky-600 border-b-2 border-sky-600'
                  : 'text-gray-500 hover:text-gray-700'
              }`}
            >
              Ubicaciones
            </button>
            <button
              onClick={() => setActiveTab('templates')}
              className={`px-4 py-2 text-sm font-medium ${
                activeTab === 'templates'
                  ? 'text-sky-600 border-b-2 border-sky-600'
                  : 'text-gray-500 hover:text-gray-700'
              }`}
            >
              Plantillas de Mapeo
            </button>
            <button
              onClick={() => setActiveTab('data-privacy')}
              className={`px-4 py-2 text-sm font-medium ${
                activeTab === 'data-privacy'
                  ? 'text-sky-600 border-b-2 border-sky-600'
                  : 'text-gray-500 hover:text-gray-700'
              }`}
            >
              Datos y Privacidad
            </button>
          </nav>
        </div>

        {/* Company Settings Tab (Story 3.5) */}
        {activeTab === 'company' && (
          <div className="bg-white rounded-lg shadow">
            <div className="p-6">
              <h2 className="text-xl font-semibold text-gray-900 mb-2">
                Información General de la Empresa
              </h2>
              <p className="text-sm text-gray-600 mb-6">
                Actualiza la información general de tu empresa, incluyendo nombre,
                industria, zona horaria, moneda y configuración del año fiscal.
              </p>

              <CompanySettingsForm
                company={company}
                onUpdate={handleCompanyUpdate}
              />
            </div>
          </div>
        )}

        {/* Locations Tab (Story 3.3) */}
        {activeTab === 'locations' && (
          <div className="bg-white rounded-lg shadow">
            <div className="p-6">
              <h2 className="text-xl font-semibold text-gray-900 mb-2">
                Gestión de Ubicaciones
              </h2>
              <p className="text-sm text-gray-600 mb-6">
                Administra las ubicaciones de tu empresa. Puedes agregar, editar o
                eliminar ubicaciones según sea necesario.
              </p>

              <LocationsList companyId={company.id} />
            </div>
          </div>
        )}

        {/* Templates Tab (Story 4.9) */}
        {activeTab === 'templates' && (
          <div className="bg-white rounded-lg shadow">
            <div className="p-6">
              <h2 className="text-xl font-semibold text-gray-900 mb-2">
                Plantillas de Mapeo de Columnas
              </h2>
              <p className="text-sm text-gray-600 mb-6">
                Administra las plantillas guardadas para mapear columnas de archivos CSV.
                Las plantillas te permiten reutilizar configuraciones de mapeo para archivos similares.
              </p>

              <MappingTemplatesManager companyId={company.id} />
            </div>
          </div>
        )}

        {/* Data & Privacy Tab (Story 3.7) */}
        {activeTab === 'data-privacy' && (
          <div className="bg-white rounded-lg shadow">
            <div className="p-6">
              <h2 className="text-xl font-semibold text-gray-900 mb-2">
                Datos y Privacidad
              </h2>
              <p className="text-sm text-gray-600 mb-6">
                Información sobre cómo manejamos tus datos, políticas de retención
                y cumplimiento con la Ley 19.628 de Chile.
              </p>

              <DataPrivacy companyName={company.name} />
            </div>
          </div>
        )}
      </main>
    </div>
  )
}
