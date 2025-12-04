/**
 * DataProcessingTimeline Component
 * Story 3.7: AC#2 - Visual timeline of data processing (CSV upload to deletion)
 *
 * Displays a 4-step timeline showing:
 * 1. CSV Upload
 * 2. Data Processing & Storage
 * 3. Analytics Generation
 * 4. Automatic Deletion (15 days)
 */

interface TimelineStep {
  number: number
  title: string
  description: string
  icon: string
  isLast?: boolean
}

const steps: TimelineStep[] = [
  {
    number: 1,
    title: 'Carga de CSV',
    description: 'Subes tu archivo CSV con datos de transacciones',
    icon: '📁',
  },
  {
    number: 2,
    title: 'Procesamiento y Almacenamiento',
    description:
      'Los datos se procesan y almacenan de forma segura en nuestra base de datos',
    icon: '🔄',
  },
  {
    number: 3,
    title: 'Generación de Analíticas',
    description:
      'Se generan métricas y visualizaciones basadas en tus datos',
    icon: '📊',
  },
  {
    number: 4,
    title: 'Eliminación Automática',
    description:
      'El archivo CSV original se elimina automáticamente después de 15 días',
    icon: '🗑️',
    isLast: true,
  },
]

export function DataProcessingTimeline() {
  return (
    <div className="space-y-6">
      {steps.map((step) => (
        <div key={step.number} className="relative">
          {/* Timeline connector line */}
          {!step.isLast && (
            <div
              className="absolute left-6 top-12 w-0.5 h-full bg-gray-200"
              aria-hidden="true"
            />
          )}

          {/* Step content */}
          <div className="flex items-start gap-4">
            {/* Icon circle */}
            <div className="flex-shrink-0 w-12 h-12 bg-sky-100 rounded-full flex items-center justify-center text-2xl z-10">
              {step.icon}
            </div>

            {/* Text content */}
            <div className="flex-1 pt-1">
              <div className="flex items-center gap-2 mb-1">
                <span className="inline-flex items-center justify-center w-6 h-6 rounded-full bg-sky-600 text-white text-xs font-semibold">
                  {step.number}
                </span>
                <h3 className="text-base font-semibold text-gray-900">
                  {step.title}
                </h3>
              </div>
              <p className="text-sm text-gray-600 ml-8">{step.description}</p>
            </div>
          </div>
        </div>
      ))}
    </div>
  )
}
