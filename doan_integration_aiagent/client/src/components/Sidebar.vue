<template>
  <aside
    :class="[
      'sidebar flex flex-col bg-background font-manrope text-foreground',
      mobile
        ? 'h-full w-full'
        : forceCollapsed
          ? 'h-full w-16 border-r border-border bg-card'
          : 'fixed inset-y-0 left-0 z-30 h-dvh w-[248px] border-r border-border',
    ]"
  >
    <div
      :class="[
        'flex items-center border-b border-border px-4 py-3',
        effectiveCollapsed ? 'justify-center' : 'justify-between',
      ]"
    >
      <Button
        v-if="forceCollapsed"
        variant="ghost"
        size="icon"
        class="h-10 w-10 rounded-xl text-muted-foreground transition-colors duration-150 hover:bg-muted hover:text-foreground active:scale-95"
        @click="emit('expand-request')"
        title="Mở rộng menu"
      >
        <Menu class="h-5 w-5 flex-shrink-0" />
      </Button>
      <template v-else>
        <div class="flex min-w-0 items-center gap-3">
          <img src="/chatbot-mark.svg" alt="" width="32" height="32" class="size-8 shrink-0" />
          <p class="truncate text-sm font-semibold">AI Chatbot</p>
        </div>
      </template>
    </div>

    <div v-if="isAdmin" class="border-b border-border px-3 py-3">
      <router-link
        to="/tenants"
        :class="[
          'group flex items-center gap-2 rounded-xl px-2 py-2.5 text-[13px] transition-colors duration-150 active:scale-95',
          isActive('/tenants')
            ? 'bg-blue-50 text-primary font-bold shadow-sm'
            : 'text-secondary-foreground font-semibold hover:bg-muted',
          effectiveCollapsed ? 'justify-center' : '',
        ]"
        :aria-label="effectiveCollapsed ? 'Về danh sách khách thuê' : undefined"
        :title="effectiveCollapsed ? 'Về danh sách khách thuê' : ''"
        @click="emit('navigate')"
      >
        <div
          :class="[
            'flex size-7 shrink-0 items-center justify-center rounded-lg transition-colors duration-150',
            isActive('/tenants') ? 'bg-blue-100' : 'bg-muted',
          ]"
        >
          <ArrowLeft
            :class="[
              'h-4 w-4 flex-shrink-0',
              isActive('/tenants') ? 'text-blue-700' : 'text-secondary-foreground',
            ]"
          />
        </div>
        <span v-if="!effectiveCollapsed" class="whitespace-nowrap">Về danh sách khách thuê</span>
      </router-link>
    </div>

    <nav class="flex-1 overflow-y-auto px-3 py-3">
      <div class="space-y-3">
        <template v-for="(group, groupIndex) in navGroups" :key="group.label ?? groupIndex">
          <div
            v-if="!effectiveCollapsed && group.label"
            class="text-xs font-bold uppercase tracking-wider text-muted-foreground mb-2 px-4"
          >
            {{ group.label }}
          </div>
          <div
            v-else-if="effectiveCollapsed && groupIndex > 0"
            class="mx-2 my-2 border-t border-border"
          />

          <div class="space-y-1.5">
            <template v-for="item in group.items" :key="item.path">
              <router-link
                v-if="!item.submenu && !item.submenuGroups"
                :to="item.path"
                :class="[
                  navItemBaseClass,
                  navItemStateClass(isActive(item.path)),
                  effectiveCollapsed ? 'justify-center px-2.5' : '',
                ]"
                :title="effectiveCollapsed ? item.label : ''"
                @click="emit('navigate')"
              >
                <div :class="iconWrapperClass(item, isActive(item.path))">
                  <component
                    :is="item.icon"
                    :class="iconClass(item, isActive(item.path))"
                  />
                </div>

                <template v-if="!effectiveCollapsed">
                  <div class="min-w-0 flex-1">
                    <Tooltip>
                      <TooltipTrigger as-child>
                        <span class="block truncate text-sm">
                          {{ item.label }}
                        </span>
                      </TooltipTrigger>
                      <TooltipContent side="right">
                        {{ item.label }}
                      </TooltipContent>
                    </Tooltip>
                  </div>

                  <Badge
                    v-if="item.badge"
                    :variant="item.badgeVariant || 'secondary'"
                    class="ml-auto shrink-0 rounded-full border-0 bg-slate-200 text-secondary-foreground shadow-none"
                  >
                    {{ item.badge }}
                  </Badge>
                </template>
              </router-link>

              <div v-else>
                <template v-if="!effectiveCollapsed">
                  <button
                    type="button"
                    :class="[
                      navItemBaseClass,
                      navItemStateClass(isActiveParent(item.path, item.submenu, item.submenuGroups)),
                      'w-full',
                    ]"
                    @click="toggleSubmenu(item.path)"
                  >
                    <div
                      :class="
                        iconWrapperClass(
                          item,
                          isActiveParent(item.path, item.submenu, item.submenuGroups)
                        )
                      "
                    >
                      <component
                        :is="item.icon"
                        :class="
                          iconClass(
                            item,
                            isActiveParent(item.path, item.submenu, item.submenuGroups)
                          )
                        "
                      />
                    </div>

                    <div class="min-w-0 flex-1 text-left">
                      <Tooltip>
                        <TooltipTrigger as-child>
                          <span class="block truncate text-sm">
                            {{ item.label }}
                          </span>
                        </TooltipTrigger>
                        <TooltipContent side="right">
                          {{ item.label }}
                        </TooltipContent>
                      </Tooltip>
                    </div>

                    <ChevronDown
                      class="ml-auto h-4 w-4 flex-shrink-0 text-muted-foreground transition-transform duration-150"
                      :class="{ 'rotate-180': expandedMenus.includes(item.path) }"
                    />
                  </button>

                  <div
                    v-if="expandedMenus.includes(item.path)"
                    class="mt-2 ml-5 space-y-2 border-l border-border pl-4"
                  >
                    <template v-if="item.submenuGroups">
                      <div
                        v-for="(subgroup, subgroupIndex) in item.submenuGroups"
                        :key="subgroup.label"
                        :class="{ 'pt-2': subgroupIndex > 0 }"
                      >
                        <div
                          v-if="subgroup.label"
                          class="text-xs font-bold uppercase tracking-wider text-muted-foreground mb-2 px-3"
                        >
                          {{ subgroup.label }}
                        </div>

                        <div class="space-y-1">
                          <router-link
                            v-for="subitem in subgroup.items"
                            :key="subitem.path"
                            :to="subitem.path"
                            :class="[
                              submenuItemBaseClass,
                              navItemStateClass(isActive(subitem.path)),
                            ]"
                            @click="emit('navigate')"
                          >
                            <div :class="iconWrapperClass(subitem, isActive(subitem.path))">
                              <component
                                :is="subitem.icon"
                                :class="iconClass(subitem, isActive(subitem.path))"
                              />
                            </div>

                            <div class="min-w-0 flex-1">
                              <Tooltip>
                                <TooltipTrigger as-child>
                                  <span class="block truncate text-sm">
                                    {{ subitem.label }}
                                  </span>
                                </TooltipTrigger>
                                <TooltipContent side="right">
                                  {{ subitem.label }}
                                </TooltipContent>
                              </Tooltip>
                            </div>
                          </router-link>
                        </div>
                      </div>
                    </template>

                    <template v-else-if="item.submenu">
                      <div class="space-y-1">
                        <router-link
                          v-for="subitem in item.submenu"
                          :key="subitem.path"
                          :to="subitem.path"
                          :class="[
                            submenuItemBaseClass,
                            navItemStateClass(isActive(subitem.path)),
                          ]"
                          @click="emit('navigate')"
                        >
                          <div :class="iconWrapperClass(subitem, isActive(subitem.path))">
                            <component
                              :is="subitem.icon"
                              :class="iconClass(subitem, isActive(subitem.path))"
                            />
                          </div>

                          <div class="min-w-0 flex-1">
                            <Tooltip>
                              <TooltipTrigger as-child>
                                <span class="block truncate text-sm">
                                  {{ subitem.label }}
                                </span>
                              </TooltipTrigger>
                              <TooltipContent side="right">
                                {{ subitem.label }}
                              </TooltipContent>
                            </Tooltip>
                          </div>
                        </router-link>
                      </div>
                    </template>
                  </div>
                </template>

                <Popover v-else>
                  <PopoverTrigger as-child>
                    <button
                      type="button"
                      :class="[
                        navItemBaseClass,
                        navItemStateClass(
                          isActiveParent(item.path, item.submenu, item.submenuGroups)
                        ),
                        'justify-center px-2.5',
                      ]"
                      :title="item.label"
                    >
                      <div
                        :class="
                          iconWrapperClass(
                            item,
                            isActiveParent(item.path, item.submenu, item.submenuGroups)
                          )
                        "
                      >
                        <component
                          :is="item.icon"
                          :class="
                            iconClass(
                              item,
                              isActiveParent(item.path, item.submenu, item.submenuGroups)
                            )
                          "
                        />
                      </div>
                    </button>
                  </PopoverTrigger>

                  <PopoverContent
                    side="right"
                    align="start"
                    :side-offset="12"
                    class="w-64 rounded-xl border border-border bg-card p-2 shadow-sm"
                  >
                    <div class="space-y-2">
                      <div class="px-3 py-2 text-sm font-bold text-primary">
                        {{ item.label }}
                      </div>

                      <template v-if="item.submenuGroups">
                        <div
                          v-for="(subgroup, subgroupIndex) in item.submenuGroups"
                          :key="subgroup.label"
                          :class="{ 'border-t border-border pt-2': subgroupIndex > 0 }"
                        >
                          <div
                            v-if="subgroup.label"
                            class="text-xs font-bold uppercase tracking-wider text-muted-foreground mb-2 px-3"
                          >
                            {{ subgroup.label }}
                          </div>

                          <div class="space-y-1">
                            <router-link
                              v-for="subitem in subgroup.items"
                              :key="subitem.path"
                              :to="subitem.path"
                              :class="[
                                submenuItemBaseClass,
                                navItemStateClass(isActive(subitem.path)),
                              ]"
                              @click="emit('navigate')"
                            >
                              <div
                                :class="iconWrapperClass(subitem, isActive(subitem.path))"
                              >
                                <component
                                  :is="subitem.icon"
                                  :class="iconClass(subitem, isActive(subitem.path))"
                                />
                              </div>
                              <span class="truncate text-sm">{{ subitem.label }}</span>
                            </router-link>
                          </div>
                        </div>
                      </template>

                      <template v-else-if="item.submenu">
                        <div class="space-y-1">
                          <router-link
                            v-for="subitem in item.submenu"
                            :key="subitem.path"
                            :to="subitem.path"
                            :class="[
                              submenuItemBaseClass,
                              navItemStateClass(isActive(subitem.path)),
                            ]"
                            @click="emit('navigate')"
                          >
                            <div :class="iconWrapperClass(subitem, isActive(subitem.path))">
                              <component
                                :is="subitem.icon"
                                :class="iconClass(subitem, isActive(subitem.path))"
                              />
                            </div>
                            <span class="truncate text-sm">{{ subitem.label }}</span>
                          </router-link>
                        </div>
                      </template>
                    </div>
                  </PopoverContent>
                </Popover>
              </div>
            </template>
          </div>
        </template>
      </div>
    </nav>
    <div class="mt-auto" />

  </aside>
</template>

<script setup lang="ts">
// Watch for prop changes
import {
  computed,
  ref,
  watch,
} from 'vue';

import {
  ArrowLeft,
  BarChart3,
  BookOpen,
  Bot,
  CalendarDays,
  ChevronDown,
  ClipboardList,
  Contact,
  FileText,
  Globe,
  HelpCircle,
  Key,
  Lightbulb,
  Link2,
  Menu,
  MessagesSquare,
  Palette,
  Scale,
  Settings,
  ShoppingBag,
  SlidersHorizontal,
  UserCircle,
  Users,
  Zap,
} from 'lucide-vue-next';
import { useRoute } from 'vue-router';

import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from '@/components/ui/popover';
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import { useFeatureFlags } from '@/composables/useFeatureFlags';

defineOptions({
  name: 'AppSidebar',
});

interface NavItem {
  path: string;
  label: string;
  icon: unknown;
  badge?: number | string;
  badgeVariant?: 'default' | 'secondary' | 'destructive' | 'outline';
  iconClass?: string;
  activeIconClass?: string;
  iconBgClass?: string;
  activeIconBgClass?: string;
  submenu?: NavItem[];
  submenuGroups?: NavGroup[];
}

interface NavGroup {
  label?: string;
  items: NavItem[];
}

const route = useRoute();
const { staffModuleEnabled } = useFeatureFlags();

// Props
const props = defineProps<{
  userRole?: string;
  unreads?: number;
  mobile?: boolean;
  forceCollapsed?: boolean;
}>();

// Computed for mobile mode
const mobile = computed(() => props.mobile ?? false);
const forceCollapsed = computed(() => props.forceCollapsed ?? false);

// Emits
const emit = defineEmits<{
  (e: 'navigate'): void;
  (e: 'expand-request'): void;
}>();

// State
const unreads = ref(props.unreads ?? 0);
const expandedMenus = ref<string[]>(['/dashboard/settings']);

const effectiveCollapsed = computed(() => forceCollapsed.value);

const isAdmin = computed(() => {
  return props.userRole === 'admin';
});

const navItemBaseClass =
  'group flex min-h-10 min-w-0 items-center gap-2 rounded-lg px-2 text-sm transition-colors hover:bg-muted';

const submenuItemBaseClass = navItemBaseClass;

const navItemStateClass = (active: boolean) =>
  active ? 'bg-accent text-accent-foreground font-semibold' : 'text-secondary-foreground';

const iconWrapperClass = (_item: NavItem, _active: boolean) =>
  'grid size-7 shrink-0 place-items-center';

const iconClass = (_item: NavItem, _active: boolean) =>
  'size-[17px] shrink-0 stroke-[1.5]';

// Icon color definitions for each menu item
const menuColors = {
  conversations: {
    iconClass: 'text-blue-600',
    activeIconClass: 'text-blue-700',
    iconBgClass: 'bg-blue-100',
  },
  orders: {
    iconClass: 'text-orange-600',
    activeIconClass: 'text-orange-700',
    iconBgClass: 'bg-orange-100',
  },
  customers: {
    iconClass: 'text-emerald-600',
    activeIconClass: 'text-emerald-700',
    iconBgClass: 'bg-emerald-100',
  },
  contacts: {
    iconClass: 'text-cyan-600',
    activeIconClass: 'text-cyan-700',
    iconBgClass: 'bg-cyan-100',
  },
  products: {
    iconClass: 'text-orange-600',
    activeIconClass: 'text-orange-700',
    iconBgClass: 'bg-orange-100',
  },
  knowledge: {
    iconClass: 'text-indigo-600',
    activeIconClass: 'text-indigo-700',
    iconBgClass: 'bg-indigo-100',
  },
  analytics: {
    iconClass: 'text-pink-600',
    activeIconClass: 'text-pink-700',
    iconBgClass: 'bg-pink-100',
  },
  settings: {
    iconClass: 'text-slate-600',
    activeIconClass: 'text-slate-700',
    iconBgClass: 'bg-slate-100',
  },
  apiKeys: {
    iconClass: 'text-yellow-600',
    activeIconClass: 'text-yellow-700',
    iconBgClass: 'bg-yellow-100',
  },
  widget: {
    iconClass: 'text-blue-600',
    activeIconClass: 'text-blue-700',
    iconBgClass: 'bg-blue-100',
  },
  prompts: {
    iconClass: 'text-teal-600',
    activeIconClass: 'text-teal-700',
    iconBgClass: 'bg-teal-100',
  },
  canned: {
    iconClass: 'text-lime-600',
    activeIconClass: 'text-lime-700',
    iconBgClass: 'bg-lime-100',
  },
  staff: {
    iconClass: 'text-sky-600',
    activeIconClass: 'text-sky-700',
    iconBgClass: 'bg-sky-100',
  },
  appearance: {
    iconClass: 'text-fuchsia-600',
    activeIconClass: 'text-fuchsia-700',
    iconBgClass: 'bg-fuchsia-100',
  },
  guide: {
    iconClass: 'text-rose-600',
    activeIconClass: 'text-rose-700',
    iconBgClass: 'bg-rose-100',
  },
};

const navGroups = computed<NavGroup[]>(() => {
  const userRole = props.userRole || '';

  const groups: NavGroup[] = [];

  // === STAFF-only: chỉ Hội thoại, Liên hệ, Trợ lý nội bộ, Câu trả lời mẫu, Hồ sơ ===
  if (userRole === 'staff') {
    groups.push({
      label: 'Công việc',
      items: [
        {
          path: '/dashboard/conversations',
          label: 'Hội thoại',
          icon: MessagesSquare,
          badge: unreads.value > 0 ? unreads.value : undefined,
          badgeVariant: 'destructive',
          ...menuColors.conversations,
        },
      ],
    });
    groups.push({
      label: 'Quản lý',
      items: [
        {
          path: '/dashboard/contacts',
          label: 'Liên hệ',
          icon: Contact,
          ...menuColors.contacts,
        },
        {
          path: '/dashboard/customers',
          label: 'Khách hàng',
          icon: Users,
          ...menuColors.customers,
        },
        {
          path: '/dashboard/orders',
          label: 'Đơn hàng',
          icon: ClipboardList,
          ...menuColors.orders,
        },
      ],
    });
    groups.push({
      label: 'Trợ lý',
      items: [
        {
          path: '/dashboard/staff-assistant',
          label: 'Trợ lý nội bộ',
          icon: Bot,
          iconClass: 'text-violet-600',
          activeIconClass: 'text-violet-700',
          iconBgClass: 'bg-violet-100',
        },
      ],
    });
    groups.push({
      label: 'Cài đặt',
      items: [
        {
          path: '/dashboard/settings/canned-responses',
          label: 'Câu trả lời mẫu',
          icon: Zap,
          ...menuColors.canned,
        },
        {
          path: '/dashboard/settings/profile',
          label: 'Hồ sơ cá nhân',
          icon: UserCircle,
          iconClass: 'text-sky-600',
          activeIconClass: 'text-sky-700',
          iconBgClass: 'bg-sky-100',
        },
      ],
    });
    return groups;
  }

  // === CÔNG VIỆC - Nơi làm việc hàng ngày ===
  const workItems: NavItem[] = [
    {
      path: '/dashboard/conversations',
      label: 'Hội thoại',
      icon: MessagesSquare,
      badge: unreads.value > 0 ? unreads.value : undefined,
      badgeVariant: 'destructive',
      ...menuColors.conversations,
    },
  ];

  groups.push({
    label: 'Hỗ trợ',
    items: [
      ...workItems,
      { path: '/dashboard/contacts', label: 'Liên hệ', icon: Contact },
      { path: '/dashboard/customers', label: 'Khách hàng', icon: Users },
    ],
  });

  // === NỘI DUNG - Sản phẩm & Tri thức ===
  groups.push({
    label: 'Nội dung',
    items: [
      {
        path: '/dashboard/products',
        label: 'Sản phẩm',
        icon: ShoppingBag,
        ...menuColors.products,
      },
      {
        path: '/dashboard/orders',
        label: 'Đơn hàng',
        icon: ClipboardList,
        ...menuColors.orders,
      },
      {
        path: '/dashboard/knowledge-base',
        label: 'Cơ sở tri thức',
        icon: BookOpen,
        ...menuColors.knowledge,
      },
    ],
  });

  // === BÁO CÁO - Phân tích ===
  const reportItems: NavItem[] = [
    {
      path: '/dashboard/analytics',
      label: 'Phân tích',
      icon: BarChart3,
      ...menuColors.analytics,
    },
  ];
  if (staffModuleEnabled) {
    reportItems.push({
      path: '/dashboard/staff-calendar',
      label: 'Lịch nhân viên',
      icon: CalendarDays,
      iconClass: 'text-teal-600',
      activeIconClass: 'text-teal-700',
      iconBgClass: 'bg-teal-100',
    });
  }
  groups.push({
    label: 'Báo cáo',
    items: reportItems,
  });

  // === ADMIN-only: Admin tools ===
  if (userRole === 'admin' || userRole === 'tenant_admin') {
    groups.push({
      label: 'Trợ lý và FAQ',
      items: [
        {
          path: '/dashboard/admin-assistant',
          label: 'Trợ lý Admin',
          icon: Scale,
          iconClass: 'text-amber-600',
          activeIconClass: 'text-amber-700',
          iconBgClass: 'bg-amber-100',
        },
        {
          path: '/dashboard/faq-suggestions',
          label: 'Gợi ý FAQ',
          icon: Lightbulb,
          iconClass: 'text-yellow-600',
          activeIconClass: 'text-yellow-700',
          iconBgClass: 'bg-yellow-100',
        },
      ],
    });
  }

  // === HỆ THỐNG - Cài đặt ===
  groups.push({
    label: 'Hệ thống',
    items: [
      {
        path: '/dashboard/settings',
        label: 'Cài đặt',
        icon: Settings,
        ...menuColors.settings,
        submenuGroups: [
          {
            label: 'Bắt đầu',
            items: [
              {
                path: '/dashboard/settings/setup-guide',
                label: 'Hướng dẫn cài đặt',
                icon: HelpCircle,
                ...menuColors.guide,
              },
              {
                path: '/dashboard/settings/general',
                label: 'Thiết lập chung',
                icon: SlidersHorizontal,
                ...menuColors.widget,
              },
            ],
          },
          {
            label: 'Chatbot',
            items: [
              {
                path: '/dashboard/settings/prompts',
                label: 'Mẫu prompt',
                icon: FileText,
                ...menuColors.prompts,
              },
              {
                path: '/dashboard/settings/canned-responses',
                label: 'Câu trả lời mẫu',
                icon: Zap,
                ...menuColors.canned,
              },
            ],
          },
          {
            label: 'Tích hợp',
            items: [
              {
                path: '/dashboard/settings/api-keys',
                label: 'Khóa API',
                icon: Key,
                ...menuColors.apiKeys,
              },
              {
                path: '/dashboard/settings/lookup-integration',
                label: 'Tích hợp tra cứu',
                icon: Link2,
                iconClass: 'text-indigo-600',
                activeIconClass: 'text-indigo-700',
                iconBgClass: 'bg-indigo-100',
              },
              ...(userRole === 'admin' || userRole === 'tenant_admin'
                ? [
                    {
                      path: '/dashboard/settings/channels',
                      label: 'Facebook Fanpage',
                      icon: Link2,
                      iconClass: 'text-sky-600',
                      activeIconClass: 'text-sky-700',
                      iconBgClass: 'bg-sky-100',
                    },
                  ]
                : []),
            ],
          },
          {
            label: 'Quản trị',
            items: [
              {
                path: '/dashboard/settings/staff',
                label: 'Nhân viên',
                icon: Users,
                ...menuColors.staff,
              },
              ...(staffModuleEnabled
                ? [
                    {
                      path: '/dashboard/settings/schedules',
                      label: 'Lịch làm việc',
                      icon: Settings,
                      ...menuColors.settings,
                    },
                    {
                      path: '/dashboard/settings/holidays',
                      label: 'Ngày lễ',
                      icon: Settings,
                      ...menuColors.settings,
                    },
                    {
                      path: '/dashboard/settings/staff-analytics',
                      label: 'Thống kê nhân viên',
                      icon: BarChart3,
                      ...menuColors.analytics,
                    },
                  ]
                : []),
              {
                path: '/dashboard/settings/appearance',
                label: 'Giao diện',
                icon: Palette,
                ...menuColors.appearance,
              },
              {
                path: '/dashboard/settings/profile',
                label: 'Hồ sơ cá nhân',
                icon: UserCircle,
                iconClass: 'text-sky-600',
                activeIconClass: 'text-sky-700',
                iconBgClass: 'bg-sky-100',
              },
              ...(userRole === 'admin' ? [{
                path: '/dashboard/settings/global-config',
                label: 'Cấu hình chung các tổ chức',
                icon: Globe,
                iconClass: 'text-purple-600',
                activeIconClass: 'text-purple-700',
                iconBgClass: 'bg-purple-100',
              }] : []),
              ...(staffModuleEnabled
                ? [
                    {
                      path: '/dashboard/settings/leave-management',
                      label: 'Quản lý nghỉ phép',
                      icon: ClipboardList,
                      iconClass: 'text-orange-600',
                      activeIconClass: 'text-orange-700',
                      iconBgClass: 'bg-orange-100',
                    },
                  ]
                : []),
            ],
          },
        ],
      },
    ],
  });

  // === TRỢ GIÚP - Tài liệu hướng dẫn (ở trên UI) ===
  groups.push({
    label: 'Trợ giúp',
    items: [
      {
        path: '/dashboard/docs',
        label: 'Tài liệu hướng dẫn',
        icon: BookOpen,
        iconClass: 'text-blue-600',
        activeIconClass: 'text-blue-700',
        iconBgClass: 'bg-blue-100',
      },
    ],
  });

  return groups;
});

const isActive = (path: string): boolean => {
  return route.path === path || route.path.startsWith(path + '/');
};

const isActiveParent = (
  parentPath: string,
  submenu?: NavItem[],
  submenuGroups?: NavGroup[]
): boolean => {
  if (submenuGroups) {
    return submenuGroups.some((group) => group.items.some((item) => isActive(item.path)));
  }
  if (submenu) {
    return submenu.some((item) => isActive(item.path));
  }
  return isActive(parentPath);
};

const toggleSubmenu = (path: string) => {
  const index = expandedMenus.value.indexOf(path);
  if (index === -1) {
    expandedMenus.value.push(path);
  } else {
    expandedMenus.value.splice(index, 1);
  }
};


watch(
  () => props.unreads,
  (val) => {
    unreads.value = val ?? 0;
  }
);
</script>
