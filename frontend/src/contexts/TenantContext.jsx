import { createContext, useContext, useState, useEffect } from 'react'
import { resolveTenant, setTenantId } from '../api'

const TenantContext = createContext(null)

/**
 * Extract the tenant name from the current URL's subdomain.
 *
 * Examples:
 *   acme.datalens.com      → "acme"
 *   acme.app.datalens.com  → "acme"
 *   localhost               → "base-tenant" (dev default)
 *   127.0.0.1               → "base-tenant" (dev default)
 */
function getTenantFromSubdomain() {
  const hostname = window.location.hostname

  // Localhost / IP addresses → default to "base-tenant" for local dev
  if (hostname === 'localhost' || hostname === '127.0.0.1' || /^\d+\.\d+\.\d+\.\d+$/.test(hostname)) {
    return 'base-tenant'
  }

  const parts = hostname.split('.')
  // Need at least 3 parts for a subdomain (e.g. acme.datalens.com)
  if (parts.length < 3) {
    return null
  }

  // First part is the tenant subdomain
  const subdomain = parts[0]

  // Skip common non-tenant subdomains
  if (['www', 'app', 'api', 'admin'].includes(subdomain)) {
    return null
  }

  return subdomain
}

export function TenantProvider({ children }) {
  const [tenant, setTenant] = useState(null)
  const [tenantLoading, setTenantLoading] = useState(true)
  const [tenantError, setTenantError] = useState(null)

  useEffect(() => {
    const tenantName = getTenantFromSubdomain()

    resolveTenant(tenantName)
      .then((data) => {
        console.log('Tenant resolved:', data)
        setTenant(data)
        setTenantError(null)

        // Wire the tenant_id into the API layer so every subsequent
        // request includes the X-Tenant-ID header automatically.
        if (data?.tenant_id) {
          setTenantId(data.tenant_id)
        }
      })
      .catch((err) => {
        console.error('Failed to resolve tenant:', err)
        setTenantError(err.response?.data?.detail || 'Tenant not found')
      })
      .finally(() => setTenantLoading(false))
  }, [])

  return (
    <TenantContext.Provider value={{ tenant, tenantLoading, tenantError, getTenantFromSubdomain }}>
      {children}
    </TenantContext.Provider>
  )
}

export function useTenant() {
  const ctx = useContext(TenantContext)
  if (!ctx) throw new Error('useTenant must be used within TenantProvider')
  return ctx
}
