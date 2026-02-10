import { useState, useRef, useCallback } from 'react'
import ProjectItem from './ProjectItem'

const STATUS_COLORS = {
  created: 'bg-gray-300',
  uploaded: 'bg-blue-400',
  analyzing: 'bg-blue-400 animate-pulse',
  complete: 'bg-blue-500',
  critical: 'bg-red-500',
}

const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition

const LOWERCASE_WORDS = new Set([
  'a', 'an', 'the', 'and', 'but', 'or', 'nor', 'for', 'yet', 'so',
  'at', 'by', 'in', 'of', 'on', 'to', 'up', 'as', 'is', 'it',
  'if', 'vs', 'via', 'per', 'with', 'from', 'into', 'over',
])

function toTitleCase(text) {
  return text
    .toLowerCase()
    .split(' ')
    .map((word, i) => {
      if (i === 0 || !LOWERCASE_WORDS.has(word)) {
        return word.charAt(0).toUpperCase() + word.slice(1)
      }
      return word
    })
    .join(' ')
}

export default function Sidebar({ projects, selectedId, onSelect, onCreate, onDelete, onRename }) {
  const [showInput, setShowInput] = useState(false)
  const [newName, setNewName] = useState('')
  const [isRecording, setIsRecording] = useState(false)
  const recognitionRef = useRef(null)

  const handleCreate = () => {
    const name = newName.trim()
    if (!name) return
    onCreate(name)
    setNewName('')
    setShowInput(false)
    stopRecording()
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter') handleCreate()
    if (e.key === 'Escape') { setShowInput(false); setNewName(''); stopRecording() }
  }

  const stopRecording = useCallback(() => {
    if (recognitionRef.current) {
      recognitionRef.current.stop()
      recognitionRef.current = null
    }
    setIsRecording(false)
  }, [])

  const toggleRecording = useCallback(() => {
    if (isRecording) {
      stopRecording()
      return
    }
    if (!SpeechRecognition) {
      alert('Speech recognition is not supported in this browser.')
      return
    }
    const recognition = new SpeechRecognition()
    recognition.lang = 'en-US'
    recognition.interimResults = false
    recognition.maxAlternatives = 1
    recognition.onresult = (event) => {
      const transcript = toTitleCase(event.results[0][0].transcript)
      setNewName((prev) => (prev ? prev + ' ' + transcript : transcript))
    }
    recognition.onend = () => {
      recognitionRef.current = null
      setIsRecording(false)
    }
    recognition.onerror = () => {
      recognitionRef.current = null
      setIsRecording(false)
    }
    recognitionRef.current = recognition
    recognition.start()
    setIsRecording(true)
  }, [isRecording, stopRecording])

  return (
    <aside className="w-[260px] bg-white border-r border-gray-200 flex flex-col shrink-0 overflow-hidden">
      {/* Header */}
      <div className="px-4 pt-5 pb-3 flex items-center justify-between">
        <h2 className="text-xs font-semibold uppercase tracking-wider text-gray-400">Projects</h2>
        <button
          onClick={() => setShowInput(true)}
          className="w-6 h-6 flex items-center justify-center text-white bg-blue-600 hover:bg-blue-700 rounded-full transition-colors"
          title="New project"
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
          </svg>
        </button>
      </div>

      {/* New project input */}
      {showInput && (
        <div className="px-4 pb-3">
          <div className="flex items-center gap-1.5">
            <input
              autoFocus
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Project name..."
              className="flex-1 min-w-0 px-3 py-1.5 text-sm bg-white border border-gray-300 rounded-md text-gray-800 placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            />
            <button
              onClick={toggleRecording}
              className={`shrink-0 w-7 h-7 flex items-center justify-center rounded-full transition-colors ${
                isRecording
                  ? 'bg-red-500 hover:bg-red-600 text-white'
                  : 'bg-gray-100 hover:bg-gray-200 text-gray-500'
              }`}
              title={isRecording ? 'Stop recording' : 'Speak project name'}
            >
              {isRecording ? (
                <svg className="w-3.5 h-3.5" fill="currentColor" viewBox="0 0 24 24">
                  <rect x="6" y="6" width="12" height="12" rx="2" />
                </svg>
              ) : (
                <svg className="w-3.5 h-3.5" fill="currentColor" viewBox="0 0 24 24">
                  <path d="M12 14c1.66 0 3-1.34 3-3V5c0-1.66-1.34-3-3-3S9 3.34 9 5v6c0 1.66 1.34 3 3 3z" />
                  <path d="M17 11c0 2.76-2.24 5-5 5s-5-2.24-5-5H5c0 3.53 2.61 6.43 6 6.92V21h2v-3.08c3.39-.49 6-3.39 6-6.92h-2z" />
                </svg>
              )}
            </button>
          </div>
          <div className="flex gap-2 mt-1.5">
            <button onClick={handleCreate} className="text-xs text-blue-600 hover:text-blue-700 font-medium">Create</button>
            <button onClick={() => { setShowInput(false); setNewName(''); stopRecording() }} className="text-xs text-gray-400 hover:text-gray-600">Cancel</button>
          </div>
        </div>
      )}

      {/* Project list */}
      <div className="flex-1 overflow-y-auto px-2 py-1">
        {projects.length === 0 && (
          <p className="text-xs text-gray-400 px-2 py-4 text-center">No projects yet. Create one to get started.</p>
        )}
        {projects.map((proj) => (
          <ProjectItem
            key={proj.id}
            project={proj}
            isSelected={proj.id === selectedId}
            statusColor={STATUS_COLORS[proj.status] || STATUS_COLORS.created}
            onSelect={() => onSelect(proj.id)}
            onDelete={() => onDelete(proj.id)}
            onRename={onRename}
          />
        ))}
      </div>

    </aside>
  )
}
