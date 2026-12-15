<template>
  <div class="h-full">
    <!-- Day Headers -->
    <div class="grid grid-cols-7 gap-px mb-2">
      <div
        v-for="day in weekDayLabels"
        :key="day"
        class="text-center text-sm font-medium text-muted-foreground p-2"
      >
        {{ day }}
      </div>
    </div>

    <!-- Calendar Grid -->
    <div class="grid grid-cols-7 gap-px bg-muted rounded-lg overflow-hidden">
      <!-- Empty cells for offset -->
      <div
        v-for="n in firstDayOffset"
        :key="'offset-' + n"
        class="bg-background/50 min-h-[120px] p-1"
      ></div>

      <!-- Day Cells -->
      <div
        v-for="day in daysInMonth"
        :key="day"
        class="bg-background min-h-[120px] p-1 transition-colors"
        :class="{
          'bg-primary/5': isToday(day),
          'ring-2 ring-primary ring-inset': isToday(day),
        }"
        @dragover.prevent
        @drop="onDrop($event, getDayOfWeek(day))"
      >
        <!-- Date Number -->
        <div class="text-sm font-medium mb-1" :class="{ 'text-primary': isToday(day) }">
          {{ day }}
        </div>

        <!-- Schedule Blocks -->
        <div class="space-y-1">
          <div
            v-for="schedule in getSchedulesForDate(day)"
            :key="schedule.id"
            class="group relative rounded px-1.5 py-0.5 text-xs cursor-pointer truncate"
            :class="getScheduleColor(schedule.user_id)"
            draggable="true"
            @dragstart="onDragStart($event, schedule)"
            @click="$emit('edit', schedule)"
          >
            <span class="font-medium">{{ schedule.user_name.split(' ')[0] }}</span>
            <span class="text-muted-foreground ml-1">{{ schedule.start_time }}</span>

            <!-- Delete Button -->
            <button
              v-if="isAdmin"
              class="absolute top-0 right-0 opacity-0 group-hover:opacity-100 transition-opacity p-0.5 rounded hover:bg-destructive/20"
              @click.stop="$emit('delete', schedule)"
            >
              <X class="h-3 w-3 text-destructive" />
            </button>
          </div>

          <!-- More indicator -->
          <div
            v-if="getSchedulesForDate(day).length > 3"
            class="text-xs text-muted-foreground pl-1"
          >
            +{{ getSchedulesForDate(day).length - 3 }} nữa
          </div>
        </div>
      </div>

      <!-- Trailing empty cells -->
      <div
        v-for="n in trailingOffset"
        :key="'trailing-' + n"
        class="bg-background/50 min-h-[120px] p-1"
      ></div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import { X } from 'lucide-vue-next';

interface ScheduleWithUser {
  id: string;
  user_id: string;
  user_name: string;
  user_email: string;
  day_of_week: number;
  start_time: string;
  end_time: string;
  is_active: boolean;
}

const props = defineProps<{
  currentDate: Date;
  schedules: ScheduleWithUser[];
  isAdmin: boolean;
}>();

const emit = defineEmits<{
  (e: 'edit', schedule: ScheduleWithUser): void;
  (e: 'delete', schedule: ScheduleWithUser): void;
  (e: 'drop', scheduleId: string, newDayOfWeek: number): void;
}>();

const weekDayLabels = ['CN', 'T2', 'T3', 'T4', 'T5', 'T6', 'T7'];

const colors = [
  'bg-blue-100 dark:bg-blue-950/50',
  'bg-green-100 dark:bg-green-950/50',
  'bg-purple-100 dark:bg-purple-950/50',
  'bg-orange-100 dark:bg-orange-950/50',
  'bg-pink-100 dark:bg-pink-950/50',
  'bg-cyan-100 dark:bg-cyan-950/50',
  'bg-amber-100 dark:bg-amber-950/50',
  'bg-teal-100 dark:bg-teal-950/50',
];

const userColorMap = computed(() => {
  const map = new Map<string, string>();
  const uniqueUsers = [...new Set(props.schedules.map((s) => s.user_id))];
  uniqueUsers.forEach((userId, index) => {
    map.set(userId, colors[index % colors.length] ?? '');
  });
  return map;
});

const getScheduleColor = (userId: string) => {
  return userColorMap.value.get(userId) || colors[0];
};

const daysInMonth = computed(() => {
  const year = props.currentDate.getFullYear();
  const month = props.currentDate.getMonth();
  return new Date(year, month + 1, 0).getDate();
});

const firstDayOffset = computed(() => {
  const year = props.currentDate.getFullYear();
  const month = props.currentDate.getMonth();
  return new Date(year, month, 1).getDay();
});

const trailingOffset = computed(() => {
  const totalCells = firstDayOffset.value + daysInMonth.value;
  const remainder = totalCells % 7;
  return remainder === 0 ? 0 : 7 - remainder;
});

const isToday = (day: number) => {
  const today = new Date();
  return (
    day === today.getDate() &&
    props.currentDate.getMonth() === today.getMonth() &&
    props.currentDate.getFullYear() === today.getFullYear()
  );
};

const getDayOfWeek = (day: number) => {
  const year = props.currentDate.getFullYear();
  const month = props.currentDate.getMonth();
  return new Date(year, month, day).getDay();
};

const getSchedulesForDate = (day: number) => {
  const dayOfWeek = getDayOfWeek(day);
  return props.schedules.filter((s) => s.day_of_week === dayOfWeek).slice(0, 3);
};

let draggedSchedule: ScheduleWithUser | null = null;

const onDragStart = (event: DragEvent, schedule: ScheduleWithUser) => {
  draggedSchedule = schedule;
  if (event.dataTransfer) {
    event.dataTransfer.effectAllowed = 'move';
    event.dataTransfer.setData('text/plain', schedule.id);
  }
};

const onDrop = (event: DragEvent, dayOfWeek: number) => {
  event.preventDefault();
  if (draggedSchedule && draggedSchedule.day_of_week !== dayOfWeek) {
    emit('drop', draggedSchedule.id, dayOfWeek);
  }
  draggedSchedule = null;
};
</script>
