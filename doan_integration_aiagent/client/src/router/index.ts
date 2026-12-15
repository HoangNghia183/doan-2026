import { h } from 'vue';

import {
  createRouter,
  createWebHistory,
  RouterView,
} from 'vue-router';

const getStoredUserInfo = (): { role?: string } => {
  try {
    return JSON.parse(localStorage.getItem('user_info') || '{}');
  } catch {
    return {};
  }
};

const getStoredTenantId = (): string | null => {
  return localStorage.getItem('current_org_id');
};

const getAuthenticatedHome = (): string => {
  const userInfo = getStoredUserInfo();
  if (userInfo.role === 'admin' && !getStoredTenantId()) {
    return '/tenants';
  }
  return '/dashboard';
};

/** Default child of `/dashboard`: must not send non-admins to `/tenants` (admin-only) or navigation loops forever. */
const getDashboardIndexRedirect = (): string => {
  if (getStoredTenantId()) {
    return '/dashboard/conversations';
  }
  const userInfo = getStoredUserInfo();
  if (userInfo.role === 'admin') {
    return '/tenants';
  }
  return '/dashboard/conversations';
};

/** Staff may only access these dashboard paths (no products, KB, analytics, docs, admin settings). */
function isStaffAllowedDashboardPath(path: string): boolean {
  const p = path.replace(/\/$/, '') || '/dashboard';
  if (p === '/dashboard') return true;
  if (
    p === '/dashboard/settings/canned-responses'
    || p === '/dashboard/settings/profile'
  ) {
    return true;
  }
  if (p.startsWith('/dashboard/settings')) {
    return false;
  }
  const allowedMain = new Set([
    '/dashboard/conversations',
    '/dashboard/contacts',
    '/dashboard/customers',
    '/dashboard/orders',
    '/dashboard/staff-assistant',
  ]);
  return allowedMain.has(p);
}

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      redirect: () => getAuthenticatedHome(),
    },
    {
      path: '/login',
      name: 'login',
      component: () => import('../views/auth/index.vue'),
      meta: { guest: true },
    },
    {
      path: '/register',
      name: 'register',
      component: () => import('../views/auth/RegisterPage.vue'),
      meta: { guest: true },
    },
    {
      path: '/forgot-password',
      name: 'forgot-password',
      component: () => import('../views/auth/ForgotPasswordPage.vue'),
      meta: { guest: true },
    },
    {
      path: '/tenants',
      name: 'tenants',
      component: () => import('../views/tenants/index.vue'),
      meta: { requiresAuth: true, systemAdminOnly: true },
    },
    {
      path: '/dashboard',
      name: 'dashboard',
      component: () => import('../views/dashboard/index.vue'),
      meta: { requiresAuth: true },
      children: [
        {
          path: '',
          name: 'dashboard-home',
          redirect: () => getDashboardIndexRedirect(),
        },
        {
          path: ':page(.+\\.md)',
          redirect: (to) => ({
            path: `/dashboard/docs/${(to.params.page as string).replace(/\\.md$/i, '')}`,
          }),
        },
        {
          path: 'conversations',
          name: 'conversations',
          component: () => import('../views/conversations/index.vue'),
        },
        {
          path: 'customers',
          name: 'customers',
          component: () => import('../views/customers/index.vue'),
        },
        {
          path: 'contacts',
          name: 'contacts',
          component: () => import('../views/contacts/index.vue'),
        },
        {
          path: 'products',
          name: 'products',
          component: () => import('../views/products/index.vue'),
        },
        {
          path: 'orders',
          name: 'orders',
          component: () => import('../views/orders/index.vue'),
        },
        {
          path: 'products/:id',
          name: 'product-detail',
          component: () => import('../views/ProductDetailView.vue'),
        },
        {
          path: 'knowledge-base',
          name: 'knowledge-base',
          component: () => import('../views/knowledge-base/index.vue'),
        },
        {
          path: 'analytics',
          name: 'analytics',
          component: () => import('../views/analytics/index.vue'),
        },
        {
          path: 'staff-calendar',
          name: 'staff-calendar',
          component: () => import('../views/staff-calendar/index.vue'),
          meta: { staffModule: true },
        },
        {
          path: 'staff-assistant',
          name: 'staff-assistant',
          component: () => import('../views/staff-assistant/index.vue'),
        },
        {
          path: 'admin-assistant',
          name: 'admin-assistant',
          component: () => import('../views/admin-assistant/index.vue'),
          meta: { adminOnly: true },
        },
        {
          path: 'sync-dashboard',
          redirect: '/tenants',
        },
        {
          path: 'tax-calendar',
          redirect: '/dashboard',
        },
        {
          path: 'multi-org-analytics',
          redirect: '/tenants',
        },
        {
          path: 'staff-live-chat',
          name: 'staff-live-chat',
          component: () => import('../views/staff-live-chat/index.vue'),
        },
        {
          path: 'faq-suggestions',
          name: 'faq-suggestions',
          component: () => import('../views/faq-suggestions/index.vue'),
          meta: { adminOnly: true },
        },
        {
          path: 'leave-requests',
          name: 'leave-requests',
          component: () => import('../views/LeaveRequestView.vue'),
          meta: { staffModule: true },
        },
        {
          path: 'attendance',
          name: 'attendance',
          component: () => import('../views/attendance/index.vue'),
          meta: { staffModule: true },
        },
        {
          path: 'docs/:page?',
          name: 'docs',
          component: () => import('../views/docs/index.vue'),
          beforeEnter(to, _from, next) {
            const p = to.params.page as string | undefined;
            if (p && /\.md$/i.test(p)) {
              next({ path: `/dashboard/docs/${p.replace(/\.md$/i, '')}`, replace: true });
              return;
            }
            next();
          },
        },
        {
          path: 'settings',
          name: 'settings',
          component: { render: () => h(RouterView) },
          redirect: () => {
            const u = getStoredUserInfo();
            if (u.role === 'staff') {
              return '/dashboard/settings/canned-responses';
            }
            return '/dashboard/settings/staff';
          },
          children: [
            {
              path: 'api-keys',
              name: 'settings-api-keys',
              component: () => import('../views/settings/api-keys/index.vue'),
            },
            {
              path: 'general',
              name: 'settings-general',
              component: () => import('../views/settings/general/index.vue'),
            },
            {
              path: 'widget',
              name: 'settings-widget',
              redirect: (to) => ({
                path: '/dashboard/settings/general',
                query: { ...to.query, tab: 'widget' },
              }),
            },
            {
              path: 'prompts',
              name: 'settings-prompts',
              component: () => import('../views/settings/prompts/index.vue'),
            },
            {
              path: 'canned-responses',
              name: 'settings-canned-responses',
              component: () => import('../views/settings/canned-responses/index.vue'),
            },
            {
              path: 'staff',
              name: 'settings-staff',
              component: () => import('../views/settings/staff/index.vue'),
            },
            {
              path: 'appearance',
              name: 'settings-appearance',
              component: () => import('../views/settings/appearance/index.vue'),
            },
            {
              path: 'setup-guide',
              name: 'settings-setup-guide',
              component: () => import('../views/settings/setup-guide/index.vue'),
            },
            {
              path: 'organization',
              name: 'settings-organization',
              redirect: (to) => ({
                path: '/dashboard/settings/general',
                query: { ...to.query, tab: 'organization' },
              }),
            },
            {
              path: 'schedules',
              name: 'settings-schedules',
              component: () => import('../views/settings/schedules/index.vue'),
              meta: { staffModule: true },
            },
            {
              path: 'holidays',
              name: 'settings-holidays',
              component: () => import('../views/settings/holidays/index.vue'),
              meta: { staffModule: true },
            },
            {
              path: 'order-sync',
              name: 'settings-order-sync',
              redirect: (to) => ({ name: 'orders', query: { ...to.query, tab: 'sync' } }),
            },
            {
              path: 'lookup-integration',
              name: 'settings-lookup-integration',
              component: () => import('../views/settings/lookup-integration/index.vue'),
              meta: { adminOnly: true },
            },
            {
              path: 'channels',
              name: 'settings-channels',
              component: () => import('../views/settings/channels/index.vue'),
              meta: { adminOnly: true },
            },
            {
              path: 'staff-analytics',
              name: 'settings-staff-analytics',
              component: () => import('../views/settings/staff-analytics/index.vue'),
              meta: { staffModule: true },
            },
            {
              path: 'global-config',
              name: 'settings-global-config',
              component: () => import('../views/settings/global-config/index.vue'),
              meta: { systemAdminOnly: true },
            },
            {
              path: 'leave-management',
              name: 'settings-leave-management',
              component: () => import('../views/leave-requests/index.vue'),
              meta: { adminOnly: true, staffModule: true },
            },
            {
              path: 'profile',
              name: 'settings-profile',
              component: () => import('../views/settings/profile/index.vue'),
            },
          ],
        },
      ],
    },
    {
      path: '/:pathMatch(.*)*',
      name: 'not-found',
      component: () => import('../views/NotFoundView.vue'),
    },
  ],
});

// Navigation guard
router.beforeEach((to, from, next) => {
  const isAuthenticated = localStorage.getItem('auth_token');
  const userInfo = getStoredUserInfo();
  const hasSelectedTenant = Boolean(getStoredTenantId());

  if (to.meta.requiresAuth && !isAuthenticated) {
    next('/login');
    return;
  }

  if (to.meta.guest && isAuthenticated) {
    next(getAuthenticatedHome());
    return;
  }

  if (to.meta.staffModule && import.meta.env.VITE_FEATURE_STAFF_MODULE !== 'true') {
    next('/dashboard');
    return;
  }

  if ((to.meta.adminOnly || to.meta.systemAdminOnly) && isAuthenticated) {
    if (userInfo.role !== 'admin' && (to.meta.systemAdminOnly || userInfo.role !== 'tenant_admin')) {
      next('/dashboard');
      return;
    }
  }

  if (isAuthenticated && userInfo.role === 'admin' && !hasSelectedTenant && to.path.startsWith('/dashboard')) {
    next('/tenants');
    return;
  }

  if (
    isAuthenticated
    && userInfo.role === 'staff'
    && to.meta.requiresAuth
    && to.path.startsWith('/dashboard')
    && !isStaffAllowedDashboardPath(to.path)
  ) {
    const p = to.path.replace(/\/$/, '');
    if (
      p === '/dashboard/settings'
      || (p.startsWith('/dashboard/settings/') && p !== '/dashboard/settings/canned-responses' && p !== '/dashboard/settings/profile')
    ) {
      next({ path: '/dashboard/settings/canned-responses', replace: true });
      return;
    }
    next('/dashboard/conversations');
    return;
  }

  next();
});

export default router;
