/**
 * Lighthouse CI Configuration
 * Story 5.8: Dashboard Performance Optimization (Task 10)
 *
 * Performance budgets and assertions for CI pipeline.
 * Run with: npx lhci autorun
 *
 * AC#1: Dashboard Load Time Performance
 * - FCP < 1.5s
 * - TTI < 3s
 * - Performance Score >= 90
 */

module.exports = {
  ci: {
    collect: {
      // URLs to test
      url: [
        'http://localhost:3000/dashboard',
        'http://localhost:3000/dashboard?view=annual',
        'http://localhost:3000/dashboard?view=monthly',
      ],
      // Number of runs per URL for statistical reliability
      numberOfRuns: 3,
      // Start server command (Vite preview for production build)
      startServerCommand: 'npm run preview',
      // Wait for server to be ready
      startServerReadyPattern: 'ready',
      startServerReadyTimeout: 30000,
      // Chrome settings
      settings: {
        // Use desktop viewport for dashboard testing
        preset: 'desktop',
        // Additional Chrome flags
        chromeFlags: '--no-sandbox --disable-gpu --headless',
      },
    },
    assert: {
      // Performance budget assertions
      assertions: {
        // Overall performance score
        'categories:performance': ['error', { minScore: 0.9 }],
        'categories:accessibility': ['warn', { minScore: 0.9 }],
        'categories:best-practices': ['warn', { minScore: 0.9 }],

        // Core Web Vitals - Story 5.8 AC#1 targets
        'first-contentful-paint': ['error', { maxNumericValue: 1500 }], // < 1.5s
        'interactive': ['error', { maxNumericValue: 3000 }], // TTI < 3s
        'speed-index': ['warn', { maxNumericValue: 2500 }],
        'largest-contentful-paint': ['error', { maxNumericValue: 2500 }], // LCP < 2.5s
        'cumulative-layout-shift': ['error', { maxNumericValue: 0.1 }], // CLS < 0.1
        'total-blocking-time': ['warn', { maxNumericValue: 300 }], // TBT < 300ms

        // Resource size budgets
        'resource-summary:script:size': ['warn', { maxNumericValue: 500000 }], // JS < 500KB
        'resource-summary:stylesheet:size': ['warn', { maxNumericValue: 100000 }], // CSS < 100KB
        'resource-summary:total:size': ['warn', { maxNumericValue: 1000000 }], // Total < 1MB

        // Specific audits
        'uses-rel-preconnect': 'warn',
        'uses-responsive-images': 'warn',
        'offscreen-images': 'warn',
        'render-blocking-resources': 'warn',
        'unused-javascript': 'warn',
        'unused-css-rules': 'warn',
        'modern-image-formats': 'warn',
        'efficient-animated-content': 'warn',
      },
    },
    upload: {
      // Target for CI uploads (options: temporary, lhci, filesystem)
      target: 'temporary',
      // Alternative: save to filesystem for local analysis
      // target: 'filesystem',
      // outputDir: '.lighthouseci',
    },
    server: {
      // LHCI server configuration (if using dedicated server)
      // baseUrl: 'https://your-lhci-server.example.com/',
    },
  },
}
