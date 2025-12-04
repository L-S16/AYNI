/**
 * Demo Company Indicator - Badge shown next to company name (AC#8)
 * Story 3.2 - Task 10
 */

interface DemoIndicatorProps {
  size?: 'sm' | 'md' | 'lg'
  className?: string
}

export function DemoIndicator({ size = 'md', className = '' }: DemoIndicatorProps) {
  const sizeClasses = {
    sm: 'px-2 py-0.5 text-xs',
    md: 'px-2.5 py-1 text-sm',
    lg: 'px-3 py-1.5 text-base',
  }

  return (
    <span
      className={`
        inline-flex items-center rounded-full font-medium
        bg-yellow-100 text-yellow-800 border border-yellow-300
        ${sizeClasses[size]}
        ${className}
      `}
      title="Esta es una empresa de demostración con datos sintéticos"
    >
      <svg
        className={`${size === 'sm' ? 'w-3 h-3' : 'w-4 h-4'} mr-1`}
        fill="currentColor"
        viewBox="0 0 20 20"
      >
        <path
          fillRule="evenodd"
          d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z"
          clipRule="evenodd"
        />
      </svg>
      DEMO
    </span>
  )
}
