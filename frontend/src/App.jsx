import { useState, useEffect, useCallback } from 'react'
import { Routes, Route, useNavigate, useSearchParams, Link } from 'react-router-dom'
import Sidebar from './components/Sidebar'
import MainPanel from './components/MainPanel'
import ProtectedRoute from './components/ProtectedRoute'
import { AuthProvider, useAuth } from './contexts/AuthContext'
import { TenantProvider } from './contexts/TenantContext'
import LoginPage from './pages/LoginPage'
import RegisterPage from './pages/RegisterPage'
import ForgotPasswordPage from './pages/ForgotPasswordPage'
import ResetPasswordPage from './pages/ResetPasswordPage'
import AdminPage from './pages/AdminPage'
import AccountPage from './pages/AccountPage'
import { listProjects, createProject, deleteProject, getProject, renameProject } from './api'

import Logo from "./assets/illuminis_logo.png"

function UserMenu() {
  const { user, logout, isAdmin } = useAuth()
  const [open, setOpen] = useState(false)
  const navigate = useNavigate()

  if (!user) return null

  const fullName = `${user.first_name} ${user.last_name}`.trim()
  const initials = ((user.first_name?.[0] || '') + (user.last_name?.[0] || '')).toUpperCase() || 'U'
  const avatarBg = user.avatar_color || '#2563EB'

  return (
    <div className="relative">
      <button
        onClick={() => setOpen(!open)}
        className="w-8 h-8 rounded-full text-white text-xs font-semibold flex items-center justify-center hover:opacity-90 transition-opacity overflow-hidden"
        style={!user.avatar_url ? { backgroundColor: avatarBg } : undefined}
        title={fullName}
      >
        {user.avatar_url ? (
          <img src={user.avatar_url} alt="Avatar" className="w-full h-full object-cover" />
        ) : (
          initials
        )}
      </button>
      {open && (
        <>
          <div className="fixed inset-0 z-10" onClick={() => setOpen(false)} />
          <div className="absolute right-0 top-10 z-20 w-56 bg-white rounded-lg border border-gray-200 shadow-lg py-1">
            <div className="px-4 py-3 border-b border-gray-100">
              <p className="text-sm font-medium text-gray-800">{fullName}</p>
              <p className="text-xs text-gray-500">{user.email}</p>
              <span className="inline-block mt-1 text-[10px] font-medium px-1.5 py-0.5 rounded-full bg-blue-50 text-blue-600 capitalize">
                {user.role.replace('_', ' ')}
              </span>
            </div>
            <button
              onClick={() => { setOpen(false); navigate('/account') }}
              className="w-full text-left px-4 py-2 text-sm text-gray-700 hover:bg-gray-50"
            >
              Account
            </button>
            {isAdmin && (
              <button
                onClick={() => { setOpen(false); navigate('/admin') }}
                className="w-full text-left px-4 py-2 text-sm text-gray-700 hover:bg-gray-50"
              >
                Admin Panel
              </button>
            )}
            <button
              onClick={async () => { setOpen(false); await logout(); navigate('/login') }}
              className="w-full text-left px-4 py-2 text-sm text-red-600 hover:bg-gray-50"
            >
              Sign Out
            </button>
          </div>
        </>
      )}
    </div>
  )
}

function Dashboard() {
  const [projects, setProjects] = useState([])
  const [selectedProjectId, setSelectedProjectId] = useState(null)
  const [selectedProject, setSelectedProject] = useState(null)
  const [searchParams, setSearchParams] = useSearchParams()

  const fetchProjects = useCallback(async () => {
    try {
      const data = await listProjects()
      setProjects(data)
    } catch (err) {
      console.error('Failed to fetch projects:', err)
    }
  }, [])

  useEffect(() => { fetchProjects() }, [fetchProjects])

  // Deep link: auto-select project from ?project=<id> query param
  useEffect(() => {
    const projectId = searchParams.get('project')
    if (projectId) {
      setSelectedProjectId(projectId)
      refreshSelectedProject(projectId)
      setSearchParams({}, { replace: true })
    }
  }, []) // eslint-disable-line react-hooks/exhaustive-deps

  const refreshSelectedProject = useCallback(async (id) => {
    if (!id) return
    try {
      const data = await getProject(id)
      setSelectedProject(data)
      fetchProjects()
    } catch (err) {
      console.error('Failed to refresh project:', err)
    }
  }, [fetchProjects])

  const handleCreate = async (name) => {
    try {
      const proj = await createProject(name)
      await fetchProjects()
      setSelectedProjectId(proj.id)
      setSelectedProject(proj)
    } catch (err) {
      console.error('Failed to create project:', err)
    }
  }

  const handleDelete = async (id) => {
    try {
      await deleteProject(id)
      if (selectedProjectId === id) {
        setSelectedProjectId(null)
        setSelectedProject(null)
      }
      await fetchProjects()
    } catch (err) {
      console.error('Failed to delete project:', err)
    }
  }

  const handleRename = async (id, newName) => {
    try {
      await renameProject(id, newName)
      await fetchProjects()
      if (selectedProjectId === id) {
        await refreshSelectedProject(id)
      }
    } catch (err) {
      console.error('Failed to rename project:', err)
    }
  }

  const handleSelect = async (id) => {
    setSelectedProjectId(id)
    await refreshSelectedProject(id)
  }

  return (
    <div className="h-screen flex flex-col bg-white">
      {/* Header */}
      <header className="h-14 bg-white border-b border-gray-200 flex items-center justify-between px-6 shrink-0">
        <div className="flex items-center gap-3">
          <Link to="/" className="flex justify-center items-center h-[35px] w-fit">
            <img src={Logo} className="h-full w-full" alt="Illuminis" />
          </Link>
        </div>
        <UserMenu />
      </header>

      <div className="flex flex-1 overflow-hidden">
        <Sidebar
          projects={projects}
          selectedId={selectedProjectId}
          onSelect={handleSelect}
          onCreate={handleCreate}
          onDelete={handleDelete}
          onRename={handleRename}
        />
        <MainPanel
          project={selectedProject}
          onProjectUpdate={(id) => refreshSelectedProject(id)}
        />
      </div>
    </div>
  )
}

export default function App() {
  return (
    <TenantProvider>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />
          <Route path="/reset-password" element={<ResetPasswordPage />} />
          <Route
            path="/account"
            element={
              <ProtectedRoute>
                <AccountPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin"
            element={
              <ProtectedRoute requiredRole="admin">
                <AdminPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/"
            element={
              <ProtectedRoute>
                <Dashboard />
              </ProtectedRoute>
            }
          />
        </Routes>
      </AuthProvider>
    </TenantProvider>
  )
}
