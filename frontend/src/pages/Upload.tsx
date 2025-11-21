/**
 * CSV Upload Page - Placeholder for Epic 4 with demo restrictions (AC#7)
 * Story 3.2 - Task 9
 *
 * This is a placeholder that will be fully implemented in Epic 4.
 * Currently implements demo company restrictions per AC#7.
 */

import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { getMyCompany, type Company } from '../api/companies'
import { checkDemoRestrictions, getDemoUploadTooltip } from '../utils/demoRestrictions'
import { showError } from '../utils/toast'
import { Button } from '../components/common/Button'
import { Spinner } from '../components/common/Spinner'

export default function Upload() {
  const [company, setCompany] = useState<Company | null>(null)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    async function loadCompany() {
      try {
        const companyData = await getMyCompany()
        setCompany(companyData)
      } catch (err) {
        console.error('Error loading company:', err)
        showError('Error al cargar información de la empresa')
      } finally {
        setIsLoading(false)
      }
    }

    loadCompany()
  }, [])

  const restrictions = checkDemoRestrictions(company)

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <Spinner size="lg" />
      </div>
    )
  }

  if (!company) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-12">
        <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-6 text-center">
          <svg
            className="w-12 h-12 text-yellow-600 mx-auto mb-4"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
            />
          </svg>
          <h2 className="text-xl font-bold text-gray-900 mb-2">
            No tienes ninguna empresa
          </h2>
          <p className="text-gray-600 mb-6">
            Necesitas crear una empresa para subir datos.
          </p>
          <Link to="/company/create">
            <Button variant="primary" size="lg">
              Crear Empresa
            </Button>
          </Link>
        </div>
      </div>
    )
  }

  return (
    <div className="max-w-4xl mx-auto px-4 py-12">
      {/* Page Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900">Subir Datos CSV</h1>
        <p className="mt-2 text-gray-600">
          Sube tus archivos CSV de transacciones para análisis
        </p>
      </div>

      {/* Demo Restriction Warning - AC#7 */}
      {restrictions.isDemo && (
        <div className="mb-8 bg-blue-50 border-l-4 border-blue-400 p-6 rounded-r-lg">
          <div className="flex items-start">
            <svg
              className="w-6 h-6 text-blue-500 mr-3 flex-shrink-0 mt-0.5"
              fill="currentColor"
              viewBox="0 0 20 20"
            >
              <path
                fillRule="evenodd"
                d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z"
                clipRule="evenodd"
              />
            </svg>
            <div className="flex-1">
              <h3 className="text-lg font-semibold text-blue-900 mb-1">
                Cuenta de Demostración
              </h3>
              <p className="text-blue-800 mb-4">{restrictions.restrictionMessage}</p>
              <Link to="/company/create">
                <Button variant="primary" size="md">
                  Crear Empresa Real
                </Button>
              </Link>
            </div>
          </div>
        </div>
      )}

      {/* Upload Area */}
      <div
        className={`
          border-2 border-dashed rounded-lg p-12 text-center
          ${
            restrictions.canUploadCSV
              ? 'border-gray-300 hover:border-sky-400 cursor-pointer bg-white'
              : 'border-gray-200 bg-gray-50 cursor-not-allowed'
          }
        `}
        title={restrictions.isDemo ? getDemoUploadTooltip(true) : ''}
      >
        {restrictions.canUploadCSV ? (
          <>
            {/* Upload Icon */}
            <svg
              className="mx-auto h-16 w-16 text-gray-400 mb-4"
              stroke="currentColor"
              fill="none"
              viewBox="0 0 48 48"
              aria-hidden="true"
            >
              <path
                d="M28 8H12a4 4 0 00-4 4v20m32-12v8m0 0v8a4 4 0 01-4 4H12a4 4 0 01-4-4v-4m32-4l-3.172-3.172a4 4 0 00-5.656 0L28 28M8 32l9.172-9.172a4 4 0 015.656 0L28 28m0 0l4 4m4-24h8m-4-4v8m-12 4h.02"
                strokeWidth={2}
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
            <p className="text-xl font-semibold text-gray-700 mb-2">
              Arrastra tu archivo CSV aquí
            </p>
            <p className="text-sm text-gray-500 mb-6">
              o haz clic para seleccionar
            </p>
            <Button variant="primary" size="lg">
              Seleccionar Archivo
            </Button>
            <p className="mt-4 text-xs text-gray-500">
              Próximamente en Epic 4
            </p>
          </>
        ) : (
          <>
            {/* Disabled State */}
            <svg
              className="mx-auto h-16 w-16 text-gray-300 mb-4"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M18.364 18.364A9 9 0 005.636 5.636m12.728 12.728A9 9 0 015.636 5.636m12.728 12.728L5.636 5.636"
              />
            </svg>
            <p className="text-xl font-semibold text-gray-500 mb-2">
              Subida de CSV deshabilitada
            </p>
            <p className="text-sm text-gray-400">
              {getDemoUploadTooltip(true)}
            </p>
          </>
        )}
      </div>

      {/* Info Box */}
      <div className="mt-8 bg-gray-50 border border-gray-200 rounded-lg p-6">
        <h3 className="text-lg font-semibold text-gray-900 mb-3">
          Formato de Archivo CSV
        </h3>
        <ul className="space-y-2 text-sm text-gray-700">
          <li className="flex items-start">
            <svg
              className="w-5 h-5 text-sky-500 mr-2 flex-shrink-0 mt-0.5"
              fill="currentColor"
              viewBox="0 0 20 20"
            >
              <path
                fillRule="evenodd"
                d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
                clipRule="evenodd"
              />
            </svg>
            <span>Incluye columnas: fecha, producto, cantidad, precio, costo</span>
          </li>
          <li className="flex items-start">
            <svg
              className="w-5 h-5 text-sky-500 mr-2 flex-shrink-0 mt-0.5"
              fill="currentColor"
              viewBox="0 0 20 20"
            >
              <path
                fillRule="evenodd"
                d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
                clipRule="evenodd"
              />
            </svg>
            <span>Formato de fecha: DD/MM/YYYY o YYYY-MM-DD</span>
          </li>
          <li className="flex items-start">
            <svg
              className="w-5 h-5 text-sky-500 mr-2 flex-shrink-0 mt-0.5"
              fill="currentColor"
              viewBox="0 0 20 20"
            >
              <path
                fillRule="evenodd"
                d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
                clipRule="evenodd"
              />
            </svg>
            <span>Separador: coma (,) o punto y coma (;)</span>
          </li>
          <li className="flex items-start">
            <svg
              className="w-5 h-5 text-sky-500 mr-2 flex-shrink-0 mt-0.5"
              fill="currentColor"
              viewBox="0 0 20 20"
            >
              <path
                fillRule="evenodd"
                d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
                clipRule="evenodd"
              />
            </svg>
            <span>Tamaño máximo: 10 MB</span>
          </li>
        </ul>
      </div>
    </div>
  )
}
