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

const SEVERITY_COLORS = {
  High: '#DC2626',
  Medium: '#D97706',
  Low: '#9CA3AF',
}

const SEVERITY_BG = {
  High: 'bg-red-100 text-red-700',
  Medium: 'bg-amber-100 text-amber-700',
  Low: 'bg-gray-100 text-gray-600',
}

export default function AnomalyBreakdown({ anomalies, totalIssues }) {
  const chartData = anomalies.map((a) => ({
    name: a.type,
    count: a.count,
    severity: a.severity,
  }))

  return (
    <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6">
      <h3 className="text-sm font-semibold text-gray-700 mb-4">Anomaly Type Breakdown</h3>

      {/* Chart */}
      <div className="h-[220px] mb-4">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={chartData} layout="vertical" margin={{ left: 10, right: 20, top: 5, bottom: 5 }}>
            <CartesianGrid strokeDasharray="3 3" horizontal={false} />
            <XAxis type="number" tick={{ fontSize: 11 }} />
            <YAxis dataKey="name" type="category" width={120} tick={{ fontSize: 11 }} />
            <Tooltip
              formatter={(value) => [value, 'Issues']}
              contentStyle={{ fontSize: 12, borderRadius: 8 }}
            />
            <Bar dataKey="count" radius={[0, 4, 4, 0]} barSize={16}>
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
              <th className="text-left py-2 text-gray-500 font-medium">Type</th>
              <th className="text-right py-2 text-gray-500 font-medium">Count</th>
              <th className="text-right py-2 text-gray-500 font-medium">% of Total</th>
              <th className="text-right py-2 text-gray-500 font-medium">Severity</th>
            </tr>
          </thead>
          <tbody>
            {anomalies.map((a) => (
              <tr key={a.type} className="border-b border-gray-50">
                <td className="py-2 text-gray-700">{a.type}</td>
                <td className="py-2 text-right text-gray-600">{a.count}</td>
                <td className="py-2 text-right text-gray-600">{a.percentage}%</td>
                <td className="py-2 text-right">
                  <span className={`inline-block px-2 py-0.5 rounded-full text-[10px] font-medium ${SEVERITY_BG[a.severity]}`}>
                    {a.severity}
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
