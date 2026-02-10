const SCORE_CONFIG = {
  High: { color: '#16A34A', bgColor: 'bg-green-50', textColor: 'text-green-700', ringColor: '#16A34A' },
  Medium: { color: '#D97706', bgColor: 'bg-amber-50', textColor: 'text-amber-700', ringColor: '#D97706' },
  Low: { color: '#DC2626', bgColor: 'bg-red-50', textColor: 'text-red-700', ringColor: '#DC2626' },
}

function CircularGauge({ score, rating }) {
  const config = SCORE_CONFIG[rating] || SCORE_CONFIG.Medium
  const radius = 60
  const circumference = 2 * Math.PI * radius
  const offset = circumference - (score / 100) * circumference

  return (
    <div className="relative w-40 h-40 mx-auto">
      <svg className="w-full h-full -rotate-90" viewBox="0 0 140 140">
        <circle cx="70" cy="70" r={radius} fill="none" stroke="#E5E7EB" strokeWidth="10" />
        <circle
          cx="70" cy="70" r={radius} fill="none"
          stroke={config.ringColor} strokeWidth="10"
          strokeDasharray={circumference} strokeDashoffset={offset}
          strokeLinecap="round"
          className="transition-all duration-1000"
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-3xl font-bold" style={{ color: config.color }}>{score}</span>
        <span className="text-xs text-gray-500">/ 100</span>
      </div>
    </div>
  )
}

export default function ScoreCard({ result }) {
  const config = SCORE_CONFIG[result.overall_rating] || SCORE_CONFIG.Medium

  return (
    <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6">
      <div className="flex flex-col md:flex-row items-center gap-6">
        {/* Gauge */}
        <div className="shrink-0">
          <CircularGauge score={result.overall_score} rating={result.overall_rating} />
          <p className={`text-center mt-2 text-sm font-semibold ${config.textColor}`}>
            {result.overall_rating} Quality
          </p>
        </div>

        {/* Stats */}
        <div className="flex-1 w-full">
          <div className="grid grid-cols-3 gap-4 mb-4">
            <div className="bg-gray-50 rounded-lg p-4 text-center">
              <p className="text-2xl font-bold text-gray-800">{result.total_records.toLocaleString()}</p>
              <p className="text-xs text-gray-500 mt-1">Records Analyzed</p>
            </div>
            <div className="bg-gray-50 rounded-lg p-4 text-center">
              <p className="text-2xl font-bold text-amber-600">{result.total_issues.toLocaleString()}</p>
              <p className="text-xs text-gray-500 mt-1">Issues Found</p>
            </div>
            <div className="bg-gray-50 rounded-lg p-4 text-center">
              <p className="text-2xl font-bold text-red-600">{result.critical_issues}</p>
              <p className="text-xs text-gray-500 mt-1">Critical Issues</p>
            </div>
          </div>
          <p className="text-sm text-gray-500">
            Analysis completed in {result.duration_seconds}s. {result.pass_rate}% of records passed all quality checks.
          </p>
        </div>
      </div>
    </div>
  )
}
