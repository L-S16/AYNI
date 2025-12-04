/**
 * DataPrivacy Component
 * Story 3.7: AC#1, #2, #3, #4, #5 - Data Retention & Privacy Compliance Display
 *
 * Displays:
 * - Data retention policy (15-day CSV retention)
 * - Visual timeline of data processing
 * - Company data export button (AC#3)
 * - Company deletion button with 3-step confirmation modal (AC#4)
 * - Privacy links to Chilean Law 19.628
 */

import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { DataProcessingTimeline } from './DataProcessingTimeline'
import { DeleteCompanyModal } from './DeleteCompanyModal'
import { exportCompanyData } from '../../api/companies'
import { useCompanyStore } from '../../store/companyStore'
import { useAuth } from '../../hooks/useAuth'

interface DataPrivacyProps {
  companyName: string
}

export function DataPrivacy({ companyName }: DataPrivacyProps) {
  const navigate = useNavigate()
  const { logout } = useAuth()
  const { selectedCompanyId, clearSelectedCompany } = useCompanyStore()
  const [isExporting, setIsExporting] = useState(false)
  const [exportError, setExportError] = useState<string | null>(null)
  const [isDeleteModalOpen, setIsDeleteModalOpen] = useState(false)

  const handleExport = async () => {
    if (!selectedCompanyId) return

    setIsExporting(true)
    setExportError(null)

    try {
      await exportCompanyData(selectedCompanyId)
      // Success - file downloaded automatically
    } catch (error) {
      console.error('Export error:', error)
      setExportError(
        error instanceof Error
          ? error.message
          : 'Error al exportar los datos. Por favor, intenta nuevamente.'
      )
    } finally {
      setIsExporting(false)
    }
  }

  const handleDeleteSuccess = () => {
    // Clear company selection
    clearSelectedCompany()

    // Close modal
    setIsDeleteModalOpen(false)

    // Logout user and redirect to login
    logout()
    navigate('/login')
  }
  return (
    <div className="space-y-8">
      {/* Section 1: Data Retention Policy (AC#1) */}
      <section>
        <h3 className="text-lg font-semibold text-gray-900 mb-4">
          Política de Retención de Datos
        </h3>
        <div className="bg-sky-50 border border-sky-200 rounded-lg p-4 mb-4">
          <p className="text-sm text-gray-700 mb-2">
            En cumplimiento con la Ley de Protección de Datos Personales de
            Chile (Ley 19.628), implementamos las siguientes políticas de
            retención:
          </p>
        </div>

        <ul className="space-y-3 text-sm text-gray-700">
          <li className="flex items-start gap-2">
            <span className="text-sky-600 font-bold mt-0.5">•</span>
            <div>
              <strong>Archivos CSV cargados:</strong> Los archivos CSV
              originales que subes se eliminan automáticamente después de{' '}
              <strong className="text-sky-700">15 días</strong>. Esto garantiza
              que tus datos sensibles no permanezcan almacenados más tiempo del
              necesario.
            </div>
          </li>
          <li className="flex items-start gap-2">
            <span className="text-sky-600 font-bold mt-0.5">•</span>
            <div>
              <strong>Datos procesados:</strong> Los datos extraídos de los CSV
              (transacciones, métricas) se almacenan en nuestra base de datos
              segura y permanecen disponibles mientras mantengas tu cuenta
              activa.
            </div>
          </li>
          <li className="flex items-start gap-2">
            <span className="text-sky-600 font-bold mt-0.5">•</span>
            <div>
              <strong>Eliminación de cuenta:</strong> Si decides eliminar tu
              empresa, todos los datos asociados se eliminarán permanentemente
              de nuestros sistemas (ver sección "Eliminar Empresa" más abajo).
            </div>
          </li>
          <li className="flex items-start gap-2">
            <span className="text-sky-600 font-bold mt-0.5">•</span>
            <div>
              <strong>Copias de seguridad:</strong> Las copias de seguridad se
              retienen por 30 días y luego se eliminan automáticamente.
            </div>
          </li>
        </ul>
      </section>

      {/* Section 2: Data Processing Timeline (AC#2) */}
      <section>
        <h3 className="text-lg font-semibold text-gray-900 mb-4">
          ¿Cómo Procesamos Tus Datos?
        </h3>
        <p className="text-sm text-gray-600 mb-6">
          A continuación se muestra el ciclo de vida de tus datos desde que
          subes un archivo CSV hasta su eliminación automática:
        </p>
        <div className="bg-white border border-gray-200 rounded-lg p-6">
          <DataProcessingTimeline />
        </div>
      </section>

      {/* Section 3: Privacy Links (AC#5) */}
      <section>
        <h3 className="text-lg font-semibold text-gray-900 mb-4">
          Cumplimiento Legal y Privacidad
        </h3>
        <div className="bg-gray-50 border border-gray-200 rounded-lg p-6">
          <p className="text-sm text-gray-700 mb-4">
            Nuestra plataforma cumple con la{' '}
            <strong>
              Ley de Protección de Datos Personales de Chile (Ley 19.628)
            </strong>
            , garantizando la confidencialidad, seguridad e integridad de tu
            información.
          </p>

          <div className="space-y-3">
            <div>
              <h4 className="text-sm font-semibold text-gray-900 mb-2">
                Tus Derechos
              </h4>
              <ul className="space-y-1 text-sm text-gray-700">
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-0.5">▸</span>
                  <span>
                    <strong>Derecho de Acceso:</strong> Puedes solicitar una
                    copia de todos tus datos personales
                  </span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-0.5">▸</span>
                  <span>
                    <strong>Derecho de Rectificación:</strong> Puedes corregir
                    datos inexactos o incompletos
                  </span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-0.5">▸</span>
                  <span>
                    <strong>Derecho de Cancelación:</strong> Puedes solicitar
                    la eliminación de tus datos personales
                  </span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-0.5">▸</span>
                  <span>
                    <strong>Derecho de Oposición:</strong> Puedes oponerte al
                    tratamiento de tus datos en ciertos casos
                  </span>
                </li>
              </ul>
            </div>

            <div className="pt-4 border-t border-gray-200">
              <h4 className="text-sm font-semibold text-gray-900 mb-2">
                Enlaces Útiles
              </h4>
              <div className="space-y-2 text-sm">
                <a
                  href="https://www.bcn.cl/leychile/navegar?idNorma=141599"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex items-center gap-2 text-sky-600 hover:text-sky-700 hover:underline"
                >
                  <span>📄</span>
                  <span>Ley 19.628 - Protección de Datos Personales (Chile)</span>
                  <span className="text-gray-400">↗</span>
                </a>
                <a
                  href="/privacy-policy"
                  className="flex items-center gap-2 text-sky-600 hover:text-sky-700 hover:underline"
                >
                  <span>🔒</span>
                  <span>Política de Privacidad de Ayni</span>
                </a>
                <a
                  href="/terms-of-service"
                  className="flex items-center gap-2 text-sky-600 hover:text-sky-700 hover:underline"
                >
                  <span>📋</span>
                  <span>Términos de Servicio</span>
                </a>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Section 4: Export Company Data (AC#3) */}
      <section>
        <h3 className="text-lg font-semibold text-gray-900 mb-4">
          Exportar Tus Datos
        </h3>
        <div className="bg-white border border-gray-200 rounded-lg p-6">
          <div className="flex items-start gap-4">
            <div className="flex-shrink-0 w-12 h-12 bg-sky-100 rounded-full flex items-center justify-center text-2xl">
              📦
            </div>
            <div className="flex-1">
              <h4 className="text-base font-semibold text-gray-900 mb-2">
                Descarga una Copia de Tus Datos
              </h4>
              <p className="text-sm text-gray-700 mb-4">
                Puedes descargar una copia completa de todos los datos de tu
                empresa en formato ZIP. El archivo incluye:
              </p>
              <ul className="space-y-1 text-sm text-gray-700 mb-4">
                <li className="flex items-start gap-2">
                  <span className="text-sky-600 mt-0.5">•</span>
                  <span>Información general de la empresa</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-sky-600 mt-0.5">•</span>
                  <span>Ubicaciones registradas</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-sky-600 mt-0.5">•</span>
                  <span>Transacciones procesadas</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-sky-600 mt-0.5">•</span>
                  <span>Métricas y agregados generados</span>
                </li>
              </ul>

              {exportError && (
                <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-md">
                  <p className="text-sm text-red-700">{exportError}</p>
                </div>
              )}

              <button
                onClick={handleExport}
                disabled={isExporting}
                className="px-4 py-2 bg-sky-600 text-white rounded-md hover:bg-sky-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors flex items-center gap-2"
              >
                {isExporting ? (
                  <>
                    <span className="inline-block w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                    <span>Generando archivo...</span>
                  </>
                ) : (
                  <>
                    <span>⬇️</span>
                    <span>Exportar Mis Datos</span>
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      </section>

      {/* Section 5: Delete Company (AC#4) */}
      <section>
        <h3 className="text-lg font-semibold text-gray-900 mb-4">
          Eliminar Empresa
        </h3>
        <div className="bg-red-50 border-2 border-red-200 rounded-lg p-6">
          <div className="flex items-start gap-4">
            <div className="flex-shrink-0 w-12 h-12 bg-red-100 rounded-full flex items-center justify-center text-2xl">
              ⚠️
            </div>
            <div className="flex-1">
              <h4 className="text-base font-semibold text-red-900 mb-2">
                Zona de Peligro
              </h4>
              <p className="text-sm text-red-800 mb-4">
                Una vez que elimines tu empresa, no hay vuelta atrás. Por favor,
                asegúrate de estar completamente seguro antes de continuar.
              </p>
              <p className="text-sm text-red-700 mb-4">
                Esta acción eliminará permanentemente:
              </p>
              <ul className="space-y-1 text-sm text-red-700 mb-6">
                <li className="flex items-start gap-2">
                  <span className="mt-0.5">•</span>
                  <span>Toda la información de la empresa</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="mt-0.5">•</span>
                  <span>Todas las ubicaciones y puntos de venta</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="mt-0.5">•</span>
                  <span>Todas las transacciones y datos históricos</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="mt-0.5">•</span>
                  <span>Todas las métricas y reportes generados</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="mt-0.5">•</span>
                  <span>
                    Acceso para todos los miembros del equipo (usuarios,
                    managers, analistas)
                  </span>
                </li>
              </ul>

              <button
                onClick={() => setIsDeleteModalOpen(true)}
                className="px-4 py-2 bg-red-600 text-white rounded-md hover:bg-red-700 transition-colors flex items-center gap-2"
              >
                <span>🗑️</span>
                <span>Eliminar Esta Empresa</span>
              </button>
            </div>
          </div>
        </div>
      </section>

      {/* Section 6: Contact for Privacy Requests */}
      <section>
        <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
          <h4 className="text-sm font-semibold text-gray-900 mb-2">
            ¿Necesitas Ejercer Tus Derechos?
          </h4>
          <p className="text-sm text-gray-700">
            Para solicitar acceso, rectificación, cancelación u oposición al
            tratamiento de tus datos personales, contáctanos en:{' '}
            <a
              href="mailto:privacy@ayni.cl"
              className="text-sky-600 hover:text-sky-700 font-medium"
            >
              privacy@ayni.cl
            </a>
          </p>
        </div>
      </section>

      {/* Delete Company Modal */}
      {selectedCompanyId && (
        <DeleteCompanyModal
          isOpen={isDeleteModalOpen}
          onClose={() => setIsDeleteModalOpen(false)}
          companyId={selectedCompanyId}
          companyName={companyName}
          onDeleteSuccess={handleDeleteSuccess}
        />
      )}
    </div>
  )
}
