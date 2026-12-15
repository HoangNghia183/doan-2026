<template>
  <div class="tag-input-wrapper">
    <div class="tags-container">
      <Badge v-for="(tag, index) in modelValue" :key="index" variant="secondary" class="tag-badge">
        {{ tag }}
        <button @click="removeTag(index)" type="button" class="remove-btn">
          <X class="h-3 w-3" />
        </button>
      </Badge>
      <input
        ref="inputRef"
        v-model="inputValue"
        @keydown.enter.prevent="addTag"
        @keydown.stop.prevent="addTag"
        @keydown.delete="handleBackspace"
        :placeholder="modelValue.length === 0 ? placeholder : ''"
        class="tag-input"
      />
    </div>

    <!-- Recent Tags Suggestions -->
    <div v-if="recentTags.length > 0 && !inputValue" class="recent-tags">
      <span class="recent-label">Gần đây:</span>
      <button
        v-for="tag in recentTags"
        :key="tag"
        @click="addRecentTag(tag)"
        type="button"
        class="recent-tag-btn"
      >
        {{ tag }}
      </button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { X } from 'lucide-vue-next'
import { Badge } from '@/components/ui/badge'
import apiClient from '@/services/api'

const props = defineProps<{
  modelValue: string[]
  placeholder?: string
}>()

const emit = defineEmits<{
  'update:modelValue': [value: string[]]
}>()

const inputValue = ref('')
const inputRef = ref<HTMLInputElement>()
const recentTags = ref<string[]>([])

const addTag = () => {
  const tag = inputValue.value.trim().toLowerCase().replace(/\s+/g, '-')
  if (tag && !props.modelValue.includes(tag)) {
    emit('update:modelValue', [...props.modelValue, tag])
    inputValue.value = ''
  }
}

const removeTag = (index: number) => {
  const newTags = [...props.modelValue]
  newTags.splice(index, 1)
  emit('update:modelValue', newTags)
}

const addRecentTag = (tag: string) => {
  if (!props.modelValue.includes(tag)) {
    emit('update:modelValue', [...props.modelValue, tag])
  }
}

const handleBackspace = () => {
  if (inputValue.value === '' && props.modelValue.length > 0) {
    removeTag(props.modelValue.length - 1)
  }
}

const loadRecentTags = async () => {
  try {
    const response = await apiClient.get('/documents/tags')
    recentTags.value = response.data.recent || []
  } catch (error) {
    console.error('Failed to load recent tags:', error)
  }
}

onMounted(() => {
  loadRecentTags()
})
</script>

<style scoped>
.tag-input-wrapper {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.tags-container {
  display: flex;
  flex-wrap: wrap;
  gap: 0.375rem;
  align-items: center;
  padding: 0.5rem;
  border: 1px solid var(--border);
  border-radius: 0.375rem;
  min-height: 2.5rem;
  background: var(--background);
}

.tags-container:focus-within {
  outline: 2px solid var(--ring);
  outline-offset: 2px;
}

.tag-badge {
  display: flex;
  align-items: center;
  gap: 0.25rem;
  padding-right: 0.25rem;
}

.remove-btn {
  padding: 0.125rem;
  border: none;
  background: transparent;
  cursor: pointer;
  border-radius: 0.125rem;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: background-color 0.2s;
}

.remove-btn:hover {
  background: var(--muted);
}

.tag-input {
  flex: 1;
  min-width: 120px;
  border: none;
  outline: none;
  background: transparent;
  font-size: 0.875rem;
  padding: 0.25rem;
}

.tag-input::placeholder {
  color: var(--muted-foreground);
}

.recent-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 0.375rem;
  align-items: center;
  padding: 0.5rem;
  background: var(--muted) / 0.3;
  border-radius: 0.375rem;
}

.recent-label {
  font-size: 0.75rem;
  color: var(--muted-foreground);
  font-weight: 500;
}

.recent-tag-btn {
  padding: 0.25rem 0.5rem;
  font-size: 0.75rem;
  border: 1px dashed var(--border);
  background: var(--background);
  border-radius: 0.25rem;
  cursor: pointer;
  transition: all 0.2s;
}

.recent-tag-btn:hover {
  background: var(--accent);
  border-color: var(--accent-foreground);
}
</style>
