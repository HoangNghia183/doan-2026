<template>
  <div class="grid grid-cols-7 gap-px bg-muted rounded-lg overflow-hidden h-full">
    <!-- Day Headers -->
    <div
      v-for="day in weekDays"
      :key="day.value"
      class="bg-background p-2 text-center font-medium text-sm border-b"
    >
      <div>{{ day.label }}</div>
      <div class="text-xs text-muted-foreground">{{ getDateForDay(day.value) }}</div>
    </div>

    <!-- Day Columns -->
    <div
      v-for="day in weekDays"
      :key="'col-' + day.value"
      class="bg-background min-h-[400px] p-2 space-y-2"
      :class="{ 'bg-primary/5': isToday(day.value) }"
      @dragover.prevent
      @drop="onDrop($event, day.value)"
    >
      <!-- Schedule Blocks -->
      <div
        v-for="schedule in getSchedulesForDay(day.value)"
        :key="schedule.id"
        class="group relative rounded-lg p-2 text-xs cursor-pointer transition-all hover:shadow-md"
        :class="getScheduleColor(schedule.user_id)"
        draggable="true"
        @dragstart="onDragStart($event, schedule)"
        @click="$emit('edit', schedule)"
      >
        <div class="font-medium truncate">{{ schedule.user_name }}</div>
        <div class="text-muted-foreground">{{ schedule.start_time }} - {{ schedule.end_time }}</div>

        <!-- Delete Button -->
        <button
          v-if="isAdmin"
          class="absolute top-1 right-1 opacity-0 group-hover:opacity-100 transition-opacity p-1 rounded hover:bg-destructive/20"
          @click.stop="$emit('delete', schedule)"
        >
          <X class="h-3 w-3 text-destructive" />
        </button>
      </div>

      <!-- Empty State -->
      <div
        v-if="getSchedulesForDay(day.value).length === 0"
        class="h-full flex items-center justify-center text-muted-foreground text-xs"
      >
        Không có ca
      </div>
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

const weekDays = [
  { value: 0, label: 'CN' },
  { value: 1, label: 'T2' },
  { value: 2, label: 'T3' },
  { value: 3, label: 'T4' },
  { value: 4, label: 'T5' },
  { value: 5, label: 'T6' },
  { value: 6, label: 'T7' },
];

const colors = [
  'bg-blue-100 border-l-4 border-blue-500 dark:bg-blue-950/50',
  'bg-green-100 border-l-4 border-green-500 dark:bg-green-950/50',
  'bg-purple-100 border-l-4 border-purple-500 dark:bg-purple-950/50',
  'bg-orange-100 border-l-4 border-orange-500 dark:bg-orange-950/50',
  'bg-pink-100 border-l-4 border-pink-500 dark:bg-pink-950/50',
  'bg-cyan-100 border-l-4 border-cyan-500 dark:bg-cyan-950/50',
  'bg-amber-100 border-l-4 border-amber-500 dark:bg-amber-950/50',
  'bg-teal-100 border-l-4 border-teal-500 dark:bg-teal-950/50',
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

const getStartOfWeek = () => {
  const d = new Date(props.currentDate);
  const day = d.getDay();
  d.setDate(d.getDate() - day);
  d.setHours(0, 0, 0, 0);
  return d;
};

const getDateForDay = (dayOfWeek: number) => {
  const startOfWeek = getStartOfWeek();
  const date = new Date(startOfWeek);
  date.setDate(date.getDate() + dayOfWeek);
  return `${date.getDate()}/${date.getMonth() + 1}`;
};

const isToday = (dayOfWeek: number) => {
  const today = new Date();
  const startOfWeek = getStartOfWeek();
  const date = new Date(startOfWeek);
  date.setDate(date.getDate() + dayOfWeek);
  return (
    date.getDate() === today.getDate() &&
    date.getMonth() === today.getMonth() &&
    date.getFullYear() === today.getFullYear()
  );
};

const getSchedulesForDay = (dayOfWeek: number) => {
  return props.schedules.filter((s) => s.day_of_week === dayOfWeek);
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
