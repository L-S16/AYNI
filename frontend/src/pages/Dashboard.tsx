/**
 * Dashboard Page - Main application page with location filtering
 * Story 3.2 - Integration of demo components (Tasks 8, 10)
 * Story 3.6 - Multi-Location Dashboard View Toggle (Tasks 3-6)
 * Story 5.5 - Location Breakdown Panel Multi-Location Support
 * Story 5.6 - Hybrid Time Granularity Navigation (Task 9)
 */

import { useState, useEffect } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { getDemoStatus } from '../api/demo'
import { getMyCompany, type Company } from '../api/companies'
import { getDashboardData, type DashboardData } from '../api/analytics'
import { getLocation, type Location } from '../api/locations'
import { showError, showSuccess } from '../utils/toast'
import { IndustrySelectionModal } from '../components/demo/IndustrySelectionModal'
import { DemoBanner } from '../components/demo/DemoBanner'
import { DemoIndicator } from '../components/demo/DemoIndicator'
import { Spinner } from '../components/common/Spinner'
import { CompanySwitcher } from '../components/navigation/CompanySwitcher'
import { LocationBreakdownPanel } from '../components/dashboard/LocationBreakdownPanel'
import { DashboardBreadcrumb } from '../components/dashboard/DashboardBreadcrumb'
import { DashboardNavigationBar } from '../components/dashboard/DashboardNavigationBar'
import { AnnualDashboard } from '../components/dashboard/AnnualDashboard'
import { MonthlyDashboard } from '../components/dashboard/MonthlyDashboard'
import { DeleteDataModal } from '../components/data/DeleteDataModal'
import { LocationFormModal } from '../components/locations/LocationFormModal'
import { DeleteLocationModal } from '../components/locations/DeleteLocationModal'
import { useAuth } from '../hooks/useAuth'
import { useCompanyStore } from '../store/companyStore'
import { useDashboardNavigation } from '../hooks/useDashboardNavigation'
import type { TimeView } from '../components/dashboard/TimeNavigationTabs'

export default function Dashboard() {
  const { logout } = useAuth()
  const { selectedCompanyId: storeCompanyId, setSelectedCompanyId } = useCompanyStore()
  const [searchParams, setSearchParams] = useSearchParams()
  const [company, setCompany] = useState<Company | null>(null)
  const [dashboardData, setDashboardData] = useState<DashboardData | null>(null)
  const [selectedLocation, setSelectedLocation] = useState<Location | null>(null)
  const [showIndustryModal, setShowIndustryModal] = useState(false)
  const [isLoading, setIsLoading] = useState(true)
  const [isDashboardLoading, setIsDashboardLoading] = useState(false)

  // Location action modals state
  const [showDeleteDataModal, setShowDeleteDataModal] = useState(false)
  const [showEditLocationModal, setShowEditLocationModal] = useState(false)
  const [showDeleteLocationModal, setShowDeleteLocationModal] = useState(false)

  // Story 5.6: Use centralized navigation hook for URL state management and keyboard nav
  const [navState, navActions] = useDashboardNavigation({ enableKeyboardNav: true })

  // Get company_id and location_id from URL query params (AC#4)
  // Falls back to selectedCompanyId from store if not in URL
  const companyIdParam = searchParams.get('company_id')
  const locationIdParam = searchParams.get('location_id')
  const companyId = companyIdParam ? parseInt(companyIdParam, 10) : (storeCompanyId ?? undefined)
  const locationId = locationIdParam ? parseInt(locationIdParam, 10) : null

  // Story 5.2/5.4/5.6: View state from navigation hook
  const viewParam = navState.view
  const selectedYear = navState.year
  const selectedMonth = navState.month
  const selectedMonthName = navState.monthName

  // Show annual dashboard when view=annual (supports location filtering via locationId prop)
  const showAnnualDashboard = viewParam === 'annual'
  // Story 5.4: Show monthly dashboard when view=monthly (supports location filtering via locationId prop)
  const showMonthlyDashboard = viewParam === 'monthly'

  useEffect(() => {
    async function initialize() {
      try {
        // Check demo status
        const demoStatus = await getDemoStatus()

        // Load company - pass company_id if available
        let companyData = null
        try {
          companyData = await getMyCompany(companyId)
        } catch (companyErr) {
          // If company load fails (e.g., 403 for stale cached company_id),
          // try loading without company_id to get user's default company
          console.warn('Failed to load specified company, trying default:', companyErr)
          companyData = await getMyCompany()
        }

        if (companyData) {
          setCompany(companyData)
          // Sync with company store so dropdown shows correct selection
          setSelectedCompanyId(companyData.id)

          // Load dashboard data (AC#1, AC#2)
          try {
            setIsDashboardLoading(true)
            const dashboard = await getDashboardData(companyData.id, locationId)
            setDashboardData(dashboard.data)

            // If viewing a specific location, fetch full location details for action modals
            if (locationId) {
              try {
                const locationData = await getLocation(locationId)
                setSelectedLocation(locationData)
              } catch (locErr) {
                console.error('Error loading location details:', locErr)
                setSelectedLocation(null)
              }
            } else {
              setSelectedLocation(null)
            }
          } catch (dashErr) {
            console.error('Error loading dashboard data:', dashErr)
            showError('Error al cargar datos del dashboard')
          } finally {
            setIsDashboardLoading(false)
          }
        } else if (
          !demoStatus.data.demo_created &&
          !demoStatus.data.has_companies
        ) {
          // Show industry modal for first-time users
          setShowIndustryModal(true)
        }
      } catch (err) {
        console.error('Error initializing dashboard:', err)
        showError('Error al cargar el dashboard')
      } finally {
        setIsLoading(false)
      }
    }

    initialize()
  }, [companyId, locationId])

  const handleModalSuccess = () => {
    setShowIndustryModal(false)
    // Refresh will happen from modal's window.location.href
  }

  const handleModalClose = () => {
    setShowIndustryModal(false)
    // User chose to skip demo, can create real company instead
  }

  // Handle location click to drill down (AC#2)
  const handleLocationClick = (selectedLocationId: number) => {
    const params = new URLSearchParams(searchParams)
    params.set('location_id', selectedLocationId.toString())
    setSearchParams(params)
  }

  // Handle return to company view (AC#5)
  const handleReturnToCompanyView = () => {
    navActions.navigateToCompany()
  }

  // Story 5.4: Handle return to annual view from monthly view (AC#6)
  const handleReturnToAnnual = () => {
    navActions.navigateToAnnual(selectedYear)
  }

  // Story 5.4: Handle month change within monthly dashboard (AC#7)
  const handleMonthChange = (newYear: number, newMonth: number) => {
    navActions.navigateToMonthly(newYear, newMonth)
  }

  // Story 5.6: Handle view change from navigation tabs
  const handleViewChange = (view: TimeView) => {
    if (view === 'annual') {
      navActions.navigateToAnnual(selectedYear)
    } else if (view === 'monthly') {
      navActions.navigateToMonthly(selectedYear, selectedMonth)
    }
    // Daily view not yet implemented
  }

  // Handle successful data deletion
  const handleDataDeleteSuccess = () => {
    setShowDeleteDataModal(false)
    showSuccess('Datos eliminados exitosamente')
  }

  // Handle successful location edit
  const handleEditLocationSuccess = async () => {
    setShowEditLocationModal(false)
    // Refresh dashboard data to reflect any name changes
    if (company && locationId) {
      try {
        const dashboard = await getDashboardData(company.id, locationId)
        setDashboardData(dashboard.data)
        const locationData = await getLocation(locationId)
        setSelectedLocation(locationData)
      } catch (err) {
        console.error('Error refreshing data:', err)
      }
    }
  }

  // Handle successful location deletion
  const handleDeleteLocationSuccess = () => {
    setShowDeleteLocationModal(false)
    // Return to company view since the location no longer exists
    handleReturnToCompanyView()
  }

  if (isLoading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <Spinner size="lg" />
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Demo Banner - AC#6 */}
      {company?.is_demo && (
        <DemoBanner companyId={company.id} companyName={company.name} />
      )}

      {/* Main Content */}
      <div className={`${company?.is_demo ? 'pt-16' : ''}`}>
        {/* Header */}
        <header className="bg-white shadow">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-4">
                <h1 className="text-3xl font-bold text-gray-900">
                  MasMeCrece Dashboard
                </h1>
                {/* Demo Indicator - AC#8 */}
                {company?.is_demo && <DemoIndicator size="md" />}
              </div>
              <div className="flex items-center gap-4">
                {/* Story 3.4: Company Switcher - AC#1 */}
                <CompanySwitcher />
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
          {company ? (
            <>
              {/* Story 5.6: Full Navigation Bar (when in annual/monthly/daily view) */}
              {(viewParam === 'annual' || viewParam === 'monthly') && (
                <DashboardNavigationBar
                  companyName={company.name}
                  view={viewParam}
                  year={selectedYear}
                  month={selectedMonth}
                  monthName={selectedMonthName}
                  locationName={dashboardData?.location_name}
                  canGoNext={navActions.canGoNext}
                  onViewChange={handleViewChange}
                  onPrevious={navActions.navigateToPrevious}
                  onNext={navActions.navigateToNext}
                  onCompanyClick={handleReturnToCompanyView}
                  onYearClick={handleReturnToAnnual}
                  onMonthClick={() => navActions.navigateToMonthly(selectedYear, selectedMonth)}
                  onQuickAction={navActions.handleQuickAction}
                  onYearChange={navActions.changeYear}
                  onMonthChange={navActions.changeMonth}
                />
              )}

              {/* Legacy Breadcrumb Navigation - for non-dashboard views (AC#2, AC#5) */}
              {!viewParam && dashboardData && (
                <DashboardBreadcrumb
                  companyName={company.name}
                  locationName={dashboardData?.location_name}
                  view={locationId ? 'location' : 'company'}
                  onCompanyClick={handleReturnToCompanyView}
                />
              )}

              {/* View All Locations Button + Location Actions - AC#5 */}
              {dashboardData?.location_id && (
                <div className="mb-6 flex items-center justify-between flex-wrap gap-4">
                  <button
                    onClick={handleReturnToCompanyView}
                    className="inline-flex items-center px-4 py-2 bg-sky-600 text-white rounded-md hover:bg-sky-700 transition-colors"
                    type="button"
                  >
                    <svg
                      className="w-4 h-4 mr-2"
                      fill="none"
                      viewBox="0 0 24 24"
                      stroke="currentColor"
                    >
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={2}
                        d="M15 19l-7-7 7-7"
                      />
                    </svg>
                    Ver Todas las Ubicaciones
                  </button>

                  {/* Location Action Buttons */}
                  {selectedLocation && !company?.is_demo && (
                    <div className="flex items-center gap-2">
                      {/* Delete Data Button */}
                      <button
                        onClick={() => setShowDeleteDataModal(true)}
                        className="inline-flex items-center px-3 py-2 text-sm text-orange-600 bg-orange-50 border border-orange-200 rounded-md hover:bg-orange-100 transition-colors"
                        title="Eliminar datos de transacciones"
                      >
                        <svg className="w-4 h-4 mr-1.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 17v-2m3 2v-4m3 4v-6m2 10H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                        </svg>
                        Eliminar Datos
                      </button>

                      {/* Edit Location Button */}
                      <button
                        onClick={() => setShowEditLocationModal(true)}
                        className="inline-flex items-center px-3 py-2 text-sm text-gray-600 bg-gray-50 border border-gray-200 rounded-md hover:bg-gray-100 transition-colors"
                        title="Editar ubicación"
                      >
                        <svg className="w-4 h-4 mr-1.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
                        </svg>
                        Modificar
                      </button>

                      {/* Delete Location Button (only if not primary) */}
                      {!selectedLocation.is_primary && (
                        <button
                          onClick={() => setShowDeleteLocationModal(true)}
                          className="inline-flex items-center px-3 py-2 text-sm text-red-600 bg-red-50 border border-red-200 rounded-md hover:bg-red-100 transition-colors"
                          title="Eliminar ubicación"
                        >
                          <svg className="w-4 h-4 mr-1.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                          </svg>
                          Eliminar
                        </button>
                      )}
                    </div>
                  )}
                </div>
              )}

              {/* Dashboard Data Loading */}
              {isDashboardLoading ? (
                <div className="flex items-center justify-center py-12">
                  <Spinner size="lg" />
                </div>
              ) : (
                <>
                  {/* Location Breakdown Panel - Story 5.5: AC#1, AC#3, AC#7, AC#8 */}
                  {/* Only show in default view - Annual/Monthly dashboards have their own period-specific location data */}
                  {!showAnnualDashboard && !showMonthlyDashboard && dashboardData?.location_breakdown && (
                    <LocationBreakdownPanel
                      locations={dashboardData.location_breakdown}
                      selectedLocationId={locationId}
                      onLocationClick={handleLocationClick}
                      showChart={true}
                    />
                  )}

                  {/* Company Info Card */}
                  <div className="bg-white rounded-lg shadow p-6 mb-8">
                    <div className="flex items-start justify-between">
                      <div>
                        <h2 className="text-2xl font-bold text-gray-900 mb-2 flex items-center">
                          {company.name}
                          {company.is_demo && (
                            <DemoIndicator size="sm" className="ml-3" />
                          )}
                        </h2>
                        <div className="text-sm text-gray-600 space-y-1">
                          <p>
                            <span className="font-medium">País:</span> {company.country}
                          </p>
                          {company.industry && (
                            <p>
                              <span className="font-medium">Industria:</span>{' '}
                              {company.industry}
                            </p>
                          )}
                          <p>
                            <span className="font-medium">Zona Horaria:</span>{' '}
                            {company.timezone}
                          </p>
                        </div>
                      </div>
                      {!company.is_demo && (
                        <Link
                          to="/settings"
                          className="text-sky-600 hover:text-sky-700 text-sm font-medium"
                        >
                          Configuración →
                        </Link>
                      )}
                    </div>
                  </div>

                  {/* Quick Actions */}
                  <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
                    {/* Upload Data */}
                    <Link
                      to="/upload"
                      className="bg-white rounded-lg shadow p-6 hover:shadow-md transition-shadow group"
                    >
                      <div className="flex items-center mb-4">
                        <svg
                          className="w-8 h-8 text-sky-500 group-hover:text-sky-600"
                          fill="none"
                          viewBox="0 0 24 24"
                          stroke="currentColor"
                        >
                          <path
                            strokeLinecap="round"
                            strokeLinejoin="round"
                            strokeWidth={2}
                            d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"
                          />
                        </svg>
                        {company.is_demo && (
                          <span className="ml-auto">
                            <svg
                              className="w-5 h-5 text-gray-400"
                              fill="currentColor"
                              viewBox="0 0 20 20"
                            >
                              <path
                                fillRule="evenodd"
                                d="M5 9V7a5 5 0 0110 0v2a2 2 0 012 2v5a2 2 0 01-2 2H5a2 2 0 01-2-2v-5a2 2 0 012-2zm8-2v2H7V7a3 3 0 016 0z"
                                clipRule="evenodd"
                              />
                            </svg>
                          </span>
                        )}
                      </div>
                      <h3 className="text-lg font-semibold text-gray-900 mb-2">
                        Subir Datos CSV
                      </h3>
                      <p className="text-sm text-gray-600">
                        {company.is_demo
                          ? 'Requiere empresa real'
                          : 'Importa tus transacciones'}
                      </p>
                    </Link>

                    {/* Upload History */}
                    <Link
                      to="/uploads"
                      className="bg-white rounded-lg shadow p-6 hover:shadow-md transition-shadow group"
                    >
                      <div className="flex items-center mb-4">
                        <svg
                          className="w-8 h-8 text-emerald-500 group-hover:text-emerald-600"
                          fill="none"
                          viewBox="0 0 24 24"
                          stroke="currentColor"
                        >
                          <path
                            strokeLinecap="round"
                            strokeLinejoin="round"
                            strokeWidth={2}
                            d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-3 7h3m-3 4h3m-6-4h.01M9 16h.01"
                          />
                        </svg>
                      </div>
                      <h3 className="text-lg font-semibold text-gray-900 mb-2">
                        Historial de Cargas
                      </h3>
                      <p className="text-sm text-gray-600">
                        Ver todas las importaciones
                      </p>
                    </Link>

                    {/* Analytics - Story 5.2: Annual Dashboard Link */}
                    <Link
                      to={`/dashboard?view=annual&year=${selectedYear}`}
                      className="bg-white rounded-lg shadow p-6 hover:shadow-md transition-shadow group"
                    >
                      <div className="flex items-center mb-4">
                        <svg
                          className="w-8 h-8 text-sky-500 group-hover:text-sky-600"
                          fill="none"
                          viewBox="0 0 24 24"
                          stroke="currentColor"
                        >
                          <path
                            strokeLinecap="round"
                            strokeLinejoin="round"
                            strokeWidth={2}
                            d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"
                          />
                        </svg>
                      </div>
                      <h3 className="text-lg font-semibold text-gray-900 mb-2">
                        Dashboard Anual
                      </h3>
                      <p className="text-sm text-gray-600">
                        Ver métricas del año {selectedYear}
                      </p>
                    </Link>

                    {/* Benchmarking */}
                    <div className="bg-white rounded-lg shadow p-6 opacity-50">
                      <svg
                        className="w-8 h-8 text-gray-400 mb-4"
                        fill="none"
                        viewBox="0 0 24 24"
                        stroke="currentColor"
                      >
                        <path
                          strokeLinecap="round"
                          strokeLinejoin="round"
                          strokeWidth={2}
                          d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6"
                        />
                      </svg>
                      <h3 className="text-lg font-semibold text-gray-900 mb-2">
                        Benchmarking
                      </h3>
                      <p className="text-sm text-gray-600">
                        Próximamente en Epic 7
                      </p>
                    </div>
                  </div>

                  {/* Story 5.2: Annual Dashboard Section (Task 10.3) */}
                  {showAnnualDashboard && (
                    <div className="mt-8">
                      <AnnualDashboard
                        companyId={company.id}
                        companyName={company.name}
                        initialYear={selectedYear}
                        locationId={locationId}
                        onLocationClick={handleLocationClick}
                        onMonthClick={handleMonthChange}
                      />
                    </div>
                  )}

                  {/* Story 5.4: Monthly Dashboard Section */}
                  {showMonthlyDashboard && (
                    <div className="mt-8">
                      <MonthlyDashboard
                        companyId={company.id}
                        companyName={company.name}
                        year={selectedYear}
                        month={selectedMonth}
                        locationId={locationId}
                        onMonthChange={handleMonthChange}
                        onReturnToAnnual={handleReturnToAnnual}
                        onLocationClick={handleLocationClick}
                      />
                    </div>
                  )}

                  {/* Demo Info */}
                  {company.is_demo && (
                    <div className="mt-8 bg-blue-50 border border-blue-200 rounded-lg p-6">
                      <h3 className="text-lg font-semibold text-blue-900 mb-2">
                        Explorando con Datos Demo
                      </h3>
                      <p className="text-blue-800 mb-4">
                        Esta empresa demo incluye 10,000 transacciones de los últimos 12
                        meses con patrones realistas de la industria {company.industry}.
                      </p>
                      <Link
                        to="/company/create"
                        className="inline-flex items-center px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors"
                      >
                        Crear Mi Empresa Real →
                      </Link>
                    </div>
                  )}
                </>
              )}
            </>
          ) : (
            /* No Company State */
            <div className="bg-white rounded-lg shadow p-12 text-center">
              <svg
                className="w-16 h-16 text-gray-400 mx-auto mb-6"
                fill="none"
                viewBox="0 0 24 24"
                stroke="currentColor"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4"
                />
              </svg>
              <h2 className="text-2xl font-bold text-gray-900 mb-4">
                Bienvenido a MasMeCrece
              </h2>
              <p className="text-gray-600 mb-8">
                Comienza creando tu empresa para acceder a todas las funcionalidades
              </p>
              <Link to="/company/create">
                <button className="px-6 py-3 bg-sky-600 text-white rounded-md hover:bg-sky-700 transition-colors font-medium">
                  Crear Empresa
                </button>
              </Link>
            </div>
          )}
        </main>
      </div>

      {/* Industry Selection Modal - AC#1 */}
      {showIndustryModal && (
        <IndustrySelectionModal
          onSuccess={handleModalSuccess}
          onClose={handleModalClose}
        />
      )}

      {/* Location Action Modals */}
      {showDeleteDataModal && selectedLocation && (
        <DeleteDataModal
          isOpen={true}
          locationId={selectedLocation.id}
          locationName={selectedLocation.name}
          onDeleteSuccess={handleDataDeleteSuccess}
          onClose={() => setShowDeleteDataModal(false)}
        />
      )}

      {showEditLocationModal && selectedLocation && company && (
        <LocationFormModal
          companyId={company.id}
          location={selectedLocation}
          onSuccess={handleEditLocationSuccess}
          onClose={() => setShowEditLocationModal(false)}
        />
      )}

      {showDeleteLocationModal && selectedLocation && (
        <DeleteLocationModal
          location={selectedLocation}
          onSuccess={handleDeleteLocationSuccess}
          onClose={() => setShowDeleteLocationModal(false)}
        />
      )}
    </div>
  )
}
