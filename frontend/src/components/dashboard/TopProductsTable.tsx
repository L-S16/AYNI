/**
 * TopProductsTable Component
 * Story 5.4: Monthly Dashboard Frontend UI (Task 4)
 *
 * Table showing top 10 products by revenue for the month.
 * Columns: Rank (#), Product Name, Quantity Sold, Revenue, % of Total
 *
 * AC#3: Top Products Table
 */

import type { ProductPerformance } from '../../api/analytics'

interface TopProductsTableProps {
  /** Top products data (max 10) */
  products: ProductPerformance[]
}

/**
 * TopProductsTable displays the top selling products
 */
export function TopProductsTable({ products }: TopProductsTableProps) {
  // Empty state (AC#3 - Task 4.5)
  if (!products || products.length === 0) {
    return (
      <div className="text-center py-8">
        <svg className="w-12 h-12 text-gray-400 mx-auto mb-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M20 7l-8-4-8 4m16 0l-8 4m8-4v10l-8 4m0-10L4 7m8 4v10M4 7v10l8 4" />
        </svg>
        <p className="text-gray-500">Sin datos de productos</p>
      </div>
    )
  }

  // Sort by rank (should already be sorted, but ensure)
  const sortedProducts = [...products].sort((a, b) => a.rank - b.rank)

  return (
    <div className="overflow-x-auto">
      <table className="min-w-full">
        <thead>
          <tr className="border-b border-gray-200">
            <th className="py-3 px-4 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
              #
            </th>
            <th className="py-3 px-4 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
              Producto
            </th>
            <th className="py-3 px-4 text-right text-xs font-semibold text-gray-500 uppercase tracking-wider">
              Cantidad
            </th>
            <th className="py-3 px-4 text-right text-xs font-semibold text-gray-500 uppercase tracking-wider">
              Ingresos
            </th>
            <th className="py-3 px-4 text-right text-xs font-semibold text-gray-500 uppercase tracking-wider">
              % del Total
            </th>
          </tr>
        </thead>
        <tbody className="divide-y divide-gray-100">
          {sortedProducts.map((product) => (
            <ProductRow key={product.rank} product={product} />
          ))}
        </tbody>
      </table>

      {/* "Ver todos" placeholder link (AC#3 - Task 4.4) */}
      {products.length >= 10 && (
        <div className="mt-4 text-center">
          <button
            className="text-sky-600 hover:text-sky-700 text-sm font-medium transition-colors"
            onClick={() => {
              // TODO: Future enhancement - expand full product list
              console.log('Ver todos clicked - feature coming soon')
            }}
          >
            Ver todos los productos →
          </button>
        </div>
      )}
    </div>
  )
}

/**
 * Individual product row
 */
function ProductRow({ product }: { product: ProductPerformance }) {
  const {
    rank,
    product_name,
    quantity_sold,
    revenue_formatted,
    revenue_pct,
  } = product

  // Rank badge color based on position
  const rankColor = rank === 1
    ? 'bg-yellow-100 text-yellow-800 border-yellow-200' // Gold
    : rank === 2
    ? 'bg-gray-100 text-gray-700 border-gray-200' // Silver
    : rank === 3
    ? 'bg-orange-100 text-orange-800 border-orange-200' // Bronze
    : 'bg-gray-50 text-gray-600 border-gray-100'

  return (
    <tr className="hover:bg-gray-50 transition-colors">
      {/* Rank */}
      <td className="py-3 px-4">
        <span
          className={`inline-flex items-center justify-center w-7 h-7 rounded-full text-xs font-bold border ${rankColor}`}
        >
          {rank}
        </span>
      </td>

      {/* Product Name */}
      <td className="py-3 px-4">
        <span className="font-medium text-gray-900">{product_name}</span>
      </td>

      {/* Quantity Sold */}
      <td className="py-3 px-4 text-right">
        <span className="text-gray-700">
          {quantity_sold.toLocaleString('es-CL')}
        </span>
      </td>

      {/* Revenue (Chilean formatting) - AC#3 Task 4.3 */}
      <td className="py-3 px-4 text-right">
        <span className="font-semibold text-gray-900">{revenue_formatted}</span>
      </td>

      {/* % of Total */}
      <td className="py-3 px-4 text-right">
        <div className="flex items-center justify-end">
          {/* Percentage bar */}
          <div className="w-16 bg-gray-200 rounded-full h-1.5 mr-2 hidden sm:block">
            <div
              className="bg-sky-500 h-1.5 rounded-full"
              style={{ width: `${Math.min(revenue_pct, 100)}%` }}
            />
          </div>
          <span className="text-gray-600 text-sm whitespace-nowrap">
            {revenue_pct.toFixed(1).replace('.', ',')}%
          </span>
        </div>
      </td>
    </tr>
  )
}

export default TopProductsTable
