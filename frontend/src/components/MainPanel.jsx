import { useState, useEffect, useRef } from 'react'
import UploadTab from './UploadTab'
import AnalysisTab from './AnalysisTab'
import { runAnalysis, getAnalysisStatus, cancelAnalysis } from '../api'

export default function MainPanel({ project, onProjectUpdate }) {
  const [activeTab, setActiveTab] = useState('upload')
  const [isAnalyzing, setIsAnalyzing] = useState(false)
  const [analysisError, setAnalysisError] = useState(null)
  const [estimatedSeconds, setEstimatedSeconds] = useState(0)
  const [sendEmail, setSendEmail] = useState(false)
  const pollRef = useRef(null)

  // Clean up polling on unmount or project change
  useEffect(() => {
    return () => {
      if (pollRef.current) clearInterval(pollRef.current)
    }
  }, [])

  // Stop polling when project changes
  useEffect(() => {
    if (pollRef.current) {
      clearInterval(pollRef.current)
      pollRef.current = null
    }
    setIsAnalyzing(false)
    setAnalysisError(null)
    setEstimatedSeconds(0)
    setSendEmail(false)
  }, [project?.id])

  // Resume analyzing state if project is currently analyzing
  useEffect(() => {
    if (project?.status === 'analyzing' && !isAnalyzing) {
      setIsAnalyzing(true)
      setActiveTab('analysis')
      startPolling(project.id)
    }
  }, [project?.id, project?.status])

  const startPolling = (projectId) => {
    if (pollRef.current) clearInterval(pollRef.current)

    pollRef.current = setInterval(async () => {
      try {
        const status = await getAnalysisStatus(projectId)

        if (status.estimated_seconds) {
          setEstimatedSeconds(status.estimated_seconds)
        }

        if (status.status === 'complete') {
          clearInterval(pollRef.current)
          pollRef.current = null
          setIsAnalyzing(false)
          await onProjectUpdate(projectId)
        } else if (status.status === 'failed') {
          clearInterval(pollRef.current)
          pollRef.current = null
          setAnalysisError(status.error || 'Analysis failed. Please try again.')
          setIsAnalyzing(false)
          await onProjectUpdate(projectId)
        } else if (status.status === 'cancelled') {
          clearInterval(pollRef.current)
          pollRef.current = null
          setIsAnalyzing(false)
          await onProjectUpdate(projectId)
        }
      } catch (err) {
        console.error('Status poll failed:', err)
      }
    }, 3000)
  }

  const handleRunAnalysis = async () => {
    setIsAnalyzing(true)
    setAnalysisError(null)
    setActiveTab('analysis')
    try {
      const response = await runAnalysis(project.id)
      setEstimatedSeconds(response.estimated_seconds || 0)
      setSendEmail(response.send_email || false)
      startPolling(project.id)
    } catch (err) {
      setAnalysisError(err.response?.data?.detail || 'Failed to start analysis.')
      setIsAnalyzing(false)
    }
  }

  const handleCancelAnalysis = async () => {
    try {
      await cancelAnalysis(project.id)
      if (pollRef.current) {
        clearInterval(pollRef.current)
        pollRef.current = null
      }
      setIsAnalyzing(false)
      await onProjectUpdate(project.id)
    } catch (err) {
      console.error('Failed to cancel:', err)
    }
  }

  if (!project) {
    return (
      <div className="flex-1 flex items-center justify-center bg-gray-50/50">
        <div className="text-center text-gray-400">
          <svg className="w-16 h-16 mx-auto mb-4 text-gray-200" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z" />
          </svg>
          <p className="text-base font-medium text-gray-500">Select a project</p>
          <p className="text-sm mt-1 text-gray-400">Choose a project from the sidebar or create a new one</p>
        </div>
      </div>
    )
  }

  const tabs = [
    { key: 'upload', label: 'Upload' },
    { key: 'analysis', label: 'Analysis' },
  ]

  return (
    <div className="flex-1 flex flex-col overflow-hidden bg-gray-50/50">
      {/* Tab bar */}
      <div className="flex flex-col border-b border-gray-200 bg-white px-6">

        <h2 className="text-left text-[32px] font-semibold text-black px-3 py-3">{project.name}</h2>

        <div className="flex w-full">
          {tabs.map((tab) => (
            <button
              key={tab.key}
              onClick={() => setActiveTab(tab.key)}
              className={`px-4 py-3 text-sm font-medium border-b-2 transition-colors ${
                activeTab === tab.key
                  ? 'text-blue-600 border-blue-600'
                  : 'text-gray-400 border-transparent hover:text-gray-600'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {/* Tab content */}
      <div className="flex-1 overflow-y-auto p-6">
        {activeTab === 'upload' && (
          <UploadTab
            project={project}
            onProjectUpdate={onProjectUpdate}
            onRunAnalysis={handleRunAnalysis}
            isAnalyzing={isAnalyzing}
          />
        )}
        {activeTab === 'analysis' && (
          <AnalysisTab
            project={project}
            isAnalyzing={isAnalyzing}
            analysisError={analysisError}
            projectName={project.name}
            estimatedSeconds={estimatedSeconds}
            sendEmail={sendEmail}
            onCancel={handleCancelAnalysis}
          />
        )}
      </div>
    </div>
  )
}
