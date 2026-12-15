<template>
  <div class="h-full overflow-auto bg-background font-manrope">
    <!-- Page header -->
    <div class="border-b border-border bg-card px-6 py-5">
      <div class="flex items-start justify-between gap-4">
        <div>
          <h1 class="text-pretty text-2xl font-bold text-foreground">Thiết lập chung</h1>
        </div>
        <Button
          v-if="isAdmin"
          :disabled="loadingOrg || savingOrg"
          class="shrink-0"
          @click="saveOrgInfo"
        >
          {{ savingOrg ? 'Đang lưu…' : 'Lưu thay đổi' }}
        </Button>
      </div>
    </div>

    <!-- Body -->
    <div class="p-6">
      <div class="mx-auto max-w-6xl">
        <!-- Skip link -->
        <a
          href="#main-content"
          class="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:rounded focus:bg-card focus:px-3 focus:py-1 focus:text-sm focus:shadow"
        >Đến nội dung chính</a>

        <div id="main-content" class="grid grid-cols-1 gap-8 lg:grid-cols-[1fr_340px]">

          <!-- ── LEFT COLUMN ── -->
          <div class="space-y-8">

            <!-- Section 1: Thông tin tổ chức -->
            <section v-if="isAdmin" aria-labelledby="section-org">
              <h2 id="section-org" class="text-pretty mb-1 text-sm font-semibold text-muted-foreground">
                1 — Thông tin tổ chức
              </h2>
              <p class="mb-4 text-sm text-muted-foreground">Tên hiển thị, mã đường dẫn và ghi chú nội bộ.</p>

              <div class="rounded-xl border border-border bg-card p-6 space-y-5">
                <div v-if="loadingOrg" class="py-6 text-center text-sm text-muted-foreground">Đang tải…</div>
                <template v-else>
                  <div class="grid gap-4 sm:grid-cols-2">
                    <div class="space-y-1.5">
                      <Label for="org-name">Tên tổ chức</Label>
                      <Input
                        id="org-name"
                        v-model="orgInfo.name"
                        type="text"
                        name="organization_name"
                        autocomplete="organization"
                        placeholder="Tên công ty / cửa hàng…"
                      />
                    </div>
                    <div class="space-y-1.5">
                      <Label for="org-slug">Mã đường dẫn</Label>
                      <Input
                        id="org-slug"
                        v-model="orgInfo.slug"
                        type="text"
                        name="organization_slug"
                        autocomplete="off"
                        spellcheck="false"
                        placeholder="ten-cong-ty…"
                      />
                      <p class="text-xs text-muted-foreground">Chữ thường, số và dấu gạch ngang.</p>
                    </div>
                  </div>

                  <div class="space-y-1.5">
                    <Label for="org-id">Mã tổ chức (ID)</Label>
                    <div class="flex items-center gap-2">
                      <code
                        id="org-id"
                        translate="no"
                        class="flex-1 min-w-0 truncate rounded-md bg-muted px-3 py-2 font-mono text-sm text-muted-foreground"
                      >{{ orgInfo.id }}</code>
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        aria-label="Sao chép mã tổ chức"
                        @click="copyOrgId"
                      >Copy</Button>
                    </div>
                  </div>

                  <div class="space-y-1.5 border-t border-border pt-4">
                    <Label for="org-tagline">Mô tả nội bộ</Label>
                    <Textarea
                      id="org-tagline"
                      v-model="organizationTagline"
                      name="organization_tagline"
                      autocomplete="off"
                      class="min-h-[90px] resize-y"
                      placeholder="Ghi chú nội bộ về tổ chức, không hiển thị cho khách…"
                    />
                  </div>
                </template>
              </div>
            </section>

            <!-- Section 2: Giao diện Widget -->
            <section aria-labelledby="section-appearance">
              <h2 id="section-appearance" class="text-pretty mb-1 text-sm font-semibold text-muted-foreground">
                {{ isAdmin ? '2' : '1' }} — Giao diện Widget
              </h2>
              <p class="mb-4 text-sm text-muted-foreground">Màu sắc, bo góc và nền chat — thay đổi sẽ phản chiếu trực tiếp lên preview.</p>

              <div class="rounded-xl border border-border bg-card overflow-hidden divide-y divide-slate-100">

                <!-- ── 1. Preset ── -->
                <div class="px-6 py-5 space-y-3">
                  <p class="text-xs font-semibold text-muted-foreground">Mẫu preset</p>
                  <div class="flex flex-wrap gap-2">
                    <button
                      v-for="preset in THEME_PRESETS"
                      :key="preset.id"
                      type="button"
                      :aria-label="preset.label"
                      :title="preset.description"
                      class="relative flex items-center gap-2 rounded-lg border px-3 py-2 text-xs font-medium transition-colors focus-visible:outline-none focus-visible:ring-2"
                      :class="activePresetId === preset.id
                        ? 'border-violet-400 bg-violet-50 text-violet-700 shadow-sm'
                        : 'border-border text-muted-foreground hover:border-slate-300 hover:bg-background'"
                      @click="applyPreset(preset)"
                    >
                      <span class="flex gap-1">
                        <span
                          v-for="dot in preset.dots" :key="dot"
                          class="h-3.5 w-3.5 rounded-full border border-black/10"
                          :style="{ background: dot }"
                        />
                      </span>
                      {{ preset.label }}
                      <svg
                        v-if="activePresetId === preset.id"
                        class="h-3 w-3 text-violet-500"
                        viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"
                      ><polyline points="2 6 5 9 10 3"/></svg>
                    </button>
                  </div>
                </div>

                <!-- ── 2. Màu chủ đạo & Nền ── -->
                <div class="px-6 py-5">
                  <p class="mb-4 text-xs font-semibold text-muted-foreground">Màu nền cơ bản</p>
                  <div class="flex flex-wrap gap-6">

                    <!-- Primary color -->
                    <div class="space-y-1.5">
                      <p class="text-xs text-muted-foreground">Màu chủ đạo</p>
                      <label class="flex cursor-pointer items-center gap-2 rounded-lg border border-border bg-background px-3 py-2 hover:border-slate-300">
                        <span
                          class="h-7 w-7 shrink-0 rounded-md border border-black/10 shadow-sm"
                          :style="{ background: widgetTheme.primary_color }"
                        />
                        <input
                          v-model="widgetTheme.primary_color"
                          type="color"
                          aria-label="Màu chủ đạo"
                          class="sr-only"
                        />
                        <span class="font-mono text-sm text-secondary-foreground">{{ widgetTheme.primary_color }}</span>
                      </label>
                    </div>

                    <!-- Background theme -->
                    <div class="space-y-1.5">
                      <p class="text-xs text-muted-foreground">Nền cửa sổ chat</p>
                      <div class="flex flex-wrap gap-1.5">
                        <button
                          v-for="bg in BACKGROUND_THEMES"
                          :key="bg.value"
                          type="button"
                          :aria-pressed="widgetTheme.background_theme === bg.value"
                          :aria-label="bg.label"
                          class="flex items-center gap-1.5 rounded-md border px-2.5 py-1.5 text-xs font-medium transition-colors"
                          :class="widgetTheme.background_theme === bg.value
                            ? 'border-violet-400 bg-violet-50 text-violet-700'
                            : 'border-border text-muted-foreground hover:border-slate-300'"
                          @click="widgetTheme.background_theme = bg.value"
                        >
                          <span :class="['h-3 w-3 shrink-0 rounded-sm border border-black/10', bg.previewClass]" />
                          {{ bg.label }}
                        </button>
                      </div>
                    </div>

                  </div>
                </div>

                <!-- ── 3. Bubble colors — table layout ── -->
                <div class="px-6 py-5">
                  <p class="mb-4 text-xs font-semibold text-muted-foreground">Màu bong bóng tin nhắn</p>

                  <div class="space-y-px overflow-hidden rounded-xl border border-border">
                    <!-- col header -->
                    <div class="grid grid-cols-[1fr_auto_auto] gap-6 bg-background px-4 py-2 text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
                      <span>Loại</span>
                      <span class="w-24 text-center">Nền (BG)</span>
                      <span class="w-24 text-center">Chữ (TEXT)</span>
                    </div>

                    <!-- AI row -->
                    <div class="grid grid-cols-[1fr_auto_auto] items-center gap-6 bg-card px-4 py-3 hover:bg-slate-50/50 transition-colors">
                      <div class="flex items-center gap-3 min-w-0">
                        <span class="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-violet-100">
                          <svg class="h-4 w-4 text-violet-600" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 8V4H8"/><rect width="16" height="12" x="4" y="8" rx="2"/><path d="M2 14h2M20 14h2M15 13v2M9 13v2"/></svg>
                        </span>
                        <div class="min-w-0">
                          <p class="text-sm font-semibold text-foreground">AI Bot</p>
                          <p class="text-xs text-muted-foreground">Trả lời tự động</p>
                        </div>
                      </div>
                      <label class="w-24 cursor-pointer" :title="widgetTheme.ai_bubble_bg">
                        <span class="flex h-9 w-24 items-center justify-center rounded-lg border border-border font-mono text-[11px] text-muted-foreground shadow-sm transition-shadow hover:shadow" :style="{ background: widgetTheme.ai_bubble_bg, color: widgetTheme.ai_bubble_text }">{{ widgetTheme.ai_bubble_bg }}</span>
                        <input v-model="widgetTheme.ai_bubble_bg" type="color" class="sr-only" aria-label="Nền AI" />
                      </label>
                      <label class="w-24 cursor-pointer" :title="widgetTheme.ai_bubble_text">
                        <span class="flex h-9 w-24 items-center justify-center rounded-lg border border-border font-mono text-[11px] text-white shadow-sm transition-shadow hover:shadow" :style="{ background: widgetTheme.ai_bubble_text }">{{ widgetTheme.ai_bubble_text }}</span>
                        <input v-model="widgetTheme.ai_bubble_text" type="color" class="sr-only" aria-label="Chữ AI" />
                      </label>
                    </div>

                    <!-- Customer row -->
                    <div class="grid grid-cols-[1fr_auto_auto] items-center gap-6 bg-card px-4 py-3 hover:bg-slate-50/50 transition-colors">
                      <div class="flex items-center gap-3 min-w-0">
                        <span class="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-blue-100">
                          <svg class="h-4 w-4 text-blue-600" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>
                        </span>
                        <div class="min-w-0">
                          <p class="text-sm font-semibold text-foreground">Khách hàng</p>
                          <p class="text-xs text-muted-foreground">Tin nhắn từ khách</p>
                        </div>
                      </div>
                      <label class="w-24 cursor-pointer" :title="widgetTheme.customer_bubble_bg || widgetTheme.primary_color">
                        <span class="flex h-9 w-24 items-center justify-center rounded-lg border border-border font-mono text-[11px] text-white shadow-sm transition-shadow hover:shadow" :style="{ background: widgetTheme.customer_bubble_bg || widgetTheme.primary_color }">{{ (widgetTheme.customer_bubble_bg || widgetTheme.primary_color) }}</span>
                        <input :value="widgetTheme.customer_bubble_bg || widgetTheme.primary_color" type="color" class="sr-only" aria-label="Nền khách" @input="(e) => widgetTheme.customer_bubble_bg = (e.target as HTMLInputElement).value" />
                      </label>
                      <label class="w-24 cursor-pointer" :title="widgetTheme.customer_bubble_text">
                        <span class="flex h-9 w-24 items-center justify-center rounded-lg border border-border font-mono text-[11px] text-white shadow-sm transition-shadow hover:shadow" :style="{ background: widgetTheme.customer_bubble_text }">{{ widgetTheme.customer_bubble_text }}</span>
                        <input v-model="widgetTheme.customer_bubble_text" type="color" class="sr-only" aria-label="Chữ khách" />
                      </label>
                    </div>

                    <!-- Staff row -->
                    <div class="grid grid-cols-[1fr_auto_auto] items-center gap-6 bg-card px-4 py-3 hover:bg-slate-50/50 transition-colors">
                      <div class="flex items-center gap-3 min-w-0">
                        <span class="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-emerald-100">
                          <svg class="h-4 w-4 text-emerald-600" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
                        </span>
                        <div class="min-w-0">
                          <p class="text-sm font-semibold text-foreground">Nhân viên</p>
                          <p class="text-xs text-muted-foreground">Tin nhắn từ staff</p>
                        </div>
                      </div>
                      <label class="w-24 cursor-pointer" :title="widgetTheme.staff_bubble_bg">
                        <span class="flex h-9 w-24 items-center justify-center rounded-lg border border-border font-mono text-[11px] shadow-sm transition-shadow hover:shadow" :style="{ background: widgetTheme.staff_bubble_bg, color: widgetTheme.staff_bubble_text }">{{ widgetTheme.staff_bubble_bg }}</span>
                        <input v-model="widgetTheme.staff_bubble_bg" type="color" class="sr-only" aria-label="Nền nhân viên" />
                      </label>
                      <label class="w-24 cursor-pointer" :title="widgetTheme.staff_bubble_text">
                        <span class="flex h-9 w-24 items-center justify-center rounded-lg border border-border font-mono text-[11px] text-white shadow-sm transition-shadow hover:shadow" :style="{ background: widgetTheme.staff_bubble_text }">{{ widgetTheme.staff_bubble_text }}</span>
                        <input v-model="widgetTheme.staff_bubble_text" type="color" class="sr-only" aria-label="Chữ nhân viên" />
                      </label>
                    </div>
                  </div>
                </div>

                <!-- ── 4. Nội dung ── -->
                <div class="px-6 py-5 space-y-4">
                  <p class="text-xs font-semibold text-muted-foreground">Nội dung hiển thị</p>
                  <div class="grid gap-4 sm:grid-cols-2">
                    <div class="space-y-1.5">
                      <Label for="welcome-msg">Tin nhắn chào mừng</Label>
                      <Input id="welcome-msg" v-model="widgetSettings.welcome_message" type="text" name="welcome_message" autocomplete="off" placeholder="Xin chào! Tôi có thể giúp gì?…" />
                      <p class="text-xs text-muted-foreground">Bot tự gửi khi khách mở hội thoại mới.</p>
                    </div>
                    <div class="space-y-1.5">
                      <Label for="placeholder-text">Placeholder ô nhập</Label>
                      <Input id="placeholder-text" v-model="widgetSettings.placeholder_text" type="text" name="placeholder_text" autocomplete="off" placeholder="Nhập tin nhắn…" />
                    </div>
                  </div>
                </div>

                <!-- Footer -->
                <div class="flex justify-end px-6 py-4">
                  <Button :disabled="savingTheme" @click="saveTheme">
                    <Loader2 v-if="savingTheme" class="mr-2 h-4 w-4 animate-spin" aria-hidden="true" />
                    Lưu giao diện
                  </Button>
                </div>
              </div>
            </section>

            <!-- Section 3: Cấu hình Widget Chat -->
            <section aria-labelledby="section-widget">
              <h2 id="section-widget" class="text-pretty mb-1 text-sm font-semibold text-muted-foreground">
                {{ isAdmin ? '3' : '2' }} — Lệnh chat nhanh
              </h2>
              <p class="mb-4 text-sm text-muted-foreground">Thêm lệnh / để khách hàng nhắn nhanh các nội dung thường gặp.</p>

              <div class="rounded-xl border border-border bg-card overflow-hidden">
                <div v-if="loadingWidget" class="py-8 text-center text-sm text-muted-foreground">Đang tải…</div>
                <template v-else>
                  <!-- Header row -->
                  <div class="flex items-center justify-between border-b border-border px-6 py-4">
                    <div class="flex items-center gap-2.5">
                      <div class="flex h-8 w-8 items-center justify-center rounded-lg bg-slate-800">
                        <svg class="h-4 w-4 text-white" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                          <polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/>
                        </svg>
                      </div>
                      <span class="text-base font-semibold text-foreground">Chat Commands</span>
                    </div>
                    <button
                      type="button"
                      class="text-sm font-semibold tracking-wide text-primary transition-colors hover:opacity-80"
                      @click="openCommandModal()"
                    >
                      ADD COMMAND
                    </button>
                  </div>

                  <!-- Empty state -->
                  <div
                    v-if="widgetSettings.custom_commands.length === 0"
                    class="flex flex-col items-center gap-2 py-12 text-center"
                  >
                    <svg class="h-8 w-8 text-slate-300" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                      <polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/>
                    </svg>
                    <p class="text-sm text-muted-foreground">Chưa có lệnh nào. Ví dụ: /privacy, /terms</p>
                    <button type="button" class="mt-1 text-sm font-semibold text-primary hover:opacity-80" @click="openCommandModal()">
                      + Thêm lệnh đầu tiên
                    </button>
                  </div>

                  <!-- Command list -->
                  <div v-else class="divide-y divide-slate-100">
                    <div
                      v-for="(cmd, index) in widgetSettings.custom_commands"
                      :key="index"
                      class="group flex items-center gap-4 px-6 py-4 transition-colors hover:bg-slate-50/60"
                    >
                      <!-- Icon -->
                      <div class="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-muted">
                        <svg class="h-5 w-5 text-muted-foreground" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                          <polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/>
                        </svg>
                      </div>

                      <!-- Text -->
                      <div class="min-w-0 flex-1">
                        <p class="truncate text-sm font-semibold text-foreground" translate="no">{{ cmd.name }} – {{ cmd.label }}</p>
                        <p class="mt-0.5 truncate text-xs text-muted-foreground">{{ cmd.message }}</p>
                      </div>

                      <!-- Actions (visible on hover) -->
                      <div class="flex shrink-0 items-center gap-1 opacity-0 transition-opacity group-hover:opacity-100">
                        <button
                          type="button"
                          :aria-label="`Sửa lệnh ${cmd.name}`"
                          class="rounded-md p-1.5 text-muted-foreground hover:bg-muted hover:text-secondary-foreground transition-colors"
                          @click="openCommandModal(index)"
                        >
                          <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                            <path d="M17 3a2.85 2.83 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5Z"/>
                          </svg>
                        </button>
                        <button
                          type="button"
                          :aria-label="`Xóa lệnh ${cmd.name}`"
                          class="rounded-md p-1.5 text-muted-foreground hover:bg-red-50 hover:text-red-500 transition-colors"
                          @click="deleteCommand(index)"
                        >
                          <svg class="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                            <path d="M3 6h18"/><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/>
                            <path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/>
                          </svg>
                        </button>
                      </div>
                    </div>
                  </div>

                  <!-- Footer save -->
                  <div class="flex justify-end border-t border-border px-6 py-4">
                    <Button :disabled="savingWidget" @click="saveWidgetSettings">
                      {{ savingWidget ? 'Đang lưu…' : 'Lưu cài đặt chat' }}
                    </Button>
                  </div>
                </template>
              </div>
            </section>

            <!-- Section 4: Proactive Chat -->
            <section aria-labelledby="section-proactive">
              <h2 id="section-proactive" class="text-pretty mb-1 text-sm font-semibold text-muted-foreground">
                {{ isAdmin ? '4' : '3' }} — Proactive Chat
              </h2>
              <p class="mb-4 text-sm text-muted-foreground">
                Tự động mở widget sau một khoảng thời gian. Nội dung lời chào dùng chung với
                <span class="font-medium text-secondary-foreground">Tin nhắn chào mừng</span> ở phần Giao diện Widget — không cấu hình riêng ở đây.
              </p>

              <div class="rounded-xl border border-border bg-card p-6 space-y-5">
                <!-- Toggle row -->
                <div class="flex items-center justify-between">
                  <div>
                    <p class="text-sm font-medium text-foreground">Bật Proactive Chat</p>
                    <p class="text-xs text-muted-foreground mt-0.5">Widget tự động mở sau N giây (khi nhúng script hỗ trợ)</p>
                  </div>
                  <Switch v-model:checked="proactiveConfig.enabled" aria-label="Bật tắt Proactive Chat" />
                </div>

                <!-- Delay config — always visible so users can pre-configure -->
                <div class="space-y-3 border-t border-border pt-4">
                  <div class="space-y-1.5">
                    <Label for="delay-sec">
                      Thời gian delay
                      <span class="ml-1 text-xs font-normal text-muted-foreground">(giây)</span>
                    </Label>
                    <!-- Quick presets -->
                    <div class="flex flex-wrap gap-2 mb-2" role="group" aria-label="Chọn nhanh thời gian delay">
                      <button
                        v-for="preset in DELAY_PRESETS"
                        :key="preset.value"
                        type="button"
                        :aria-pressed="proactiveConfig.delay_seconds === preset.value"
                        :aria-label="`${preset.label}`"
                        class="rounded-lg border-2 px-3 py-1 text-xs font-medium transition-colors focus-visible:ring-2 focus-visible:ring-offset-1 focus-visible:outline-none"
                        :class="proactiveConfig.delay_seconds === preset.value
                          ? 'border-(--app-primary) bg-blue-50 text-blue-700'
                          : 'border-border text-foreground hover:border-muted-foreground'"
                        @click="proactiveConfig.delay_seconds = preset.value"
                      >
                        {{ preset.label }}
                      </button>
                    </div>
                    <!-- Manual input -->
                    <div class="flex items-center gap-2">
                      <Input
                        id="delay-sec"
                        v-model.number="proactiveConfig.delay_seconds"
                        type="number"
                        inputmode="numeric"
                        name="proactive_delay"
                        autocomplete="off"
                        min="5"
                        max="600"
                        class="w-28"
                        placeholder="30"
                      />
                      <span class="text-sm text-muted-foreground">giây</span>
                      <span class="text-xs text-muted-foreground">({{ delayLabel }})</span>
                    </div>
                    <p class="text-xs text-muted-foreground">Khoảng từ 5 – 600 giây. Mặc định: 30 giây.</p>
                  </div>

                  <p class="rounded-lg border border-dashed border-border bg-slate-50/80 px-3 py-2 text-xs text-muted-foreground">
                    <span class="font-medium text-secondary-foreground">Tin nhắn chào mừng</span> (ở mục Giao diện Widget) là
                    bot message đầu tiên khi mở chat. Trường bên dưới dùng riêng cho message nổi cạnh nút widget
                    khi chat đang đóng.
                  </p>

                  <div class="space-y-1.5">
                    <Label for="proactive-greeting">Message hiển thị cạnh nút widget (khi đóng)</Label>
                    <Textarea
                      id="proactive-greeting"
                      v-model="proactiveConfig.greeting_message"
                      name="proactive_greeting_message"
                      autocomplete="off"
                      class="min-h-[88px] resize-y"
                      placeholder="Xin chào! Mình có thể hỗ trợ bạn chọn sản phẩm phù hợp."
                    />
                  </div>
                </div>

                <div class="flex justify-end border-t border-border pt-3">
                  <Button :disabled="savingProactive" @click="saveProactiveConfig">
                    {{ savingProactive ? 'Đang lưu…' : 'Lưu cấu hình' }}
                  </Button>
                </div>
              </div>
            </section>

          </div>

          <!-- ── RIGHT COLUMN: Live widget preview (sticky) ── -->
          <aside aria-label="Xem trước Widget" class="hidden lg:block">
            <div class="sticky top-6 space-y-3">
              <p class="text-center text-xs font-semibold text-muted-foreground">Xem trước Widget</p>

              <div class="mx-auto w-full max-w-[300px] rounded-xl border border-border bg-card p-3">
                <p class="mb-2 text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">Trạng thái đóng</p>
                <div class="flex items-end justify-end gap-2">
                  <div class="max-w-[78%] rounded-2xl rounded-br-sm border border-border bg-card px-3 py-2 text-xs text-muted-foreground shadow-sm">
                    {{ proactivePreviewMessage }}
                  </div>
                  <div
                    class="flex h-10 w-10 shrink-0 items-center justify-center rounded-full text-white shadow-sm"
                    :style="{ background: widgetTheme.primary_color }"
                    aria-hidden="true"
                  >
                    <span class="text-[10px] font-bold">{{ orgNameInitial }}</span>
                  </div>
                </div>
              </div>

              <!-- Widget preview — pixel-perfect với widget thật -->
              <div class="mx-auto w-full max-w-[320px] overflow-hidden rounded-[20px] shadow-2xl border border-black/10" style="font-family: sans-serif;">

                <!-- Header (giống .chatbot-header) -->
                <div
                  class="flex items-center justify-between gap-3 px-[18px] py-4"
                  :style="{ background: widgetTheme.primary_color }"
                >
                  <!-- Brand left -->
                  <div class="flex min-w-0 flex-1 items-center gap-3">
                    <!-- Avatar wrap -->
                    <div class="relative shrink-0">
                      <div
                        class="flex h-11 w-11 items-center justify-center rounded-full border-2 border-white/25 text-white"
                        style="background: rgba(255,255,255,0.15); backdrop-filter: blur(8px);"
                      >
                        <!-- bot icon -->
                        <svg class="h-6 w-6" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                          <path d="M12 8V4H8"/><rect width="16" height="12" x="4" y="8" rx="2"/>
                          <path d="M2 14h2"/><path d="M20 14h2"/><path d="M15 13v2"/><path d="M9 13v2"/>
                        </svg>
                      </div>
                      <!-- status dot -->
                      <span class="absolute bottom-0.5 right-0.5 h-2.5 w-2.5 rounded-full border-2 bg-green-400" :style="{ borderColor: widgetTheme.primary_color }" />
                    </div>
                    <div class="min-w-0">
                      <p class="truncate text-sm font-bold leading-tight text-white">{{ orgInfo.name || 'AI Assistant' }}</p>
                      <p class="flex items-center gap-1 text-[10px] font-semibold tracking-widest" style="color: #86efac;">
                        TRỰC TUYẾN
                      </p>
                    </div>
                  </div>

                  <!-- Right: AI/Nhân viên toggle + close -->
                  <div class="flex shrink-0 items-center gap-2">
                    <div class="flex items-center rounded-[10px] p-[3px]" style="background: rgba(0,0,0,0.2);">
                      <span class="rounded-lg bg-white/95 px-2.5 py-1.5 text-[11px] font-semibold shadow-sm" :style="{ color: widgetTheme.primary_color }">AI</span>
                      <span class="px-2.5 py-1.5 text-[11px] font-semibold text-white/85">Nhân viên</span>
                    </div>
                    <button
                      type="button"
                      aria-label="Đóng (preview)"
                      class="flex h-8 w-8 items-center justify-center rounded-lg transition-colors"
                      style="background: rgba(255,255,255,0.2);"
                    >
                      <svg class="h-4 w-4 text-white" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true">
                        <path d="M18 6 6 18"/><path d="m6 6 12 12"/>
                      </svg>
                    </button>
                  </div>
                </div>

                <!-- Chat messages area -->
                <div
                  class="flex flex-col gap-4 overflow-y-auto p-5 transition-colors duration-300"
                  style="min-height: 280px; max-height: 320px;"
                  :class="bgClass"
                >
                  <!-- Date sep -->
                  <div class="flex items-center gap-2" aria-hidden="true">
                    <div class="h-px flex-1" :style="{ background: widgetTheme.background_theme === 'dark' ? 'rgba(255,255,255,0.1)' : '#e2e8f0' }" />
                    <span class="text-[10px] uppercase tracking-wider" :style="{ color: widgetTheme.background_theme === 'dark' ? 'rgba(255,255,255,0.4)' : '#94a3b8' }">Hôm nay</span>
                    <div class="h-px flex-1" :style="{ background: widgetTheme.background_theme === 'dark' ? 'rgba(255,255,255,0.1)' : '#e2e8f0' }" />
                  </div>

                  <!-- AI bubble -->
                  <div class="flex flex-col items-start gap-1">
                    <span class="flex items-center gap-1 text-[11px]" :style="{ color: widgetTheme.background_theme === 'dark' ? 'rgba(255,255,255,0.45)' : '#64748b' }">AI Assistant</span>
                    <div
                      class="max-w-[80%] rounded-2xl px-4 py-3 text-xs leading-relaxed shadow-sm"
                      style="border-bottom-left-radius: 4px;"
                      :style="{ background: widgetTheme.ai_bubble_bg, color: widgetTheme.ai_bubble_text }"
                    >
                      {{ widgetSettings.welcome_message || 'Xin chào! Tôi có thể giúp gì cho bạn hôm nay?' }}
                    </div>
                  </div>

                  <!-- Customer bubble -->
                  <div class="flex flex-col items-end gap-1">
                    <div
                      class="max-w-[80%] rounded-2xl px-4 py-3 text-xs leading-relaxed shadow-sm"
                      style="border-bottom-right-radius: 4px;"
                      :style="{ background: widgetTheme.customer_bubble_bg || widgetTheme.primary_color, color: widgetTheme.customer_bubble_text }"
                    >
                      Cho tôi biết về sản phẩm
                    </div>
                    <span class="text-[10px]" :style="{ color: widgetTheme.background_theme === 'dark' ? 'rgba(255,255,255,0.35)' : '#94a3b8' }">{{ new Date().toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' }) }}</span>
                  </div>

                  <!-- Staff bubble -->
                  <div class="flex flex-col items-start gap-1">
                    <span class="flex items-center gap-1 text-[11px]" :style="{ color: widgetTheme.background_theme === 'dark' ? 'rgba(255,255,255,0.45)' : '#64748b' }">Nhân viên hỗ trợ</span>
                    <div
                      class="max-w-[80%] rounded-2xl border px-4 py-3 text-xs leading-relaxed shadow-sm"
                      style="border-bottom-left-radius: 4px;"
                      :style="{ background: widgetTheme.staff_bubble_bg, color: widgetTheme.staff_bubble_text, borderColor: widgetTheme.staff_bubble_bg }"
                    >
                      Xin chào! Tôi có thể hỗ trợ bạn.
                    </div>
                  </div>

                  <!-- Typing dots -->
                  <div class="flex flex-col items-start gap-1">
                    <span class="text-[11px]" :style="{ color: widgetTheme.background_theme === 'dark' ? 'rgba(255,255,255,0.45)' : '#64748b' }">AI Assistant</span>
                    <div
                      class="flex items-center gap-1.5 rounded-2xl px-4 py-3 shadow-sm"
                      style="border-bottom-left-radius: 4px;"
                      :style="{ background: widgetTheme.ai_bubble_bg }"
                    >
                      <span class="h-1.5 w-1.5 animate-bounce rounded-full bg-slate-400" style="animation-delay:0ms" />
                      <span class="h-1.5 w-1.5 animate-bounce rounded-full bg-slate-400" style="animation-delay:150ms" />
                      <span class="h-1.5 w-1.5 animate-bounce rounded-full bg-slate-400" style="animation-delay:300ms" />
                    </div>
                  </div>
                </div>

                <!-- Input bar (giống .chatbot-input) -->
                <div class="border-t border-border bg-card px-4 py-3">
                  <div class="flex items-end gap-3">
                    <div class="flex-1 rounded-[22px] border border-border bg-background px-4 py-2.5">
                      <span class="text-xs text-muted-foreground select-none">{{ widgetSettings.placeholder_text || 'Nhập tin nhắn hoặc / để xem lệnh…' }}</span>
                    </div>
                    <button
                      type="button"
                      aria-label="Gửi (preview)"
                      class="flex h-11 w-11 shrink-0 items-center justify-center rounded-full shadow-sm transition-colors"
                      :style="{ background: widgetTheme.primary_color }"
                    >
                      <svg class="h-5 w-5 text-white" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                        <path d="m22 2-7 20-4-9-9-4Z"/><path d="M22 2 11 13"/>
                      </svg>
                    </button>
                  </div>
                </div>

                <!-- Powered by -->
                <div class="bg-background py-2 text-center text-[11px] text-muted-foreground">
                  Powered by <span class="font-medium" :style="{ color: widgetTheme.primary_color }">DTH AI Chatbot</span>
                </div>

              </div><!-- /widget preview -->

              <!-- Save theme button below phone -->
              <Button class="w-full max-w-[300px] mx-auto flex" :disabled="savingTheme" @click="saveTheme">
                <Loader2 v-if="savingTheme" class="mr-2 h-4 w-4 animate-spin" aria-hidden="true" />
                Lưu giao diện
              </Button>
            </div>
          </aside>

        </div>
      </div>
    </div>

    <!-- Command dialog -->
    <Dialog v-model:open="showCommandModal">
      <DialogContent class="max-w-md">
        <DialogHeader>
          <DialogTitle>{{ editingCommandIndex !== null ? 'Sửa lệnh' : 'Thêm lệnh mới' }}</DialogTitle>
        </DialogHeader>
        <div class="space-y-4 py-2">
          <div class="space-y-1.5">
            <Label for="cmd-name">Tên lệnh</Label>
            <Input id="cmd-name" v-model="commandForm.name" type="text" autocomplete="off" spellcheck="false" placeholder="/privacy…" />
            <p class="text-xs text-muted-foreground">Bắt đầu bằng / (ví dụ: /privacy, /terms)</p>
          </div>
          <div class="space-y-1.5">
            <Label for="cmd-label">Mô tả</Label>
            <Input id="cmd-label" v-model="commandForm.label" type="text" autocomplete="off" placeholder="Chính sách bảo mật…" />
            <p class="text-xs text-muted-foreground">Hiển thị trong danh sách gợi ý</p>
          </div>
          <div class="space-y-1.5">
            <Label for="cmd-message">Tin nhắn gửi</Label>
            <Textarea id="cmd-message" v-model="commandForm.message" :rows="3" autocomplete="off" placeholder="Tôi muốn biết về chính sách bảo mật…" />
            <p class="text-xs text-muted-foreground">Tin nhắn được gửi khi khách chọn lệnh này</p>
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" @click="showCommandModal = false">Hủy</Button>
          <Button @click="saveCommand">{{ editingCommandIndex !== null ? 'Cập nhật' : 'Thêm' }}</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  </div>
</template>

<script setup lang="ts">
import {
  computed,
  nextTick,
  onMounted,
  reactive,
  ref,
  watch,
} from 'vue';

import { Loader2 } from 'lucide-vue-next';
import { toast } from 'vue-sonner';

import { Button } from '@/components/ui/button';
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Switch } from '@/components/ui/switch';
import { Textarea } from '@/components/ui/textarea';
import { useAuth } from '@/composables/useAuth';
import apiClient from '@/services/api';

defineOptions({ name: 'SettingsGeneralView' });

// ── Auth ──────────────────────────────────────────────────────────────
const { isTenantAdmin: isAdmin } = useAuth();

// ── Org info ──────────────────────────────────────────────────────────
interface OrgInfo { id: string; name: string; slug: string; created_at: string; updated_at: string }

const loadingOrg = ref(true);
const savingOrg = ref(false);
const orgInfo = ref<OrgInfo>({ id: '', name: '', slug: '', created_at: '', updated_at: '' });
const organizationTagline = ref('');

const orgNameInitial = computed(() => {
  const n = orgInfo.value.name.trim();
  return n.length > 0 ? (n[0] as string).toUpperCase() : 'A';
});

async function saveOrgInfo() {
  savingOrg.value = true;
  try {
    const { data } = await apiClient.put<OrgInfo>('/settings/organization', {
      name: orgInfo.value.name,
      slug: orgInfo.value.slug,
    });
    orgInfo.value = data;
    const settingsRes = await apiClient.get<{ settings: Record<string, unknown> }>('/settings');
    const next = { ...(settingsRes.data.settings ?? {}) };
    const v = organizationTagline.value.trim();
    if (v) next.organization_tagline = v;
    else delete next.organization_tagline;
    await apiClient.put('/settings', { settings: next });
    toast.success('Đã lưu thông tin tổ chức');
  } catch (err: unknown) {
    const detail = err && typeof err === 'object' && 'response' in err
      ? (err as { response?: { data?: { detail?: string } } }).response?.data?.detail
      : undefined;
    toast.error(typeof detail === 'string' ? detail : 'Không thể lưu thông tin');
  } finally {
    savingOrg.value = false;
  }
}

function copyOrgId() {
  void navigator.clipboard.writeText(orgInfo.value.id);
  toast.success('Đã copy Organization ID');
}

// ── Widget settings ───────────────────────────────────────────────────
interface CustomCommand { name: string; label: string; message: string }
interface WidgetSettings { welcome_message: string; placeholder_text: string; custom_commands: CustomCommand[] }

const loadingWidget = ref(true);
const savingWidget = ref(false);
const savingProactive = ref(false);
const showCommandModal = ref(false);
const editingCommandIndex = ref<number | null>(null);

const widgetSettings = ref<WidgetSettings>({
  welcome_message: '',
  placeholder_text: '',
  custom_commands: [],
});

const proactiveConfig = ref({
  enabled: false,
  delay_seconds: 30,
  greeting_message: '',
});

const commandForm = ref<CustomCommand>({ name: '/', label: '', message: '' });

// ── Proactive delay presets ───────────────────────────────────────────
const DELAY_PRESETS = [
  { value: 5,   label: '5 giây' },
  { value: 10,  label: '10 giây' },
  { value: 30,  label: '30 giây' },
  { value: 60,  label: '1 phút' },
  { value: 120, label: '2 phút' },
  { value: 300, label: '5 phút' },
];

const delayLabel = computed(() => {
  const s = proactiveConfig.value.delay_seconds;
  if (!s || s <= 0) return 'chưa đặt';
  if (s < 60) return `${s} giây`;
  const m = Math.floor(s / 60);
  const rem = s % 60;
  return rem > 0 ? `${m} phút ${rem} giây` : `${m} phút`;
});

const proactivePreviewMessage = computed(() => {
  const v = (proactiveConfig.value.greeting_message || '').trim();
  return v || 'Xin chào! Mình có thể giúp gì cho bạn ngay bây giờ?';
});

// ── Widget theme ──────────────────────────────────────────────────────

interface ThemePreset {
  id: string;
  label: string;
  description: string;
  dots: string[];   // màu minh hoạ hiển thị trong card preset
  theme: {
    primary_color: string;
    background_theme: string;
    border_radius: string;
    ai_bubble_bg: string;
    ai_bubble_text: string;
    customer_bubble_bg: string;
    customer_bubble_text: string;
    staff_bubble_bg: string;
    staff_bubble_text: string;
  };
}

const THEME_PRESETS: ThemePreset[] = [
  {
    id: 'classic',
    label: 'Classic',
    description: 'Giao diện truyền thống, sạch sẽ',
    dots: ['#0D47A1', '#e2e8f0'],
    theme: {
      primary_color: '#0D47A1',
      background_theme: 'default',
      border_radius: 'rounded',
      ai_bubble_bg: '#f1f5f9',
      ai_bubble_text: '#1e293b',
      customer_bubble_bg: '#0D47A1',
      customer_bubble_text: '#ffffff',
      staff_bubble_bg: '#eff6ff',
      staff_bubble_text: '#1e40af',
    },
  },
  {
    id: 'modern',
    label: 'Modern',
    description: 'Tối giản, chuyên nghiệp',
    dots: ['#1a1a2e', '#64748b'],
    theme: {
      primary_color: '#1a1a2e',
      background_theme: 'minimal',
      border_radius: 'rounded',
      ai_bubble_bg: '#ffffff',
      ai_bubble_text: '#0f172a',
      customer_bubble_bg: '#1a1a2e',
      customer_bubble_text: '#ffffff',
      staff_bubble_bg: '#f8fafc',
      staff_bubble_text: '#334155',
    },
  },
  {
    id: 'corporate',
    label: 'Corporate',
    description: 'Doanh nghiệp, tin cậy',
    dots: ['#1d4ed8', '#3b82f6'],
    theme: {
      primary_color: '#1d4ed8',
      background_theme: 'gradient-blue',
      border_radius: 'rounded',
      ai_bubble_bg: '#ffffff',
      ai_bubble_text: '#1e293b',
      customer_bubble_bg: '#1d4ed8',
      customer_bubble_text: '#ffffff',
      staff_bubble_bg: '#dbeafe',
      staff_bubble_text: '#1d4ed8',
    },
  },
  {
    id: 'playful',
    label: 'Playful',
    description: 'Năng động, thân thiện',
    dots: ['#ec4899', '#f59e0b'],
    theme: {
      primary_color: '#ec4899',
      background_theme: 'default',
      border_radius: 'pill',
      ai_bubble_bg: '#fdf2f8',
      ai_bubble_text: '#831843',
      customer_bubble_bg: '#ec4899',
      customer_bubble_text: '#ffffff',
      staff_bubble_bg: '#fef3c7',
      staff_bubble_text: '#92400e',
    },
  },
  {
    id: 'cyber',
    label: 'Cyber',
    description: 'Dark mode, hiện đại',
    dots: ['#111827', '#22d3ee'],
    theme: {
      primary_color: '#22d3ee',
      background_theme: 'dark',
      border_radius: 'sharp',
      ai_bubble_bg: '#1f2937',
      ai_bubble_text: '#e2e8f0',
      customer_bubble_bg: '#22d3ee',
      customer_bubble_text: '#0f172a',
      staff_bubble_bg: '#164e63',
      staff_bubble_text: '#cffafe',
    },
  },
  {
    id: 'nature',
    label: 'Nature',
    description: 'Xanh lá, tươi mát',
    dots: ['#16a34a', '#86efac'],
    theme: {
      primary_color: '#16a34a',
      background_theme: 'gradient-green',
      border_radius: 'rounded',
      ai_bubble_bg: '#f0fdf4',
      ai_bubble_text: '#14532d',
      customer_bubble_bg: '#16a34a',
      customer_bubble_text: '#ffffff',
      staff_bubble_bg: '#dcfce7',
      staff_bubble_text: '#166534',
    },
  },
];

const BACKGROUND_THEMES = [
  { value: 'default',        label: 'Mặc định',  previewClass: 'bg-white border border-slate-200' },
  { value: 'gradient-blue',  label: 'Xanh',      previewClass: 'bg-gradient-to-br from-blue-50 to-blue-100' },
  { value: 'gradient-green', label: 'Xanh lá',   previewClass: 'bg-gradient-to-br from-green-50 to-emerald-100' },
  { value: 'dark',           label: 'Tối',       previewClass: 'bg-gray-900' },
  { value: 'minimal',        label: 'Tối giản',  previewClass: 'bg-slate-50 border border-slate-200' },
] as const;

const widgetTheme = reactive({
  primary_color: '#0D47A1',
  background_theme: 'default' as string,
  border_radius: 'rounded' as string,
  font_family: 'system',
  animation: 'slide',
  ai_bubble_bg: '#ffffff',
  ai_bubble_text: '#1e293b',
  customer_bubble_bg: '',
  customer_bubble_text: '#ffffff',
  staff_bubble_bg: '#eff6ff',
  staff_bubble_text: '#1e40af',
});

const activePresetId = ref<string | null>(null);
let _applyingPreset = false;

function applyPreset(preset: ThemePreset) {
  _applyingPreset = true;
  activePresetId.value = preset.id;
  Object.assign(widgetTheme, preset.theme);
  // Dùng nextTick để đảm bảo Vue flush xong reactivity mới bật lại watch
  nextTick(() => { _applyingPreset = false; });
}

// Khi user chỉnh tay → bỏ active preset (bỏ qua khi đang apply preset)
watch(
  () => ({ ...widgetTheme }),
  () => { if (!_applyingPreset) activePresetId.value = null; },
  { deep: true }
);

const savingTheme = ref(false);

const bgClass = computed(() => {
  const map: Record<string, string> = {
    'default': 'bg-white',
    'gradient-blue': 'bg-gradient-to-br from-blue-50 to-blue-100',
    'gradient-green': 'bg-gradient-to-br from-green-50 to-emerald-100',
    'dark': 'bg-gray-900',
    'minimal': 'bg-slate-50',
  };
  return map[widgetTheme.background_theme] ?? 'bg-white';
});

async function loadAllData() {
  loadingOrg.value = true;
  loadingWidget.value = true;
  try {
    // Single parallel fetch: widget settings + org settings
    const [widgetRes, settingsRes] = await Promise.all([
      apiClient.get('/settings/widget'),
      apiClient.get<{ settings: Record<string, unknown> }>('/settings'),
    ]);

    // Org info — available to all roles via /settings/widget response
    if (widgetRes.data.organization) {
      orgInfo.value = widgetRes.data.organization as OrgInfo;
    }

    // Tagline from general settings (admin only, but safe to read for all)
    const raw = settingsRes.data?.settings ?? {};
    const tag = raw.organization_tagline;
    organizationTagline.value = typeof tag === 'string' ? tag : '';

    // Widget settings
    const ws = widgetRes.data.widget_settings ?? widgetRes.data;
    if (ws && typeof ws === 'object') {
      widgetSettings.value = ws as WidgetSettings;
    }

    // Widget theme (merge stored values, keeping defaults for missing keys)
    const themeStored = widgetRes.data.widget_settings?.theme;
    if (themeStored && typeof themeStored === 'object') {
      Object.assign(widgetTheme, themeStored);
      // Ensure new bubble keys have defaults if not stored yet
      if (!widgetTheme.ai_bubble_bg)         widgetTheme.ai_bubble_bg         = '#ffffff';
      if (!widgetTheme.ai_bubble_text)        widgetTheme.ai_bubble_text        = '#1e293b';
      if (widgetTheme.customer_bubble_bg === undefined) widgetTheme.customer_bubble_bg = '';
      if (!widgetTheme.customer_bubble_text)  widgetTheme.customer_bubble_text  = '#ffffff';
      if (!widgetTheme.staff_bubble_bg)       widgetTheme.staff_bubble_bg       = '#eff6ff';
      if (!widgetTheme.staff_bubble_text)     widgetTheme.staff_bubble_text     = '#1e40af';
    }

    // Proactive chat (source of truth: raw /settings)
    const pcRaw = raw.proactive_chat;
    if (pcRaw && typeof pcRaw === 'object') {
      const pc = pcRaw as { enabled?: unknown; delay_seconds?: unknown; greeting_message?: unknown };
      const enabled = pc.enabled === true || pc.enabled === 'true' || pc.enabled === 1;
      const delayNum = Number(pc.delay_seconds);
      proactiveConfig.value = {
        enabled,
        delay_seconds: Number.isFinite(delayNum) ? Math.min(600, Math.max(5, delayNum)) : 30,
        greeting_message: typeof pc.greeting_message === 'string' ? pc.greeting_message : '',
      };
    }
  } catch (err) {
    console.error(err);
    toast.error('Không tải được cấu hình');
  } finally {
    loadingOrg.value = false;
    loadingWidget.value = false;
  }
}

async function saveWidgetSettings() {
  savingWidget.value = true;
  try {
    await apiClient.put('/settings/widget', widgetSettings.value);
    toast.success('Đã lưu cài đặt widget');
  } catch {
    toast.error('Không thể lưu cài đặt');
  } finally {
    savingWidget.value = false;
  }
}

async function saveProactiveConfig() {
  savingProactive.value = true;
  try {
    // Reka-UI Switch can emit boolean or string; coerce explicitly
    const rawEnabled = proactiveConfig.value.enabled;
    const enabled = Boolean(rawEnabled);
    console.log('[proactive] enabled raw:', rawEnabled, '→', enabled);
    const delay = Number(proactiveConfig.value.delay_seconds);
    const wm = (proactiveConfig.value.greeting_message || '').trim();
    console.log('[proactive] payload:', { enabled, delay, wm });
    await apiClient.put('/settings/proactive', {
      enabled,
      delay_seconds: Number.isFinite(delay) ? delay : 30,
      greeting_message: wm,
    });
    toast.success('Đã lưu cấu hình Proactive Chat');
  } catch (err) {
    console.error(err);
    toast.error('Không thể lưu cấu hình');
  } finally {
    savingProactive.value = false;
  }
}

async function saveTheme() {
  savingTheme.value = true;
  try {
    await apiClient.put('/settings/widget', { ...widgetSettings.value, theme: { ...widgetTheme } });
    toast.success('Đã lưu giao diện widget');
  } catch {
    toast.error('Không thể lưu giao diện widget');
  } finally {
    savingTheme.value = false;
  }
}


function openCommandModal(index?: number) {
  if (index !== undefined && widgetSettings.value.custom_commands[index]) {
    editingCommandIndex.value = index;
    const cmd = widgetSettings.value.custom_commands[index];
    commandForm.value = { name: cmd.name, label: cmd.label, message: cmd.message };
  } else {
    editingCommandIndex.value = null;
    commandForm.value = { name: '/', label: '', message: '' };
  }
  showCommandModal.value = true;
}

function saveCommand() {
  if (!commandForm.value.name.startsWith('/')) commandForm.value.name = '/' + commandForm.value.name;
  if (!commandForm.value.name || !commandForm.value.label || !commandForm.value.message) {
    toast.error('Vui lòng điền đầy đủ thông tin');
    return;
  }
  if (editingCommandIndex.value !== null) {
    widgetSettings.value.custom_commands[editingCommandIndex.value] = { ...commandForm.value };
  } else {
    widgetSettings.value.custom_commands.push({ ...commandForm.value });
  }
  showCommandModal.value = false;
}

function deleteCommand(index: number) {
  widgetSettings.value.custom_commands.splice(index, 1);
}

// Load once on mount; also re-trigger if auth resolves late
let loaded = false;
onMounted(() => {
  void loadAllData();
  loaded = true;
});

// If isAdmin became true after mount (e.g. user loaded async), ensure org data is present
watch(isAdmin, (val) => {
  if (val && loaded && !orgInfo.value.id) void loadAllData();
});
</script>
