import axios from 'axios';

import router from '@/router';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1'

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

/** Paths where Bearer must not be sent (OAuth password / register). */
function isPublicAuthRequest(url: string | undefined): boolean {
  if (!url) return false
  const [path = ''] = url.split('?')
  return (
    path.includes('/auth/login')
    || path.includes('/auth/register')
  )
}

// Add auth token and organization context to requests
apiClient.interceptors.request.use((config) => {
  if (!isPublicAuthRequest(config.url)) {
    const token = localStorage.getItem('auth_token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
  } else {
    // Axios 1.x: avoid sending stale Bearer with OAuth login (401 would clear the new session)
    config.headers.delete('Authorization')
  }

  // Add organization context for Super Admin org switching
  const currentOrgId = localStorage.getItem('current_org_id')
  if (currentOrgId && !config.headers.has('X-Organization-Id')) {
    config.headers.set('X-Organization-Id', currentOrgId)
  }

  return config
})

function clearAuthStorage(): void {
  localStorage.removeItem('auth_token')
  localStorage.removeItem('refresh_token')
  localStorage.removeItem('user_info')
  localStorage.removeItem('current_org_id')
}

// Handle auth errors: avoid full page reload; only logout when a Bearer request was rejected
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status
    const cfg = error.config as { skipAuthRedirect?: boolean; url?: string; headers?: { Authorization?: string } }
    if (status !== 401) {
      return Promise.reject(error)
    }
    if (cfg?.skipAuthRedirect) {
      return Promise.reject(error)
    }
    if (isPublicAuthRequest(cfg?.url)) {
      return Promise.reject(error)
    }
    const hadBearer = Boolean(
      cfg?.headers?.Authorization
        && String(cfg.headers.Authorization).startsWith('Bearer '),
    )
    if (!hadBearer) {
      return Promise.reject(error)
    }
    clearAuthStorage()
    if (router.currentRoute.value.path !== '/login') {
      router.replace({ path: '/login', query: { redirect: router.currentRoute.value.fullPath } })
    }
    return Promise.reject(error)
  },
)

export default apiClient
