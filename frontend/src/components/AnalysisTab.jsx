import { useState, useEffect } from 'react'
import ScoreCard from './ScoreCard'
import AnomalyBreakdown from './AnomalyBreakdown'
import CategoryQuality from './CategoryQuality'
import IssuesList from './IssuesList'
import { exportPowerPoint, exportIssuesToExcel } from '../utils/exportReport'

const PROGRESS_STEPS = [
  { label: 'Loading uploaded datasets...', duration: 2000 },
  { label: 'Running statistical profiling...', duration: 4000 },
  { label: 'Detecting missing values and duplicates...', duration: 3000 },
  { label: 'Identifying outliers and anomalies...', duration: 3000 },
  { label: 'Checking format consistency...', duration: 2500 },
  { label: 'Classifying columns by category...', duration: 2000 },
  { label: 'Sending findings to AI analyst...', duration: 5000 },
  { label: 'Generating insights and recommendations...', duration: 8000 },
  { label: 'Finalizing report...', duration: 3000 },
]

function AnalyzingProgress({ sendEmail, onCancel }) {
  const [currentStep, setCurrentStep] = useState(0)
  const [elapsed, setElapsed] = useState(0)

  useEffect(() => {
    const interval = setInterval(() => {
      setElapsed((prev) => prev + 100)
    }, 100)
    return () => clearInterval(interval)
  }, [])

  useEffect(() => {
    let accumulated = 0
    for (let i = 0; i < PROGRESS_STEPS.length; i++) {
      accumulated += PROGRESS_STEPS[i].duration
      if (elapsed < accumulated) {
        setCurrentStep(i)
        return
      }
    }
    setCurrentStep(PROGRESS_STEPS.length - 1)
  }, [elapsed])

  const totalDuration = PROGRESS_STEPS.reduce((sum, s) => sum + s.duration, 0)
  const progressPct = Math.min(95, (elapsed / totalDuration) * 100)

  return (
    <div className="flex flex-col items-center justify-center py-20">
      {/* Animated rings */}
      <div className="relative w-28 h-28 mb-8">
        <div className="absolute inset-0 rounded-full border-4 border-gray-100" />
        <div
          className="absolute inset-0 rounded-full border-4 border-blue-500 border-t-transparent animate-spin"
          style={{ animationDuration: '1.2s' }}
        />
        <div
          className="absolute inset-2 rounded-full border-4 border-blue-300 border-b-transparent animate-spin"
          style={{ animationDuration: '1.8s', animationDirection: 'reverse' }}
        />
        <div className="absolute inset-0 flex items-center justify-center">
          <svg className="w-8 h-8 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9.75 3.104v5.714a2.25 2.25 0 01-.659 1.591L5 14.5M9.75 3.104c-.251.023-.501.05-.75.082m.75-.082a24.301 24.301 0 014.5 0m0 0v5.714c0 .597.237 1.17.659 1.591L19.8 15.3M14.25 3.104c.251.023.501.05.75.082M19.8 15.3l-1.57.393A9.065 9.065 0 0112 15a9.065 9.065 0 00-6.23.693L5 14.5m14.8.8l1.402 1.402c1.232 1.232.65 3.318-1.067 3.611A48.309 48.309 0 0112 21c-2.773 0-5.491-.235-8.135-.687-1.718-.293-2.3-2.379-1.067-3.61L5 14.5" />
          </svg>
        </div>
      </div>

      <h3 className="text-lg font-semibold text-gray-800 mb-2">Analyzing Your Data</h3>
      <p className="text-sm text-gray-500 mb-6">
        Our AI is profiling your datasets and generating insights
      </p>

      {/* Progress bar */}
      <div className="w-80 mb-4">
        <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
          <div
            className="h-full bg-blue-500 rounded-full transition-all duration-500 ease-out"
            style={{ width: `${progressPct}%` }}
          />
        </div>
      </div>

      {/* Current step */}
      <p className="text-sm text-blue-600 font-medium animate-pulse">
        {PROGRESS_STEPS[currentStep]?.label}
      </p>

      {/* Step indicators */}
      <div className="flex gap-1.5 mt-6">
        {PROGRESS_STEPS.map((_, i) => (
          <div
            key={i}
            className={`w-2 h-2 rounded-full transition-colors duration-300 ${
              i <= currentStep ? 'bg-blue-500' : 'bg-gray-200'
            }`}
          />
        ))}
      </div>

      <p className="text-xs text-gray-400 mt-6">
        This typically takes a couple of minutes
      </p>

      {sendEmail && (
        <div className="mt-4 w-80 bg-amber-50 border border-amber-200 rounded-lg px-4 py-3 text-center">
          <p className="text-xs text-amber-700">
            This analysis is estimated to take more than 5 minutes. You will receive an email when it is complete.
          </p>
        </div>
      )}

      {onCancel && (
        <button
          onClick={onCancel}
          className="mt-6 px-4 py-2 text-sm font-medium text-red-600 bg-white border border-red-200 rounded-lg hover:bg-red-50 transition-colors"
        >
          Cancel Analysis
        </button>
      )}
    </div>
  )
}

export default function AnalysisTab({ project, isAnalyzing, analysisError, projectName, estimatedSeconds, sendEmail, onCancel }) {
  const result = project?.analysis_result

  if (isAnalyzing) {
    return <AnalyzingProgress sendEmail={sendEmail} onCancel={onCancel} />
  }

  if (analysisError) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-center">
          <svg className="w-12 h-12 mx-auto mb-3 text-red-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M12 9v3.75m9-.75a9 9 0 11-18 0 9 9 0 0118 0zm-9 3.75h.008v.008H12v-.008z" />
          </svg>
          <p className="text-sm font-medium text-red-600">Analysis Failed</p>
          <p className="text-xs mt-1 text-gray-500">{analysisError}</p>
        </div>
      </div>
    )
  }

  if (!result) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-center text-gray-400">
          <svg className="w-12 h-12 mx-auto mb-3 text-gray-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
          </svg>
          <p className="text-sm font-medium">No analysis results yet</p>
          <p className="text-xs mt-1">Upload a file and run analysis to see results</p>
        </div>
      </div>
    )
  }

  const headline = result.headline
  const takeaways = result.key_takeaways || []
  const recommendations = result.recommendations || []

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      {/* Download buttons */}
      <div className="flex justify-end gap-2">
        <button
          onClick={() => exportPowerPoint(result, projectName || 'DataLens')}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-gray-600 bg-white border border-gray-200 rounded-lg hover:bg-gray-50 hover:text-gray-800 transition-colors shadow-sm"
          title="Download report as PowerPoint"
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
          </svg>
          PowerPoint
        </button>
        <button
          onClick={() => exportIssuesToExcel(result.issues || [], projectName || 'DataLens')}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-gray-600 bg-white border border-gray-200 rounded-lg hover:bg-gray-50 hover:text-gray-800 transition-colors shadow-sm"
          title="Download issues as Excel"
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
          </svg>
          Issues (Excel)
        </button>
      </div>

      {/* Headline */}
      {headline && (
        <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6">
          <h2 className="text-2xl font-bold text-gray-900 leading-tight">
            {headline}
          </h2>
          {result.summary && (
            <p className="mt-2 text-sm text-gray-600">{result.summary}</p>
          )}
        </div>
      )}

      {/* Key Takeaways & Recommendations */}
      {(takeaways.length > 0 || recommendations.length > 0) && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Key Takeaways */}
          {takeaways.length > 0 && (
            <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6">
              <h3 className="text-sm font-semibold text-gray-800 uppercase tracking-wide mb-4 flex items-center gap-2">
                <svg className="w-5 h-5 text-amber-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                Key Takeaways
              </h3>
              <ul className="space-y-3">
                {takeaways.map((item, i) => (
                  <li key={i} className="flex items-start gap-3">
                    <span className="mt-1 w-5 h-5 rounded-full bg-amber-100 text-amber-700 text-xs font-bold flex items-center justify-center shrink-0">
                      {i + 1}
                    </span>
                    <span className="text-sm text-gray-700 leading-relaxed">{item}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Recommendations */}
          {recommendations.length > 0 && (
            <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6">
              <h3 className="text-sm font-semibold text-gray-800 uppercase tracking-wide mb-4 flex items-center gap-2">
                <svg className="w-5 h-5 text-blue-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                Recommendations
              </h3>
              <ul className="space-y-3">
                {recommendations.map((item, i) => (
                  <li key={i} className="flex items-start gap-3">
                    <span className="mt-1 w-5 h-5 rounded-full bg-blue-100 text-blue-700 text-xs font-bold flex items-center justify-center shrink-0">
                      {i + 1}
                    </span>
                    <span className="text-sm text-gray-700 leading-relaxed">{item}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      <ScoreCard result={result} />
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <AnomalyBreakdown anomalies={result.anomaly_breakdown} totalIssues={result.total_issues} />
        <CategoryQuality categories={result.category_scores} />
      </div>
      <IssuesList issues={result.issues} />
    </div>
  )
}
