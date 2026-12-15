<script setup lang="ts">
import { CalendarClock, Clock } from 'lucide-vue-next';
import { AppCard, AppInput, AppSelect, AppIconWrapper } from '@/components/base';

const scheduleEnabled = defineModel<boolean>('scheduleEnabled', { required: true });
const scheduleType = defineModel<string>('scheduleType', { required: true });
const scheduleIntervalHours = defineModel<number>('scheduleIntervalHours', { required: true });
const scheduleIntervalMinutes = defineModel<number>('scheduleIntervalMinutes', { required: true });
const scheduleCronHour = defineModel<number>('scheduleCronHour', { required: true });
const scheduleCronMinute = defineModel<number>('scheduleCronMinute', { required: true });
const scheduleCronDow = defineModel<string>('scheduleCronDow', { required: true });
</script>

<template>
  <AppCard>
    <div class="flex items-center gap-3 mb-5">
      <AppIconWrapper color="orange" size="md" rounded="lg">
        <CalendarClock class="w-4 h-4" />
      </AppIconWrapper>
      <div>
        <h3 class="text-base font-semibold text-foreground font-manrope">Lịch đồng bộ tự động</h3>
        <p class="text-xs text-muted-foreground">Cấu hình đồng bộ sản phẩm tự động theo lịch định kỳ</p>
      </div>
    </div>

    <div class="space-y-4">
      <!-- Enable toggle -->
      <div class="flex items-center gap-3">
        <button
          type="button"
          role="switch"
          :aria-checked="scheduleEnabled"
          @click="scheduleEnabled = !scheduleEnabled"
          class="relative inline-flex h-6 w-11 shrink-0 cursor-pointer rounded-full border-2 border-transparent transition-colors duration-200 focus:outline-none focus:ring-2 focus:ring-[#0D47A1]/30 focus:ring-offset-2"
          :class="scheduleEnabled ? 'bg-primary' : 'bg-slate-300'"
        >
          <span
            class="pointer-events-none inline-block h-5 w-5 transform rounded-full bg-card shadow ring-0 transition duration-200"
            :class="scheduleEnabled ? 'translate-x-5' : 'translate-x-0'"
          />
        </button>
        <label
          class="cursor-pointer text-sm text-secondary-foreground font-manrope"
          @click="scheduleEnabled = !scheduleEnabled"
        >
          {{ scheduleEnabled ? 'Đang bật lịch tự động' : 'Lịch tự động đang tắt' }}
        </label>
      </div>

      <template v-if="scheduleEnabled">
        <!-- Schedule type -->
        <div class="space-y-1.5">
          <label class="text-xs font-semibold text-muted-foreground uppercase tracking-wider font-manrope">
            Kiểu lịch
          </label>
          <AppSelect
            :model-value="scheduleType"
            @update:model-value="scheduleType = $event"
            class="w-48"
          >
            <option value="interval">Định kỳ (interval)</option>
            <option value="cron">Cron schedule</option>
          </AppSelect>
        </div>

        <!-- Interval params -->
        <div v-if="scheduleType === 'interval'" class="grid grid-cols-2 gap-4">
          <div class="space-y-1.5">
            <label class="text-xs font-semibold text-muted-foreground uppercase tracking-wider font-manrope">
              Mỗi X giờ
            </label>
            <AppInput
              :model-value="String(scheduleIntervalHours)"
              @update:model-value="scheduleIntervalHours = Number($event)"
              type="number"
              placeholder="1"
            />
          </div>
          <div class="space-y-1.5">
            <label class="text-xs font-semibold text-muted-foreground uppercase tracking-wider font-manrope">
              Thêm X phút
            </label>
            <AppInput
              :model-value="String(scheduleIntervalMinutes)"
              @update:model-value="scheduleIntervalMinutes = Number($event)"
              type="number"
              placeholder="0"
            />
          </div>
          <p class="col-span-2 text-xs text-muted-foreground">
            Ví dụ: 1 giờ 30 phút → đồng bộ mỗi 90 phút
          </p>
        </div>

        <!-- Cron params -->
        <div v-if="scheduleType === 'cron'" class="grid grid-cols-3 gap-4">
          <div class="space-y-1.5">
            <label class="text-xs font-semibold text-muted-foreground uppercase tracking-wider font-manrope">
              Giờ (0–23)
            </label>
            <AppInput
              :model-value="String(scheduleCronHour)"
              @update:model-value="scheduleCronHour = Number($event)"
              type="number"
              placeholder="2"
            />
          </div>
          <div class="space-y-1.5">
            <label class="text-xs font-semibold text-muted-foreground uppercase tracking-wider font-manrope">
              Phút (0–59)
            </label>
            <AppInput
              :model-value="String(scheduleCronMinute)"
              @update:model-value="scheduleCronMinute = Number($event)"
              type="number"
              placeholder="0"
            />
          </div>
          <div class="space-y-1.5">
            <label class="text-xs font-semibold text-muted-foreground uppercase tracking-wider font-manrope">
              Ngày trong tuần
            </label>
            <AppInput
              :model-value="scheduleCronDow"
              @update:model-value="scheduleCronDow = $event"
              placeholder="mon,wed,fri"
            />
          </div>
          <p class="col-span-3 text-xs text-muted-foreground">
            Ví dụ: giờ=2, phút=0, ngày=mon,wed,fri → đồng bộ lúc 2:00 AM thứ 2, 4, 6
          </p>
        </div>
      </template>
    </div>
  </AppCard>
</template>
