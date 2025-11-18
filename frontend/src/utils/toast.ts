/**
 * Toast notification utilities
 * Wrapper around react-hot-toast for consistent notification styling
 */

import toast from 'react-hot-toast'

export const showSuccess = (message: string) => {
  toast.success(message, {
    duration: 4000,
    position: 'top-right',
  })
}

export const showError = (message: string) => {
  toast.error(message, {
    duration: 5000,
    position: 'top-right',
  })
}

export const showInfo = (message: string) => {
  toast(message, {
    duration: 4000,
    position: 'top-right',
    icon: 'ℹ️',
  })
}

export const showWarning = (message: string) => {
  toast(message, {
    duration: 4000,
    position: 'top-right',
    icon: '⚠️',
    style: {
      background: '#F59E0B',
      color: '#fff',
    },
  })
}
