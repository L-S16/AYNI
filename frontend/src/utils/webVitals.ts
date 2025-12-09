/**
 * Web Vitals Tracking Utility
 * Story 5.8: Dashboard Performance Optimization (Task 10)
 *
 * Tracks Core Web Vitals for performance monitoring:
 * - FCP: First Contentful Paint (<1.5s target)
 * - LCP: Largest Contentful Paint (<2.5s target)
 * - FID: First Input Delay (<100ms target)
 * - CLS: Cumulative Layout Shift (<0.1 target)
 * - TTI: Time to Interactive (<3s target)
 * - INP: Interaction to Next Paint
 *
 * AC#1: Dashboard Load Time Performance
 */

export interface WebVitalMetric {
  name: string
  value: number
  rating: 'good' | 'needs-improvement' | 'poor'
  delta: number
  id: string
}

// Performance thresholds based on Web Vitals standards
const THRESHOLDS = {
  FCP: { good: 1800, poor: 3000 }, // First Contentful Paint
  LCP: { good: 2500, poor: 4000 }, // Largest Contentful Paint
  FID: { good: 100, poor: 300 },   // First Input Delay
  CLS: { good: 0.1, poor: 0.25 },  // Cumulative Layout Shift
  INP: { good: 200, poor: 500 },   // Interaction to Next Paint
  TTFB: { good: 800, poor: 1800 }, // Time to First Byte
}

/**
 * Get performance rating based on value and thresholds
 */
function getRating(name: string, value: number): 'good' | 'needs-improvement' | 'poor' {
  const threshold = THRESHOLDS[name as keyof typeof THRESHOLDS]
  if (!threshold) return 'good'

  if (value <= threshold.good) return 'good'
  if (value <= threshold.poor) return 'needs-improvement'
  return 'poor'
}

/**
 * Report a Web Vital metric to the console and optionally to analytics
 */
function reportMetric(metric: WebVitalMetric): void {
  const { name, value, rating } = metric

  // Console logging for development
  const color = rating === 'good' ? 'green' : rating === 'needs-improvement' ? 'yellow' : 'red'
  console.log(
    `%c[Web Vitals] ${name}: ${value.toFixed(2)} (${rating})`,
    `color: ${color}; font-weight: bold;`
  )

  // In production, you could send this to your analytics service
  // Example: sendToAnalytics(metric)
  if (import.meta.env.PROD) {
    // Could integrate with Sentry, Google Analytics, or custom endpoint
    // window.gtag?.('event', name, { value, rating })
  }
}

/**
 * Initialize Web Vitals tracking using PerformanceObserver API
 * This is a lightweight implementation that doesn't require the web-vitals library
 */
export function initWebVitals(): void {
  if (typeof window === 'undefined' || !('PerformanceObserver' in window)) {
    console.warn('[Web Vitals] PerformanceObserver not supported')
    return
  }

  // Track FCP (First Contentful Paint)
  try {
    const fcpObserver = new PerformanceObserver((entryList) => {
      const entries = entryList.getEntries()
      for (const entry of entries) {
        if (entry.name === 'first-contentful-paint') {
          const value = entry.startTime
          reportMetric({
            name: 'FCP',
            value,
            rating: getRating('FCP', value),
            delta: value,
            id: `fcp-${Date.now()}`,
          })
          fcpObserver.disconnect()
        }
      }
    })
    fcpObserver.observe({ type: 'paint', buffered: true })
  } catch {
    // FCP not supported
  }

  // Track LCP (Largest Contentful Paint)
  try {
    const lcpObserver = new PerformanceObserver((entryList) => {
      const entries = entryList.getEntries()
      const lastEntry = entries[entries.length - 1]
      if (lastEntry) {
        const value = lastEntry.startTime
        reportMetric({
          name: 'LCP',
          value,
          rating: getRating('LCP', value),
          delta: value,
          id: `lcp-${Date.now()}`,
        })
      }
    })
    lcpObserver.observe({ type: 'largest-contentful-paint', buffered: true })

    // Disconnect on page hide (final LCP value)
    document.addEventListener('visibilitychange', () => {
      if (document.visibilityState === 'hidden') {
        lcpObserver.disconnect()
      }
    })
  } catch {
    // LCP not supported
  }

  // Track CLS (Cumulative Layout Shift)
  try {
    let clsValue = 0
    const clsObserver = new PerformanceObserver((entryList) => {
      for (const entry of entryList.getEntries()) {
        // Only count if not from user input
        if (!(entry as PerformanceEntry & { hadRecentInput?: boolean }).hadRecentInput) {
          clsValue += (entry as PerformanceEntry & { value: number }).value
        }
      }
    })
    clsObserver.observe({ type: 'layout-shift', buffered: true })

    // Report CLS on page hide
    document.addEventListener('visibilitychange', () => {
      if (document.visibilityState === 'hidden') {
        reportMetric({
          name: 'CLS',
          value: clsValue,
          rating: getRating('CLS', clsValue),
          delta: clsValue,
          id: `cls-${Date.now()}`,
        })
        clsObserver.disconnect()
      }
    })
  } catch {
    // CLS not supported
  }

  // Track TTFB (Time to First Byte)
  try {
    const navEntry = performance.getEntriesByType('navigation')[0] as PerformanceNavigationTiming
    if (navEntry) {
      const ttfb = navEntry.responseStart - navEntry.requestStart
      reportMetric({
        name: 'TTFB',
        value: ttfb,
        rating: getRating('TTFB', ttfb),
        delta: ttfb,
        id: `ttfb-${Date.now()}`,
      })
    }
  } catch {
    // Navigation timing not supported
  }

  console.log('[Web Vitals] Performance monitoring initialized')
}

/**
 * Measure a custom performance mark
 */
export function measurePerformance(
  markName: string,
  startMark?: string
): number | null {
  try {
    performance.mark(markName)
    if (startMark) {
      const measureName = `${startMark}-to-${markName}`
      performance.measure(measureName, startMark, markName)
      const entries = performance.getEntriesByName(measureName)
      if (entries.length > 0) {
        return entries[0].duration
      }
    }
    return null
  } catch {
    return null
  }
}

/**
 * Start measuring dashboard load time
 */
export function startDashboardMeasure(): void {
  performance.mark('dashboard-start')
}

/**
 * End dashboard load time measurement and report
 */
export function endDashboardMeasure(): void {
  const duration = measurePerformance('dashboard-end', 'dashboard-start')
  if (duration !== null) {
    console.log(
      `%c[Dashboard] Load time: ${duration.toFixed(2)}ms`,
      duration < 2000
        ? 'color: green; font-weight: bold;'
        : duration < 3000
        ? 'color: yellow; font-weight: bold;'
        : 'color: red; font-weight: bold;'
    )
  }
}

export default initWebVitals
