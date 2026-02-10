import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

// Module-level tenant ID — set after tenant resolution
let _tenantId = null

export function setTenantId(tenantId) {
  _tenantId = tenantId
}

// Attach JWT token and X-Tenant-ID to every request
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('datalens_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  if (_tenantId) {
    config.headers['X-Tenant-ID'] = _tenantId
  }
  return config
})

// Redirect to login on 401
api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401 && !err.config.url?.startsWith('/auth/')) {
      localStorage.removeItem('datalens_token')
      window.location.href = '/login'
    }
    return Promise.reject(err)
  }
)

// ---- Tenant ----

export async function resolveTenant(tenantName, schema = 'data') {
  const { data } = await api.get('/tenant/resolve', {
    params: { tenant_name: tenantName, schema },
  })
  return data
}

// ---- Auth ----

export async function loginUser(email, password) {
  const { data } = await api.post('/auth/login', { email, password })
  return data
}

export async function registerUser({ firstName, lastName, email, company, jobTitle, jobFunction, password }) {
  const { data } = await api.post('/auth/register', {
    first_name: firstName,
    last_name: lastName,
    email, company,
    job_title: jobTitle || null,
    job_function: jobFunction || null,
    password,
  })
  return data
}

export async function forgotPassword(email) {
  const { data } = await api.post('/auth/forgot-password', { email })
  return data
}

export async function resetPassword(token, newPassword) {
  const { data } = await api.post('/auth/reset-password', { token, new_password: newPassword })
  return data
}

export async function logoutUser() {
  await api.post('/auth/logout')
}

export async function getMe() {
  const { data } = await api.get('/users/me')
  return data
}

// ---- Profile ----

export async function updateProfile(updates) {
  const { data } = await api.put('/users/me', updates)
  return data
}

export async function uploadAvatar(file) {
  const form = new FormData()
  form.append('file', file)
  const { data } = await api.post('/users/me/avatar', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data
}

export async function deleteAvatar() {
  const { data } = await api.delete('/users/me/avatar')
  return data
}

export async function changePassword(currentPassword, newPassword) {
  const { data } = await api.post('/users/me/password', {
    current_password: currentPassword,
    new_password: newPassword,
  })
  return data
}

// ---- Users (Admin) ----

export async function adminCreateUser(userData) {
  const { data } = await api.post('/users', userData)
  return data
}

export async function listUsers() {
  const { data } = await api.get('/users')
  return data
}

export async function updateUser(userId, updates) {
  const { data } = await api.put(`/users/${userId}`, updates)
  return data
}

export async function deleteUser(userId) {
  const { data } = await api.delete(`/users/${userId}`)
  return data
}

// ---- Settings (Admin) ----

export async function getSettings() {
  const { data } = await api.get('/settings')
  return data
}

export async function updateSettings(updates) {
  const { data } = await api.put('/settings', updates)
  return data
}

// ---- Projects ----

export async function listProjects() {
  const { data } = await api.get('/projects')
  return data
}

export async function createProject(name) {
  const { data } = await api.post('/projects', { name })
  return data
}

export async function getProject(id) {
  const { data } = await api.get(`/projects/${id}`)
  return data
}

export async function renameProject(id, name) {
  const { data } = await api.put(`/projects/${id}`, { name })
  return data
}

export async function deleteProject(id) {
  const { data } = await api.delete(`/projects/${id}`)
  return data
}

export async function uploadFile(projectId, file) {
  const form = new FormData()
  form.append('file', file)
  const { data } = await api.post(`/projects/${projectId}/upload`, form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data
}

export async function removeFile(projectId, fileId) {
  const { data } = await api.delete(`/projects/${projectId}/files/${fileId}`)
  return data
}

export async function runAnalysis(projectId) {
  const { data } = await api.post(`/projects/${projectId}/analyze`)
  return data
}

export async function getAnalysisStatus(projectId) {
  const { data } = await api.get(`/projects/${projectId}/analyze/status`)
  return data
}

export async function cancelAnalysis(projectId) {
  const { data } = await api.post(`/projects/${projectId}/analyze/cancel`)
  return data
}

export async function getAnalysis(projectId) {
  const { data } = await api.get(`/projects/${projectId}/analysis`)
  return data
}
