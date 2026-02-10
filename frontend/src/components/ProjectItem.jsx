import { useState, useRef, useEffect } from 'react'

const STATUS_LABELS = {
  created: { text: 'New', cls: 'bg-gray-100 text-gray-500' },
  uploaded: { text: 'Ready', cls: 'bg-blue-50 text-blue-600' },
  analyzing: { text: 'Analyzing', cls: 'bg-blue-50 text-blue-600' },
  complete: { text: 'Complete', cls: 'bg-blue-50 text-blue-600' },
  critical: { text: 'Critical', cls: 'bg-red-50 text-red-600' },
}

export default function ProjectItem({ project, isSelected, statusColor, onSelect, onDelete, onRename }) {
  const [showConfirm, setShowConfirm] = useState(false)
  const [isEditing, setIsEditing] = useState(false)
  const [editName, setEditName] = useState(project.name)
  const inputRef = useRef(null)
  const badge = STATUS_LABELS[project.status] || STATUS_LABELS.created

  const date = new Date(project.created_at).toLocaleDateString('en-US', {
    month: 'short', day: 'numeric', year: 'numeric'
  })

  useEffect(() => {
    if (isEditing && inputRef.current) {
      inputRef.current.focus()
      inputRef.current.select()
    }
  }, [isEditing])

  const handleRename = () => {
    const name = editName.trim()
    if (name && name !== project.name) {
      onRename(project.id, name)
    }
    setIsEditing(false)
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter') handleRename()
    if (e.key === 'Escape') { setIsEditing(false); setEditName(project.name) }
  }

  return (
    <div
      onClick={onSelect}
      className={`group flex items-start gap-3 px-3 py-2.5 rounded-lg cursor-pointer transition-colors mb-0.5 ${
        isSelected
          ? 'bg-blue-50 border border-blue-200'
          : 'hover:bg-gray-50 border border-transparent'
      }`}
    >
      <span className={`w-2 h-2 rounded-full shrink-0 mt-1.5 ${statusColor}`} />
      <div className="flex-1 min-w-0">
        {/* Row 1: Project name + action buttons */}
        <div className="flex items-center gap-1">
          {isEditing ? (
            <input
              ref={inputRef}
              value={editName}
              onChange={(e) => setEditName(e.target.value)}
              onKeyDown={handleKeyDown}
              onBlur={handleRename}
              onClick={(e) => e.stopPropagation()}
              className="flex-1 min-w-0 px-1.5 py-0.5 text-sm font-medium bg-white border border-blue-300 rounded text-gray-800 focus:outline-none focus:ring-1 focus:ring-blue-500"
            />
          ) : (
            <>
              <p className={`text-sm font-medium truncate flex-1 min-w-0 ${isSelected ? 'text-blue-900' : 'text-gray-800'}`}>
                {project.name}
              </p>
              {!showConfirm ? (
                <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity shrink-0">
                  <button
                    onClick={(e) => { e.stopPropagation(); setEditName(project.name); setIsEditing(true) }}
                    className="text-gray-300 hover:text-blue-500 transition-colors"
                    title="Rename project"
                  >
                    <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15.232 5.232l3.536 3.536m-2.036-5.036a2.5 2.5 0 113.536 3.536L6.5 21.036H3v-3.572L16.732 3.732z" />
                    </svg>
                  </button>
                  <button
                    onClick={(e) => { e.stopPropagation(); setShowConfirm(true) }}
                    className="text-gray-300 hover:text-red-500 transition-colors"
                    title="Delete project"
                  >
                    <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                    </svg>
                  </button>
                </div>
              ) : (
                <div className="flex gap-1 shrink-0" onClick={(e) => e.stopPropagation()}>
                  <button onClick={onDelete} className="text-xs font-medium text-red-500 hover:text-red-700">Yes</button>
                  <span className="text-xs text-gray-300">/</span>
                  <button onClick={() => setShowConfirm(false)} className="text-xs text-gray-400 hover:text-gray-600">No</button>
                </div>
              )}
            </>
          )}
        </div>
        {/* Row 2: Date + Status badge */}
        <div className="flex items-center justify-between mt-0.5">
          <p className="text-xs text-gray-400">{date}</p>
          <span className={`text-[10px] font-medium px-1.5 py-0.5 rounded-full shrink-0 ${badge.cls}`}>
            {badge.text}
          </span>
        </div>
      </div>
    </div>
  )
}
