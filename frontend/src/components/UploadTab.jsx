import { useState, useRef, useEffect } from 'react'
import { uploadFile, removeFile } from '../api'
import FilePreview from './FilePreview'

export default function UploadTab({ project, onProjectUpdate, onRunAnalysis, isAnalyzing }) {
  const [isUploading, setIsUploading] = useState(false)
  const [error, setError] = useState(null)
  const [dragOver, setDragOver] = useState(false)
  const [previewFileId, setPreviewFileId] = useState(null)
  const fileInputRef = useRef(null)

  const files = project.files || []
  const hasFiles = files.length > 0

  // Auto-select first file for preview when files change
  useEffect(() => {
    if (files.length > 0 && !files.find(f => f.file_id === previewFileId)) {
      setPreviewFileId(files[0].file_id)
    }
    if (files.length === 0) setPreviewFileId(null)
  }, [files])

  const selectedFile = files.find(f => f.file_id === previewFileId)

  const handleFile = async (file) => {
    if (!file) return
    const ext = file.name.split('.').pop().toLowerCase()
    if (!['csv', 'xlsx', 'xls'].includes(ext)) {
      setError('Unsupported file type. Please upload CSV or Excel files.')
      return
    }
    if (file.size > 50 * 1024 * 1024) {
      setError('File exceeds 50MB limit.')
      return
    }
    setError(null)
    setIsUploading(true)
    try {
      await uploadFile(project.id, file)
      await onProjectUpdate(project.id)
    } catch (err) {
      setError(err.response?.data?.detail || 'Upload failed. Please try again.')
    } finally {
      setIsUploading(false)
    }
  }

  const handleMultipleFiles = async (fileList) => {
    for (const file of fileList) {
      await handleFile(file)
    }
  }

  const handleDrop = (e) => {
    e.preventDefault()
    setDragOver(false)
    const droppedFiles = Array.from(e.dataTransfer.files)
    if (droppedFiles.length === 1) {
      handleFile(droppedFiles[0])
    } else {
      handleMultipleFiles(droppedFiles)
    }
  }

  const handleRemoveFile = async (fileId) => {
    try {
      await removeFile(project.id, fileId)
      await onProjectUpdate(project.id)
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to remove file.')
    }
  }

  const formatSize = (bytes) => {
    if (bytes < 1024) return bytes + ' B'
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Upload Area - always visible for adding more files */}
      <div
        onDragOver={(e) => { e.preventDefault(); setDragOver(true) }}
        onDragLeave={() => setDragOver(false)}
        onDrop={handleDrop}
        onClick={() => fileInputRef.current?.click()}
        className={`border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-colors ${
          dragOver
            ? 'border-blue-500 bg-blue-50'
            : 'border-gray-300 hover:border-gray-400 bg-white'
        } ${hasFiles ? 'py-6' : 'py-12'}`}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".csv,.xlsx,.xls"
          multiple
          className="hidden"
          onChange={(e) => {
            const selected = Array.from(e.target.files)
            if (selected.length === 1) {
              handleFile(selected[0])
            } else if (selected.length > 1) {
              handleMultipleFiles(selected)
            }
            e.target.value = ''
          }}
        />
        {isUploading ? (
          <div className="flex flex-col items-center gap-3">
            <div className="w-10 h-10 border-4 border-blue-500 border-t-transparent rounded-full animate-spin" />
            <p className="text-sm text-gray-500">Uploading and parsing file...</p>
          </div>
        ) : (
          <>
            <svg className={`${hasFiles ? 'w-8 h-8' : 'w-12 h-12'} mx-auto mb-3 text-gray-400`} fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
            </svg>
            <p className="text-gray-600 font-medium">
              {hasFiles ? 'Add more files' : 'Drag & drop CSV or Excel files here, or click to browse'}
            </p>
            <p className="text-sm text-gray-400 mt-1">Supported: .csv, .xlsx, .xls (max 50MB each)</p>
          </>
        )}
      </div>

      {/* Uploaded Files List */}
      {hasFiles && (
        <div className="space-y-3">          
          {/* {files.map((f) => (
            <div
              key={f.file_id}
              className="bg-white rounded-lg border border-gray-200 shadow-sm px-5 py-3 flex items-center justify-between"
            >
              <div className="flex items-center gap-4">
                <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
                  <svg className="w-5 h-5 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                  </svg>
                </div>
                <div>
                  <p className="text-sm font-medium text-gray-800">{f.file_name}</p>
                  <p className="text-xs text-gray-500">
                    {formatSize(f.file_preview.file_size_bytes)} · {f.file_preview.row_count.toLocaleString()} rows · {f.file_preview.column_count} columns
                  </p>
                </div>
              </div>
              <button
                onClick={(e) => { e.stopPropagation(); handleRemoveFile(f.file_id) }}
                className="text-xs text-red-500 hover:text-red-700"
              >
                Remove
              </button>
            </div>
          ))} */}

          <div className="flex justify-end">
              <button
                  onClick={onRunAnalysis}
                  disabled={isAnalyzing}
                  className="px-5 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-blue-400 text-white text-sm font-medium rounded-lg shadow-sm transition-colors flex items-center gap-2"
                >
                  {isAnalyzing ? (
                    <>
                      <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                      Running Analysis...
                    </>
                  ) : (
                    "Run Analysis"
                  )}
              </button>
            </div>

          <div className="flex items-center justify-between">
            <h3 className="text-sm font-medium text-gray-700">
              Uploaded Files ({files.length})
            </h3>
          </div>

          <div className="flex w-full overflow-x-auto items-center">
            {/* File Preview with selector tabs */}
            {files.length > 0 && (
              <div className="mt-2">
                {/* File selector tabs */}
                {files.length > 0 && (
                  <div className="flex gap-3 mb-3 overflow-x-auto pb-1">
                    {files.map((f) => (
                      <button
                        key={f.file_id}
                        onClick={() => setPreviewFileId(f.file_id)}
                        className={`relative pr-6 pl-3 py-1.5 text-sm font-medium rounded-md whitespace-nowrap transition-colors ${
                          previewFileId === f.file_id
                            ? 'bg-blue-100 text-blue-700 border border-blue-200'
                            : 'bg-gray-50 text-gray-500 border border-gray-200 hover:bg-gray-100'
                        }`}
                      >
                        {f.file_name}
                        <span
                          className="absolute -top-1.5 -right-1.5 flex items-center justify-center h-4 w-4 rounded-full border border-gray-300 bg-white text-gray-400 hover:text-red-500 hover:border-red-300 text-[10px] leading-none cursor-pointer mt-2 mr-2"
                          onClick={(e) => { e.stopPropagation(); handleRemoveFile(f.file_id) }}
                        >
                          &times;
                        </span>
                      </button>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
       

            <div className="flex w-full">
                {/* Selected file preview */}
                {selectedFile && (
                  <div className="flex flex-col w-full">
                    <h3 className="text-sm font-medium text-gray-700 mb-2">
                      {selectedFile.file_name} — {selectedFile.file_preview.row_count.toLocaleString()} rows, {selectedFile.file_preview.column_count} columns
                    </h3>
                    <FilePreview preview={selectedFile.file_preview} />
                  </div>
                )}
            </div>
            
          

        </div>
      )}

      {/* Error display */}
      {error && (
        <div className="bg-red-50 border border-red-200 rounded-lg px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}
    </div>
  )
}
