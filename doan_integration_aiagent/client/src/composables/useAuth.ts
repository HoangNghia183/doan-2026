import {
  computed,
  ref,
} from 'vue';

import apiClient from '@/services/api';

export interface User {
  id: string
  email: string
  full_name: string | null
  role: 'admin' | 'tenant_admin' | 'staff'
  organization_id: string
  organization_name?: string | null
  is_active: boolean
  created_at: string
}

export interface Organization {
  id: string
  name: string
  slug: string
  created_at: string
  updated_at: string
  user_count?: number
}

const currentUser = ref<User | null>(null)
const currentOrgId = ref<string | null>(null)
const organizations = ref<Organization[]>([])
const loading = ref(false)

export function useAuth() {
  // Load user from localStorage or API
  const loadUser = async (): Promise<User | null> => {
    // Try localStorage first
    const stored = localStorage.getItem('user_info')
    if (stored) {
      try {
        const user = JSON.parse(stored)
        currentUser.value = user
        // Also load org_id from storage
        currentOrgId.value = user.role === 'admin'
          ? localStorage.getItem('current_org_id') || user.organization_id
          : user.organization_id
        if (user.role === 'admin' || Object.prototype.hasOwnProperty.call(user, 'organization_name')) return user
      } catch {
        // Invalid JSON, continue to API
      }
    }

    // Fetch from API
    loading.value = true
    try {
      const response = await apiClient.get('/auth/me')
      currentUser.value = response.data
      localStorage.setItem('user_info', JSON.stringify(response.data))
      // Set default org_id
      if (!currentOrgId.value) {
        currentOrgId.value = response.data.organization_id
        localStorage.setItem('current_org_id', response.data.organization_id)
      }
      return response.data
    } catch (error) {
      console.error('Failed to load user:', error)
      currentUser.value = null
      return null
    } finally {
      loading.value = false
    }
  }

  // Load organizations (for Admin)
  const loadOrganizations = async (): Promise<Organization[]> => {
    if (currentUser.value?.role !== 'admin') {
      return []
    }

    try {
      const response = await apiClient.get('/organizations')
      organizations.value = response.data.organizations
      return response.data.organizations
    } catch (error) {
      console.error('Failed to load organizations:', error)
      return []
    }
  }

  // Switch organization (Admin only)
  const switchOrganization = (orgId: string, redirectPath?: string) => {
    if (currentUser.value?.role !== 'admin') return
    currentOrgId.value = orgId
    localStorage.setItem('current_org_id', orgId)
    if (redirectPath) {
      window.location.assign(redirectPath)
      return
    }
    // Trigger page reload to refresh all data
    window.location.reload()
  }

  // Get current organization
  const currentOrganization = computed(() => {
    return organizations.value.find((org) => org.id === currentOrgId.value) || null
  })

  // Clear user (on logout)
  const clearUser = () => {
    currentUser.value = null
    currentOrgId.value = null
    organizations.value = []
    localStorage.removeItem('user_info')
    localStorage.removeItem('auth_token')
    localStorage.removeItem('refresh_token')
    localStorage.removeItem('current_org_id')
  }

  // Check if user is admin (owner who manages all orgs)
  const isAdmin = computed(() => {
    return currentUser.value?.role === 'admin'
  })
  const isTenantAdmin = computed(() => isAdmin.value || currentUser.value?.role === 'tenant_admin')

  // Check if user is staff
  const isStaff = computed(() => {
    return currentUser.value?.role === 'staff'
  })

  // Get user display name
  const displayName = computed(() => {
    if (!currentUser.value) return 'Người dùng'
    return currentUser.value.full_name || currentUser.value.email
  })

  // Get user role label
  const roleLabel = computed(() => {
    if (!currentUser.value) return 'Người dùng'
    if (currentUser.value.role === 'admin') return 'Quản trị viên'
    return currentUser.value.role === 'tenant_admin' ? 'Khách thuê' : 'Nhân viên'
  })

  return {
    currentUser: computed(() => currentUser.value),
    currentOrgId: computed(() => currentOrgId.value),
    currentOrganization,
    organizations: computed(() => organizations.value),
    loading: computed(() => loading.value),
    isAdmin,
    isTenantAdmin,
    isStaff,
    displayName,
    roleLabel,
    loadUser,
    loadOrganizations,
    switchOrganization,
    clearUser,
  }
}
