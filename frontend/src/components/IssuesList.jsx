import { useState, useMemo } from 'react'

const SEVERITY_BG = {
  High: 'bg-red-100 text-red-700',
  Medium: 'bg-amber-100 text-amber-700',
  Low: 'bg-gray-100 text-gray-600',
}

const PAGE_SIZE = 20

export default function IssuesList({ issues }) {
  const [sortKey, setSortKey] = useState(null)
  const [sortDir, setSortDir] = useState('asc')
  const [filterSeverity, setFilterSeverity] = useState('')
  const [filterCategory, setFilterCategory] = useState('')
  const [page, setPage] = useState(0)

  // Extract unique values for filters
  const severities = useMemo(() => [...new Set(issues.map((i) => i.severity))], [issues])
  const categories = useMemo(() => [...new Set(issues.map((i) => i.category))].sort(), [issues])

  // Filter
  const filtered = useMemo(() => {
    let result = issues
    if (filterSeverity) result = result.filter((i) => i.severity === filterSeverity)
    if (filterCategory) result = result.filter((i) => i.category === filterCategory)
    return result
  }, [issues, filterSeverity, filterCategory])

  // Sort
  const sorted = useMemo(() => {
    if (!sortKey) return filtered
    return [...filtered].sort((a, b) => {
      const va = a[sortKey] || ''
      const vb = b[sortKey] || ''
      const cmp = typeof va === 'string' ? va.localeCompare(vb) : va - vb
      return sortDir === 'asc' ? cmp : -cmp
    })
  }, [filtered, sortKey, sortDir])

  // Paginate
  const totalPages = Math.ceil(sorted.length / PAGE_SIZE)
  const paginated = sorted.slice(page * PAGE_SIZE, (page + 1) * PAGE_SIZE)

  const handleSort = (key) => {
    if (sortKey === key) {
      setSortDir(sortDir === 'asc' ? 'desc' : 'asc')
    } else {
      setSortKey(key)
      setSortDir('asc')
    }
    setPage(0)
  }

  const handleFilterChange = () => setPage(0)

  const columns = [
    { key: 'severity', label: 'Severity' },
    { key: 'category', label: 'Category' },
    { key: 'anomaly_type', label: 'Anomaly Type' },
    { key: 'column_name', label: 'Column' },
    { key: 'row_range', label: 'Row Range' },
    { key: 'description', label: 'Description' },
    { key: 'recommendation', label: 'Recommendation' },
  ]

  const start = page * PAGE_SIZE + 1
  const end = Math.min((page + 1) * PAGE_SIZE, sorted.length)

  return (
    <div className="bg-white rounded-xl border border-gray-200 shadow-sm overflow-hidden">
      {/* Header with filters */}
      <div className="px-6 py-4 border-b border-gray-100 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-sm font-semibold text-gray-700">Detailed Issues</h3>
          <p className="text-xs text-gray-400 mt-0.5">
            Showing {start}–{end} of {sorted.length} issues
          </p>
        </div>
        <div className="flex items-center gap-3">
          <select
            value={filterSeverity}
            onChange={(e) => { setFilterSeverity(e.target.value); handleFilterChange() }}
            className="text-xs border border-gray-200 rounded-md px-2 py-1.5 text-gray-600 focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="">All Severities</option>
            {severities.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
          <select
            value={filterCategory}
            onChange={(e) => { setFilterCategory(e.target.value); handleFilterChange() }}
            className="text-xs border border-gray-200 rounded-md px-2 py-1.5 text-gray-600 focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option value="">All Categories</option>
            {categories.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
        </div>
      </div>

      {/* Table */}
      <div className="overflow-x-auto">
        <table className="w-full text-xs">
          <thead className="bg-gray-50">
            <tr>
              {columns.map((col) => (
                <th
                  key={col.key}
                  onClick={() => handleSort(col.key)}
                  className="text-left px-4 py-2.5 text-gray-500 font-medium cursor-pointer hover:text-gray-700 whitespace-nowrap select-none"
                >
                  {col.label}
                  {sortKey === col.key && (
                    <span className="ml-1">{sortDir === 'asc' ? '↑' : '↓'}</span>
                  )}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-50">
            {paginated.map((issue) => (
              <tr key={issue.id} className="hover:bg-gray-50">
                <td className="px-4 py-2.5">
                  <span className={`inline-block px-2 py-0.5 rounded-full text-[10px] font-medium ${SEVERITY_BG[issue.severity]}`}>
                    {issue.severity}
                  </span>
                </td>
                <td className="px-4 py-2.5 text-gray-700 whitespace-nowrap">{issue.category}</td>
                <td className="px-4 py-2.5 text-gray-600 whitespace-nowrap">{issue.anomaly_type}</td>
                <td className="px-4 py-2.5 text-gray-600 font-mono">{issue.column_name}</td>
                <td className="px-4 py-2.5 text-gray-500 whitespace-nowrap">{issue.row_range}</td>
                <td className="px-4 py-2.5 text-gray-600 max-w-[280px]">
                  <span title={issue.description} className="line-clamp-2">{issue.description}</span>
                </td>
                <td className="px-4 py-2.5 text-gray-500 max-w-[240px]">
                  <span title={issue.recommendation} className="line-clamp-2">{issue.recommendation}</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="px-6 py-3 border-t border-gray-100 flex items-center justify-between">
          <button
            onClick={() => setPage(Math.max(0, page - 1))}
            disabled={page === 0}
            className="text-xs text-blue-600 hover:text-blue-800 disabled:text-gray-300"
          >
            Previous
          </button>
          <span className="text-xs text-gray-500">
            Page {page + 1} of {totalPages}
          </span>
          <button
            onClick={() => setPage(Math.min(totalPages - 1, page + 1))}
            disabled={page >= totalPages - 1}
            className="text-xs text-blue-600 hover:text-blue-800 disabled:text-gray-300"
          >
            Next
          </button>
        </div>
      )}
    </div>
  )
}
