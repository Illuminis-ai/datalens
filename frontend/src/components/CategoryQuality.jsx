import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts'

const BAR_COLORS = [
  '#2563EB', // blue
  '#16A34A', // green
  '#CA8A04', // gold
  '#EA580C', // orange
  '#9333EA', // purple
  '#0D9488', // teal
  '#6B7280', // gray
]

function ratingBadge(rating) {
  const cls = {
    High: 'bg-green-100 text-green-700',
    Medium: 'bg-amber-100 text-amber-700',
    Low: 'bg-red-100 text-red-700',
  }
  return cls[rating] || cls.Medium
}

export default function CategoryQuality({ categories }) {
  const chartData = categories.map((c) => ({
    name: c.category.length > 18 ? c.category.slice(0, 16) + '...' : c.category,
    fullName: c.category,
    score: c.score,
  }))

  return (
    <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6">
      <h3 className="text-sm font-semibold text-gray-700 mb-4">Data Category Quality</h3>

      {/* Chart */}
      <div className="h-[220px] mb-4">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={chartData} margin={{ left: 10, right: 20, top: 5, bottom: 5 }}>
            <CartesianGrid strokeDasharray="3 3" vertical={false} />
            <XAxis dataKey="name" tick={{ fontSize: 10 }} angle={-20} textAnchor="end" height={50} />
            <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
            <Tooltip
              formatter={(value, name, props) => [value, 'Quality Score']}
              labelFormatter={(label, payload) => payload?.[0]?.payload?.fullName || label}
              contentStyle={{ fontSize: 12, borderRadius: 8 }}
            />
            <Bar dataKey="score" radius={[4, 4, 0, 0]} barSize={24}>
              {chartData.map((entry, idx) => (
                <Cell key={idx} fill={BAR_COLORS[idx % BAR_COLORS.length]} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Table */}
      <div className="overflow-x-auto">
        <table className="w-full text-xs">
          <thead>
            <tr className="border-b border-gray-100">
              <th className="text-left py-2 text-gray-500 font-medium">Category</th>
              <th className="text-right py-2 text-gray-500 font-medium">Score</th>
              <th className="text-right py-2 text-gray-500 font-medium">Records</th>
              <th className="text-right py-2 text-gray-500 font-medium">Issues</th>
              <th className="text-right py-2 text-gray-500 font-medium">Top Issue</th>
              <th className="text-right py-2 text-gray-500 font-medium">Trend</th>
            </tr>
          </thead>
          <tbody>
            {categories.map((c) => (
              <tr key={c.category} className="border-b border-gray-50">
                <td className="py-2 text-gray-700 font-medium">{c.category}</td>
                <td className="py-2 text-right">
                  <span className={`inline-block px-2 py-0.5 rounded-full text-[10px] font-medium ${ratingBadge(c.rating)}`}>
                    {c.score}
                  </span>
                </td>
                <td className="py-2 text-right text-gray-600">{c.record_count.toLocaleString()}</td>
                <td className="py-2 text-right text-gray-600">{c.issue_count}</td>
                <td className="py-2 text-right text-gray-500">{c.top_issue}</td>
                <td className="py-2 text-right">
                  <span className={c.trend === 'improving' ? 'text-green-600' : 'text-red-500'}>
                    {c.trend === 'improving' ? '↑' : '↓'}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
