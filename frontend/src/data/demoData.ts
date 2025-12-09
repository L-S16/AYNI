/**
 * Demo Data
 * Story 5.7: Dashboard Empty States & Error Handling (Task 2)
 *
 * Provides demo/sample data for the dashboard when in demo mode.
 * Used to showcase the dashboard to new users.
 *
 * AC#2: Demo Dashboard Option
 */

// Demo-specific types (simplified versions for demo mode display)
interface DemoLocation {
  location_id: number
  location_name: string
  revenue: number
  transactions: number
  avg_ticket: number
  has_data: boolean
  trend: number
}

interface DemoMonthlyData {
  month: number
  month_name: string
  revenue: number
  transactions: number
  has_data: boolean
}

interface DemoTopProduct {
  product_name: string
  quantity: number
  revenue: number
}

interface DemoDailyData {
  day: number
  date: string
  revenue: number
  transactions: number
  avg_ticket: number
  has_data: boolean
}

interface DemoCacheInfo {
  cached: boolean
  cache_key: string
}

interface DemoSummary {
  total_revenue: number
  total_transactions: number
  avg_transaction_value: number
  months_with_data?: number
  days_with_data?: number
  yoy_growth?: number
  mom_growth?: number
}

export interface DemoAnnualDashboardData {
  year: number
  company_id: number
  summary: DemoSummary
  monthly_data: DemoMonthlyData[]
  locations: DemoLocation[]
  cache_info: DemoCacheInfo
}

export interface DemoMonthlyDashboardData {
  year: number
  month: number
  month_name: string
  company_id: number
  summary: DemoSummary
  daily_data: DemoDailyData[]
  top_products: DemoTopProduct[]
  locations: DemoLocation[]
  cache_info: DemoCacheInfo
}

/**
 * Demo location data for annual dashboard
 */
const demoLocations = [
  {
    location_id: 1,
    location_name: 'Casa Matriz',
    revenue: 15450000,
    transactions: 3240,
    avg_ticket: 4768,
    has_data: true,
    trend: 5.2,
  },
  {
    location_id: 2,
    location_name: 'Sucursal Norte',
    revenue: 8920000,
    transactions: 1850,
    avg_ticket: 4822,
    has_data: true,
    trend: 3.1,
  },
  {
    location_id: 3,
    location_name: 'Sucursal Sur',
    revenue: 6780000,
    transactions: 1420,
    avg_ticket: 4775,
    has_data: true,
    trend: -1.5,
  },
]

/**
 * Demo monthly data for annual view
 */
const demoMonthlyData = [
  { month: 1, month_name: 'Enero', revenue: 2150000, transactions: 450, has_data: true },
  { month: 2, month_name: 'Febrero', revenue: 1980000, transactions: 410, has_data: true },
  { month: 3, month_name: 'Marzo', revenue: 2340000, transactions: 490, has_data: true },
  { month: 4, month_name: 'Abril', revenue: 2180000, transactions: 460, has_data: true },
  { month: 5, month_name: 'Mayo', revenue: 2410000, transactions: 510, has_data: true },
  { month: 6, month_name: 'Junio', revenue: 2650000, transactions: 540, has_data: true },
  { month: 7, month_name: 'Julio', revenue: 2780000, transactions: 580, has_data: true },
  { month: 8, month_name: 'Agosto', revenue: 2920000, transactions: 610, has_data: true },
  { month: 9, month_name: 'Septiembre', revenue: 2740000, transactions: 570, has_data: true },
  { month: 10, month_name: 'Octubre', revenue: 2890000, transactions: 600, has_data: true },
  { month: 11, month_name: 'Noviembre', revenue: 3150000, transactions: 660, has_data: true },
  { month: 12, month_name: 'Diciembre', revenue: 3560000, transactions: 740, has_data: true },
]

/**
 * Demo top products data
 */
const demoTopProducts = [
  { product_name: 'Café Americano', quantity: 1250, revenue: 3125000 },
  { product_name: 'Sandwich de Jamón', quantity: 890, revenue: 2670000 },
  { product_name: 'Cappuccino', quantity: 780, revenue: 2340000 },
  { product_name: 'Empanada de Queso', quantity: 650, revenue: 1300000 },
  { product_name: 'Jugo Natural', quantity: 540, revenue: 1350000 },
]

/**
 * Get demo annual dashboard data
 */
export function getDemoAnnualDashboard(year: number): DemoAnnualDashboardData {
  const currentDate = new Date()
  const currentMonth = year === currentDate.getFullYear() ? currentDate.getMonth() + 1 : 12

  // Filter monthly data up to current month
  const monthlyData = demoMonthlyData.slice(0, currentMonth)

  // Calculate totals
  const totalRevenue = monthlyData.reduce((sum, m) => sum + m.revenue, 0)
  const totalTransactions = monthlyData.reduce((sum, m) => sum + m.transactions, 0)

  return {
    year,
    company_id: 1,
    summary: {
      total_revenue: totalRevenue,
      total_transactions: totalTransactions,
      avg_transaction_value: Math.round(totalRevenue / totalTransactions),
      months_with_data: monthlyData.length,
      yoy_growth: 12.5,
    },
    monthly_data: monthlyData,
    locations: demoLocations,
    cache_info: {
      cached: false,
      cache_key: 'demo',
    },
  }
}

/**
 * Demo daily data for monthly dashboard
 */
function generateDemoDailyData(year: number, month: number): Array<{
  day: number
  date: string
  revenue: number
  transactions: number
  avg_ticket: number
  has_data: boolean
}> {
  const daysInMonth = new Date(year, month, 0).getDate()
  const dailyData = []

  for (let day = 1; day <= daysInMonth; day++) {
    const date = `${year}-${String(month).padStart(2, '0')}-${String(day).padStart(2, '0')}`
    // Generate realistic daily variance
    const baseRevenue = 85000 + Math.random() * 40000
    const transactions = 15 + Math.floor(Math.random() * 15)

    dailyData.push({
      day,
      date,
      revenue: Math.round(baseRevenue),
      transactions,
      avg_ticket: Math.round(baseRevenue / transactions),
      has_data: true,
    })
  }

  return dailyData
}

/**
 * Get demo monthly dashboard data
 */
export function getDemoMonthlyDashboard(year: number, month: number): DemoMonthlyDashboardData {
  const monthNames = [
    'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
    'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre',
  ]

  const dailyData = generateDemoDailyData(year, month)
  const totalRevenue = dailyData.reduce((sum, d) => sum + d.revenue, 0)
  const totalTransactions = dailyData.reduce((sum, d) => sum + d.transactions, 0)

  return {
    year,
    month,
    month_name: monthNames[month - 1],
    company_id: 1,
    summary: {
      total_revenue: totalRevenue,
      total_transactions: totalTransactions,
      avg_transaction_value: Math.round(totalRevenue / totalTransactions),
      days_with_data: dailyData.length,
      mom_growth: 5.3,
    },
    daily_data: dailyData,
    top_products: demoTopProducts,
    locations: demoLocations.map((loc) => ({
      ...loc,
      revenue: Math.round(loc.revenue / 12),
      transactions: Math.round(loc.transactions / 12),
    })),
    cache_info: {
      cached: false,
      cache_key: 'demo',
    },
  }
}

/**
 * Check if currently in demo mode (can be called outside React)
 */
export function isDemoModeActive(): boolean {
  if (typeof window === 'undefined') return false
  const params = new URLSearchParams(window.location.search)
  return params.get('demo') === 'true'
}
