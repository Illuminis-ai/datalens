export default function FilePreview({ preview }) {
  if (!preview || !preview.preview_rows?.length) return null

  return (
    <div className="bg-white rounded-lg border border-gray-200 shadow-sm overflow-hidden">
      <div className="px-5 py-3 border-b border-gray-100">
        <h3 className="text-sm font-semibold text-gray-700">
          Data Preview
          <span className="ml-2 text-xs font-normal text-gray-400">
            Showing first {preview.preview_rows.length} of {preview.row_count.toLocaleString()} rows
          </span>
        </h3>
      </div>
      <div className="overflow-x-auto max-h-[400px] overflow-y-auto">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 sticky top-0">
            <tr>
              {preview.columns.map((col) => (
                <th key={col.name} className="px-4 py-2 text-left font-semibold text-gray-700 whitespace-nowrap border-b border-gray-200">
                  <div>{col.name}</div>
                  <div className="text-xs font-normal text-gray-400">{col.dtype}</div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {preview.preview_rows.map((row, idx) => (
              <tr key={idx} className="hover:bg-gray-50">
                {preview.columns.map((col) => (
                  <td key={col.name} className="px-4 py-2 text-gray-600 whitespace-nowrap max-w-[200px] truncate">
                    {row[col.name] !== null && row[col.name] !== undefined ? String(row[col.name]) : '—'}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
