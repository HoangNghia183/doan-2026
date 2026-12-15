<template>
  <div class="h-full overflow-auto bg-background">
    <!-- Header -->
    <div class="border-b border-border bg-card px-6 py-4">
      <h1 class="text-2xl font-semibold text-foreground">Cài đặt</h1>
      <p class="mt-1 text-sm text-muted-foreground">Configure AI providers, prompts, and system settings</p>
    </div>

    <!-- Tabs -->
    <div class="border-b border-border bg-card px-6">
      <nav class="-mb-px flex gap-8">
        <button
          v-for="tab in tabs"
          :key="tab.id"
          @click="activeTab = tab.id"
          :class="[
            'border-b-2 px-1 py-4 text-sm font-medium transition-colors',
            activeTab === tab.id
              ? 'border-blue-600 text-blue-600'
              : 'border-transparent text-muted-foreground hover:border-gray-300 hover:text-secondary-foreground',
          ]"
        >
          {{ tab.label }}
        </button>
      </nav>
    </div>

    <!-- Tab Content -->
    <div class="p-6">
      <!-- Business Hours Tab -->
      <div v-if="activeTab === 'business-hours'" class="mx-auto max-w-4xl space-y-6">
        <div class="rounded-xl border border-border bg-card p-6">
          <div class="mb-6 flex items-center justify-between">
            <div>
              <h2 class="text-lg font-semibold text-foreground">Business Hours</h2>
              <p class="mt-1 text-sm text-muted-foreground">Configure your operating hours for each day</p>
            </div>
            <button
              @click="openBusinessHoursModal"
              class="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-blue-700"
            >
              Add Hours
            </button>
          </div>

          <div v-if="loadingHours" class="py-8 text-center text-muted-foreground">Loading...</div>
          <div
            v-else-if="businessHours.length === 0"
            class="rounded-lg border-2 border-dashed border-gray-300 py-12 text-center"
          >
            <p class="text-muted-foreground">No business hours configured</p>
          </div>
          <div v-else class="space-y-2">
            <div
              v-for="hours in businessHours"
              :key="hours.id"
              class="flex items-center justify-between rounded-lg border border-border p-4"
            >
              <div class="flex items-center gap-4">
                <span class="w-24 font-medium text-foreground">{{
                  getDayName(hours.day_of_week)
                }}</span>
                <span class="text-muted-foreground">{{ hours.start_time }} - {{ hours.end_time }}</span>
                <span
                  :class="[
                    'rounded-full px-2 py-1 text-xs font-medium',
                    hours.is_active ? 'bg-green-100 text-green-800' : 'bg-gray-100 text-gray-800',
                  ]"
                >
                  {{ hours.is_active ? 'Active' : 'Inactive' }}
                </span>
              </div>
              <button
                @click="deleteBusinessHours(hours.id)"
                class="text-red-600 hover:text-red-700"
              >
                <svg class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    stroke-width="2"
                    d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
                  />
                </svg>
              </button>
            </div>
          </div>
        </div>
      </div>

      <!-- Auto-Replies Tab -->
      <div v-if="activeTab === 'auto-replies'" class="mx-auto max-w-4xl space-y-6">
        <div class="rounded-xl border border-border bg-card p-6">
          <div class="mb-6">
            <h2 class="text-lg font-semibold text-foreground">Auto-Reply Messages</h2>
            <p class="mt-1 text-sm text-muted-foreground">
              Configure automated responses for different scenarios
            </p>
          </div>

          <div v-if="loadingReplies" class="py-8 text-center text-muted-foreground">Loading...</div>
          <div v-else class="space-y-4">
            <div
              v-for="reply in autoReplies"
              :key="reply.id"
              class="rounded-lg border border-border p-4"
            >
              <div class="mb-3 flex items-center justify-between">
                <span class="font-medium text-foreground">{{ getReplyTypeName(reply.type) }}</span>
                <label class="flex items-center gap-2">
                  <input
                    v-model="reply.is_active"
                    @change="updateAutoReply(reply)"
                    type="checkbox"
                    class="h-4 w-4 rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                  />
                  <span class="text-sm text-muted-foreground">Active</span>
                </label>
              </div>
              <textarea
                v-model="reply.message"
                @blur="updateAutoReply(reply)"
                rows="3"
                class="w-full rounded-lg border border-gray-300 px-3 py-2 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
              ></textarea>
            </div>
          </div>
        </div>
      </div>

      <!-- Canned Responses Tab -->
      <div v-if="activeTab === 'canned-responses'" class="mx-auto max-w-4xl space-y-6">
        <div class="rounded-xl border border-border bg-card p-6">
          <div class="mb-6 flex items-center justify-between">
            <div>
              <h2 class="text-lg font-semibold text-foreground">Canned Responses</h2>
              <p class="mt-1 text-sm text-muted-foreground">
                Create quick response templates for common questions
              </p>
            </div>
            <button
              @click="openCannedResponseModal"
              class="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-blue-700"
            >
              Add Response
            </button>
          </div>

          <!-- Search -->
          <div class="mb-4">
            <input
              v-model="cannedSearch"
              type="text"
              placeholder="Search by shortcut, title, or content..."
              class="w-full rounded-lg border border-gray-300 px-4 py-2 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
            />
          </div>

          <div v-if="loadingCanned" class="py-8 text-center text-muted-foreground">Loading...</div>
          <div
            v-else-if="filteredCannedResponses.length === 0"
            class="rounded-lg border-2 border-dashed border-gray-300 py-12 text-center"
          >
            <p class="text-muted-foreground">No canned responses found</p>
          </div>
          <div v-else class="space-y-3">
            <div
              v-for="response in filteredCannedResponses"
              :key="response.id"
              class="rounded-lg border border-border p-4 transition-shadow hover:shadow-md"
            >
              <div class="mb-2 flex items-start justify-between">
                <div class="flex-1">
                  <div class="flex items-center gap-2">
                    <span
                      class="rounded bg-blue-100 px-2 py-1 text-xs font-mono font-medium text-blue-800"
                    >
                      {{ response.shortcut }}
                    </span>
                    <h3 class="font-semibold text-foreground">{{ response.title }}</h3>
                  </div>
                  <p class="mt-2 text-sm text-muted-foreground">{{ response.content }}</p>
                  <div v-if="response.tags && response.tags.length > 0" class="mt-2 flex gap-1">
                    <span
                      v-for="tag in response.tags"
                      :key="tag"
                      class="rounded-full bg-gray-100 px-2 py-0.5 text-xs text-muted-foreground"
                    >
                      {{ tag }}
                    </span>
                  </div>
                  <div class="mt-2 text-xs text-muted-foreground">
                    Used {{ response.usage_count || 0 }} times
                  </div>
                </div>
                <div class="flex gap-2">
                  <button
                    @click="editCannedResponse(response)"
                    class="text-blue-600 hover:text-blue-700"
                  >
                    <svg class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path
                        stroke-linecap="round"
                        stroke-linejoin="round"
                        stroke-width="2"
                        d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"
                      />
                    </svg>
                  </button>
                  <button
                    @click="deleteCannedResponse(response.id)"
                    class="text-red-600 hover:text-red-700"
                  >
                    <svg class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path
                        stroke-linecap="round"
                        stroke-linejoin="round"
                        stroke-width="2"
                        d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
                      />
                    </svg>
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- AI Models Tab -->
      <div v-if="activeTab === 'ai-models'" class="mx-auto max-w-6xl space-y-6">
        <!-- Available Models -->
        <div class="rounded-xl border border-border bg-card p-6">
          <h2 class="mb-4 text-lg font-semibold text-foreground">Available AI Models</h2>
          <div v-if="loadingModels" class="py-8 text-center text-muted-foreground">Loading...</div>
          <div v-else class="overflow-x-auto">
            <table class="min-w-full divide-y divide-gray-200">
              <thead class="bg-background">
                <tr>
                  <th
                    class="px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-muted-foreground"
                  >
                    Model
                  </th>
                  <th
                    class="px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-muted-foreground"
                  >
                    Provider
                  </th>
                  <th
                    class="px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-muted-foreground"
                  >
                    Input Cost
                  </th>
                  <th
                    class="px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-muted-foreground"
                  >
                    Output Cost
                  </th>
                  <th
                    class="px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-muted-foreground"
                  >
                    Context
                  </th>
                </tr>
              </thead>
              <tbody class="divide-y divide-gray-200 bg-card">
                <tr v-for="model in aiModels" :key="model.name">
                  <td class="whitespace-nowrap px-6 py-4 font-medium text-foreground">
                    {{ model.name }}
                  </td>
                  <td class="whitespace-nowrap px-6 py-4 text-sm text-muted-foreground">
                    {{ model.provider }}
                  </td>
                  <td class="whitespace-nowrap px-6 py-4 text-sm text-muted-foreground">
                    ${{ model.input_cost_per_1k }}/1K
                  </td>
                  <td class="whitespace-nowrap px-6 py-4 text-sm text-muted-foreground">
                    ${{ model.output_cost_per_1k }}/1K
                  </td>
                  <td class="whitespace-nowrap px-6 py-4 text-sm text-muted-foreground">
                    {{ model.context_window.toLocaleString() }}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <!-- API Keys -->
        <div class="rounded-xl border border-border bg-card p-6">
          <div class="mb-6 flex items-center justify-between">
            <div>
              <h2 class="text-lg font-semibold text-foreground">API Keys</h2>
              <p class="mt-1 text-sm text-muted-foreground">Manage API keys for different AI providers</p>
            </div>
            <button
              @click="openApiKeyModal"
              class="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-blue-700"
            >
              Add API Key
            </button>
          </div>

          <div v-if="loadingApiKeys" class="py-8 text-center text-muted-foreground">Loading...</div>
          <div
            v-else-if="apiKeys.length === 0"
            class="rounded-lg border-2 border-dashed border-gray-300 py-12 text-center"
          >
            <p class="text-muted-foreground">No API keys configured</p>
          </div>
          <div v-else class="space-y-3">
            <div
              v-for="key in apiKeys"
              :key="key.id"
              class="flex items-center justify-between rounded-lg border border-border p-4"
            >
              <div class="flex items-center gap-4">
                <span class="rounded bg-purple-100 px-3 py-1 text-sm font-medium text-purple-800">
                  {{ key.provider }}
                </span>
                <div>
                  <p class="font-medium text-foreground">{{ key.display_name }}</p>
                  <p class="text-xs text-muted-foreground">
                    Added {{ formatDate(new Date(key.created_at), 'dd/MM/yyyy HH:mm') }}
                  </p>
                </div>
                <span
                  v-if="key.is_primary"
                  class="rounded-full bg-green-100 px-2 py-0.5 text-xs font-medium text-green-800"
                >
                  Primary
                </span>
                <span
                  :class="[
                    'rounded-full px-2 py-0.5 text-xs font-medium',
                    key.is_active ? 'bg-green-100 text-green-800' : 'bg-gray-100 text-gray-800',
                  ]"
                >
                  {{ key.is_active ? 'Active' : 'Inactive' }}
                </span>
              </div>
              <div class="flex gap-2">
                <button @click="editApiKey(key)" class="text-blue-600 hover:text-blue-700">
                  <svg class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path
                      stroke-linecap="round"
                      stroke-linejoin="round"
                      stroke-width="2"
                      d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"
                    />
                  </svg>
                </button>
                <button @click="deleteApiKey(key.id)" class="text-red-600 hover:text-red-700">
                  <svg class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path
                      stroke-linecap="round"
                      stroke-linejoin="round"
                      stroke-width="2"
                      d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
                    />
                  </svg>
                </button>
              </div>
            </div>
          </div>
        </div>

        <!-- API Usage -->
        <div class="rounded-xl border border-border bg-card p-6">
          <h2 class="mb-4 text-lg font-semibold text-foreground">API Usage Overview</h2>
          <div v-if="loadingUsage" class="py-8 text-center text-muted-foreground">Loading...</div>
          <div v-else>
            <div class="mb-6 grid grid-cols-3 gap-4">
              <div class="rounded-lg bg-blue-50 p-4">
                <p class="text-sm text-blue-600">Total Cost</p>
                <p class="mt-1 text-2xl font-bold text-blue-900">
                  ${{ apiUsage.total_cost_usd.toFixed(2) }}
                </p>
              </div>
              <div class="rounded-lg bg-green-50 p-4">
                <p class="text-sm text-green-600">Total Tokens</p>
                <p class="mt-1 text-2xl font-bold text-green-900">
                  {{ apiUsage.total_tokens.toLocaleString() }}
                </p>
              </div>
              <div class="rounded-lg bg-purple-50 p-4">
                <p class="text-sm text-purple-600">Total Requests</p>
                <p class="mt-1 text-2xl font-bold text-purple-900">
                  {{ apiUsage.total_requests.toLocaleString() }}
                </p>
              </div>
            </div>
            <div v-if="Object.keys(apiUsage.by_model).length > 0" class="space-y-2">
              <h3 class="text-sm font-medium text-secondary-foreground">Usage by Model</h3>
              <div
                v-for="(data, model) in apiUsage.by_model"
                :key="model"
                class="flex items-center justify-between rounded-lg border border-border p-3"
              >
                <span class="font-medium text-foreground">{{ model }}</span>
                <div class="flex gap-6 text-sm text-muted-foreground">
                  <span>{{ data.count }} requests</span>
                  <span>{{ data.tokens.toLocaleString() }} tokens</span>
                  <span class="font-semibold text-foreground">${{ data.cost_usd.toFixed(4) }}</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Prompts Tab -->
      <div v-if="activeTab === 'prompts'" class="mx-auto max-w-4xl space-y-6">
        <div class="rounded-xl border border-border bg-card p-6">
          <div class="mb-6 flex items-center justify-between">
            <div>
              <h2 class="text-lg font-semibold text-foreground">Prompt Templates</h2>
              <p class="mt-1 text-sm text-muted-foreground">
                Manage AI prompt templates with variable support
              </p>
            </div>
            <button
              @click="openPromptModal"
              class="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-blue-700"
            >
              Add Prompt
            </button>
          </div>

          <!-- Type Filter -->
          <div class="mb-4 flex items-center gap-4">
            <select
              v-model="promptTypeFilter"
              @change="loadPrompts"
              class="rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
            >
              <option value="">All Types</option>
              <option value="system">System</option>
              <option value="user">User</option>
              <option value="assistant">Assistant</option>
            </select>
            <label class="flex items-center gap-2 text-sm text-muted-foreground">
              <input
                v-model="showInactivePrompts"
                @change="loadPrompts"
                type="checkbox"
                class="h-4 w-4 rounded border-gray-300 text-blue-600 focus:ring-blue-500"
              />
              Show inactive
            </label>
          </div>

          <div v-if="loadingPrompts" class="py-8 text-center text-muted-foreground">Loading...</div>
          <div
            v-else-if="prompts.length === 0"
            class="rounded-lg border-2 border-dashed border-gray-300 py-12 text-center"
          >
            <svg
              class="mx-auto h-12 w-12 text-gray-400"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
            >
              <path
                stroke-linecap="round"
                stroke-linejoin="round"
                stroke-width="2"
                d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
              />
            </svg>
            <p class="mt-4 text-muted-foreground">No prompts found</p>
            <button
              @click="openPromptModal"
              class="mt-2 text-sm font-medium text-blue-600 hover:text-blue-700"
            >
              Create your first prompt
            </button>
          </div>
          <div v-else class="space-y-3">
            <div
              v-for="prompt in prompts"
              :key="prompt.id"
              :class="[
                'rounded-lg border p-4 transition-shadow hover:shadow-md',
                prompt.is_active ? 'border-border' : 'border-border bg-background opacity-60',
              ]"
            >
              <div class="mb-3 flex items-start justify-between">
                <div class="flex-1">
                  <div class="flex items-center gap-2">
                    <h3 class="font-semibold text-foreground">{{ prompt.name }}</h3>
                    <span
                      :class="[
                        'rounded px-2 py-0.5 text-xs font-medium',
                        prompt.type === 'system'
                          ? 'bg-purple-100 text-purple-800'
                          : prompt.type === 'user'
                            ? 'bg-blue-100 text-blue-800'
                            : 'bg-green-100 text-green-800',
                      ]"
                    >
                      {{ prompt.type }}
                    </span>
                    <span
                      v-if="prompt.is_default"
                      class="rounded-full bg-yellow-100 px-2 py-0.5 text-xs font-medium text-yellow-800"
                    >
                      Default
                    </span>
                    <span
                      v-if="!prompt.is_active"
                      class="rounded-full bg-gray-100 px-2 py-0.5 text-xs font-medium text-muted-foreground"
                    >
                      Inactive
                    </span>
                  </div>
                  <div
                    v-if="prompt.variables && prompt.variables.length > 0"
                    class="mt-2 flex flex-wrap gap-1"
                  >
                    <span
                      v-for="variable in prompt.variables"
                      :key="variable"
                      class="rounded bg-gray-100 px-2 py-0.5 font-mono text-xs text-muted-foreground"
                    >
                      {{ '{' }}{{ variable }}{{ '}' }}
                    </span>
                  </div>
                </div>
                <div class="flex gap-2">
                  <button
                    @click="testPrompt(prompt)"
                    class="text-purple-600 hover:text-purple-700"
                    title="Test render"
                  >
                    <svg class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path
                        stroke-linecap="round"
                        stroke-linejoin="round"
                        stroke-width="2"
                        d="M14.752 11.168l-3.197-2.132A1 1 0 0010 9.87v4.263a1 1 0 001.555.832l3.197-2.132a1 1 0 000-1.664z"
                      />
                      <path
                        stroke-linecap="round"
                        stroke-linejoin="round"
                        stroke-width="2"
                        d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
                      />
                    </svg>
                  </button>
                  <button
                    @click="duplicatePrompt(prompt.id)"
                    class="text-muted-foreground hover:text-secondary-foreground"
                    title="Duplicate"
                  >
                    <svg class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path
                        stroke-linecap="round"
                        stroke-linejoin="round"
                        stroke-width="2"
                        d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"
                      />
                    </svg>
                  </button>
                  <button @click="editPrompt(prompt)" class="text-blue-600 hover:text-blue-700">
                    <svg class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path
                        stroke-linecap="round"
                        stroke-linejoin="round"
                        stroke-width="2"
                        d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"
                      />
                    </svg>
                  </button>
                  <button @click="deletePrompt(prompt.id)" class="text-red-600 hover:text-red-700">
                    <svg class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path
                        stroke-linecap="round"
                        stroke-linejoin="round"
                        stroke-width="2"
                        d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
                      />
                    </svg>
                  </button>
                </div>
              </div>
              <div class="rounded-lg bg-background p-3">
                <pre class="whitespace-pre-wrap font-mono text-xs text-secondary-foreground"
                  >{{ prompt.template.substring(0, 300)
                  }}{{ prompt.template.length > 300 ? '...' : '' }}</pre
                >
              </div>
              <div class="mt-2 flex items-center justify-between text-xs text-muted-foreground">
                <span
                  >Updated: {{ formatDate(new Date(prompt.updated_at), 'dd/MM/yyyy HH:mm') }}</span
                >
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Staff Management Tab (Admin only) -->
      <div v-if="activeTab === 'staff' && isAdmin" class="mx-auto max-w-4xl space-y-6">
        <div class="rounded-xl border border-border bg-card p-6">
          <div class="mb-6 flex items-center justify-between">
            <div>
              <h2 class="text-lg font-semibold text-foreground">Quản lý nhân viên</h2>
              <p class="mt-1 text-sm text-muted-foreground">Thêm, sửa, xóa nhân viên trong hệ thống</p>
            </div>
            <button
              @click="openStaffModal"
              class="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-blue-700"
            >
              Thêm nhân viên
            </button>
          </div>

          <div v-if="loadingStaff" class="py-8 text-center text-muted-foreground">Đang tải...</div>
          <div
            v-else-if="staffList.length === 0"
            class="rounded-lg border-2 border-dashed border-gray-300 py-12 text-center"
          >
            <p class="text-muted-foreground">Chưa có nhân viên nào</p>
          </div>
          <div v-else class="space-y-3">
            <div
              v-for="staff in staffList"
              :key="staff.id"
              class="rounded-lg border border-border p-4"
            >
              <div class="flex items-start justify-between">
                <div class="flex-1">
                  <div class="flex items-center gap-3">
                    <div
                      class="flex h-10 w-10 items-center justify-center rounded-full bg-blue-100 text-blue-600 font-semibold"
                    >
                      {{ getInitials(staff.full_name || staff.email) }}
                    </div>
                    <div>
                      <p class="font-medium text-foreground">{{ staff.full_name || staff.email }}</p>
                      <p class="text-sm text-muted-foreground">{{ staff.email }}</p>
                    </div>
                  </div>
                  <div class="mt-3 flex flex-wrap gap-2">
                    <span
                      :class="[
                        'rounded-full px-2 py-1 text-xs font-medium',
                        staff.is_active
                          ? 'bg-green-100 text-green-800'
                          : 'bg-gray-100 text-gray-800',
                      ]"
                    >
                      {{ staff.is_active ? 'Hoạt động' : 'Không hoạt động' }}
                    </span>
                  </div>
                </div>
                <div class="flex gap-2">
                  <button
                    @click="editStaff(staff)"
                    class="rounded-lg border border-gray-300 px-3 py-1.5 text-sm font-medium text-secondary-foreground hover:bg-background"
                  >
                    Sửa
                  </button>
                  <button
                    @click="deleteStaff(staff.id)"
                    class="rounded-lg border border-red-300 px-3 py-1.5 text-sm font-medium text-red-600 hover:bg-red-50"
                  >
                    Xóa
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Widget Settings Tab -->
      <div v-if="activeTab === 'widget' && isAdmin" class="mx-auto max-w-4xl space-y-6">
        <div class="rounded-xl border border-border bg-card p-6">
          <div class="mb-6">
            <h2 class="text-lg font-semibold text-foreground">Cài đặt Widget Chat</h2>
            <p class="mt-1 text-sm text-muted-foreground">
              Cấu hình các tùy chọn cho widget chat trên website
            </p>
          </div>

          <div v-if="loadingWidget" class="py-8 text-center text-muted-foreground">Đang tải...</div>
          <div v-else class="space-y-6">
            <!-- Escalate Command Settings -->
            <div class="border-b border-border pb-6">
              <h3 class="text-md font-medium text-foreground mb-4">Lệnh gọi nhân viên</h3>

              <div class="space-y-4">
                <div class="flex items-center justify-between">
                  <div>
                    <label class="font-medium text-secondary-foreground">Cho phép sử dụng lệnh</label>
                    <p class="text-sm text-muted-foreground">Khách hàng có thể gõ lệnh để gọi nhân viên</p>
                  </div>
                  <label class="relative inline-flex items-center cursor-pointer">
                    <input
                      type="checkbox"
                      v-model="widgetSettings.escalate_command_enabled"
                      class="sr-only peer"
                    />
                    <div
                      class="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-blue-300 rounded-full peer peer-checked:after:translate-x-full rtl:peer-checked:after:-translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:start-[2px] after:bg-card after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-colors peer-checked:bg-blue-600"
                    ></div>
                  </label>
                </div>

                <div v-if="widgetSettings.escalate_command_enabled" class="grid grid-cols-2 gap-4">
                  <div>
                    <label class="block text-sm font-medium text-secondary-foreground mb-1">Tên lệnh</label>
                    <input
                      v-model="widgetSettings.escalate_command_name"
                      type="text"
                      class="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20"
                      placeholder="/gapnhanvien"
                    />
                    <p class="mt-1 text-xs text-muted-foreground">Ví dụ: /gapnhanvien, /hotro, /agent</p>
                  </div>

                  <div>
                    <label class="block text-sm font-medium text-secondary-foreground mb-1"
                      >Số tin nhắn tối thiểu</label
                    >
                    <input
                      v-model.number="widgetSettings.min_messages_before_escalate"
                      type="number"
                      min="0"
                      max="10"
                      class="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20"
                    />
                    <p class="mt-1 text-xs text-muted-foreground">
                      Khách phải chat đủ số tin này trước khi dùng lệnh
                    </p>
                  </div>
                </div>
              </div>
            </div>

            <!-- Escalate Button Settings -->
            <div class="border-b border-border pb-6">
              <h3 class="text-md font-medium text-foreground mb-4">Nút gặp nhân viên</h3>

              <div class="flex items-center justify-between">
                <div>
                  <label class="font-medium text-secondary-foreground">Hiển thị nút</label>
                  <p class="text-sm text-muted-foreground">Hiển thị nút "Gặp NV" trên header của widget</p>
                </div>
                <label class="relative inline-flex items-center cursor-pointer">
                  <input
                    type="checkbox"
                    v-model="widgetSettings.show_escalate_button"
                    class="sr-only peer"
                  />
                  <div
                    class="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-blue-300 rounded-full peer peer-checked:after:translate-x-full rtl:peer-checked:after:-translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:start-[2px] after:bg-card after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-colors peer-checked:bg-blue-600"
                  ></div>
                </label>
              </div>
            </div>

            <!-- Custom Messages -->
            <div class="border-b border-border pb-6">
              <h3 class="text-md font-medium text-foreground mb-4">Tùy chỉnh thông báo</h3>

              <div class="space-y-4">
                <div>
                  <label class="block text-sm font-medium text-secondary-foreground mb-1"
                    >Tin nhắn chào mừng</label
                  >
                  <input
                    v-model="widgetSettings.welcome_message"
                    type="text"
                    class="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20"
                    placeholder="Để trống để sử dụng mặc định"
                  />
                </div>

                <div>
                  <label class="block text-sm font-medium text-secondary-foreground mb-1"
                    >Placeholder ô nhập</label
                  >
                  <input
                    v-model="widgetSettings.placeholder_text"
                    type="text"
                    class="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20"
                    placeholder="Để trống để sử dụng mặc định"
                  />
                </div>
              </div>
            </div>

            <!-- Custom Commands -->
            <div class="pb-6">
              <div class="flex items-center justify-between mb-4">
                <div>
                  <h3 class="text-md font-medium text-foreground">Lệnh nhanh tùy chỉnh</h3>
                  <p class="text-sm text-muted-foreground">Thêm các lệnh / để khách hàng nhắn nhanh</p>
                </div>
                <button
                  @click="openCommandModal()"
                  class="rounded-lg bg-blue-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-blue-700"
                >
                  Thêm lệnh
                </button>
              </div>

              <div
                v-if="widgetSettings.custom_commands.length === 0"
                class="rounded-lg border-2 border-dashed border-gray-300 py-8 text-center"
              >
                <p class="text-muted-foreground">Chưa có lệnh nào. Ví dụ: /privacy, /terms, /lienhe</p>
              </div>
              <div v-else class="space-y-2">
                <div
                  v-for="(cmd, index) in widgetSettings.custom_commands"
                  :key="index"
                  class="flex items-center justify-between rounded-lg border border-border p-3"
                >
                  <div class="flex-1 min-w-0">
                    <div class="flex items-center gap-2">
                      <span class="font-mono text-sm font-medium text-blue-600">{{
                        cmd.name
                      }}</span>
                      <span class="text-sm text-muted-foreground">{{ cmd.label }}</span>
                    </div>
                    <p class="text-xs text-gray-400 truncate mt-1">{{ cmd.message }}</p>
                  </div>
                  <div class="flex gap-2 ml-4">
                    <button
                      @click="openCommandModal(index)"
                      class="text-sm text-blue-600 hover:text-blue-700"
                    >
                      Sửa
                    </button>
                    <button
                      @click="deleteCommand(index)"
                      class="text-sm text-red-600 hover:text-red-700"
                    >
                      Xóa
                    </button>
                  </div>
                </div>
              </div>
            </div>

            <!-- Save Button -->
            <div class="flex justify-end pt-4 border-t border-border">
              <button
                @click="saveWidgetSettings"
                :disabled="savingWidget"
                class="rounded-lg bg-blue-600 px-6 py-2 text-sm font-medium text-white transition-colors hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {{ savingWidget ? 'Đang lưu...' : 'Lưu cài đặt' }}
              </button>
            </div>
          </div>
        </div>
      </div>

      <!-- Webhooks Tab -->
      <div v-if="activeTab === 'webhooks'" class="mx-auto max-w-4xl space-y-6">
        <div class="rounded-xl border border-border bg-card p-6">
          <div class="mb-6 flex items-center justify-between">
            <div>
              <h2 class="text-lg font-semibold text-foreground">n8n Webhooks</h2>
              <p class="mt-1 text-sm text-muted-foreground">Integrate with n8n automation workflows</p>
            </div>
            <button
              @click="openWebhookModal"
              class="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-blue-700"
            >
              Register Webhook
            </button>
          </div>

          <div v-if="loadingWebhooks" class="py-8 text-center text-muted-foreground">Loading...</div>
          <div
            v-else-if="webhooks.length === 0"
            class="rounded-lg border-2 border-dashed border-gray-300 py-12 text-center"
          >
            <p class="text-muted-foreground">No webhooks registered</p>
          </div>
          <div v-else class="space-y-3">
            <div
              v-for="webhook in webhooks"
              :key="webhook.id"
              class="rounded-lg border border-border p-4"
            >
              <div class="mb-3 flex items-start justify-between">
                <div class="flex-1">
                  <p class="font-medium text-foreground">{{ webhook.url }}</p>
                  <div class="mt-2 flex flex-wrap gap-1">
                    <span
                      v-for="event in webhook.events"
                      :key="event"
                      class="rounded-full bg-blue-100 px-2 py-0.5 text-xs text-blue-800"
                    >
                      {{ event }}
                    </span>
                  </div>
                </div>
                <button @click="deleteWebhook(webhook.url)" class="text-red-600 hover:text-red-700">
                  <svg class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path
                      stroke-linecap="round"
                      stroke-linejoin="round"
                      stroke-width="2"
                      d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
                    />
                  </svg>
                </button>
              </div>
              <div class="flex items-center gap-2 text-xs text-muted-foreground">
                <span :class="webhook.active ? 'text-green-600' : 'text-gray-400'">●</span>
                <span>{{ webhook.active ? 'Active' : 'Inactive' }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Business Hours Modal -->
    <Modal
      v-model="showBusinessHoursModal"
      title="Add Business Hours"
      confirm-text="Save"
      @confirm="saveBusinessHours"
      :confirm-disabled="!hoursForm.day_of_week || !hoursForm.start_time || !hoursForm.end_time"
    >
      <div class="space-y-4">
        <div>
          <label class="mb-1 block text-sm font-medium text-secondary-foreground">Day of Week</label>
          <select
            v-model.number="hoursForm.day_of_week"
            class="w-full rounded-lg border border-gray-300 px-3 py-2 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
          >
            <option :value="null">Select day</option>
            <option v-for="(day, index) in daysOfWeek" :key="index" :value="index">
              {{ day }}
            </option>
          </select>
        </div>
        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="mb-1 block text-sm font-medium text-secondary-foreground">Start Time</label>
            <input
              v-model="hoursForm.start_time"
              type="time"
              class="w-full rounded-lg border border-gray-300 px-3 py-2 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
            />
          </div>
          <div>
            <label class="mb-1 block text-sm font-medium text-secondary-foreground">End Time</label>
            <input
              v-model="hoursForm.end_time"
              type="time"
              class="w-full rounded-lg border border-gray-300 px-3 py-2 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
            />
          </div>
        </div>
      </div>
    </Modal>

    <!-- Staff Modal -->
    <Modal
      v-model="showStaffModal"
      :title="editingStaff ? 'Sửa nhân viên' : 'Thêm nhân viên'"
      confirm-text="Lưu"
      @confirm="saveStaff"
      :confirm-disabled="!staffForm.email || !staffForm.password || !staffForm.full_name"
    >
      <div class="space-y-4">
        <div>
          <label class="mb-1 block text-sm font-medium text-secondary-foreground">Email *</label>
          <input
            v-model="staffForm.email"
            type="email"
            placeholder="staff@example.com"
            class="w-full rounded-lg border border-gray-300 px-3 py-2 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
          />
        </div>
        <div>
          <label class="mb-1 block text-sm font-medium text-secondary-foreground">Họ tên *</label>
          <input
            v-model="staffForm.full_name"
            type="text"
            placeholder="Nguyễn Văn A"
            class="w-full rounded-lg border border-gray-300 px-3 py-2 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
          />
        </div>
        <div>
          <label class="mb-1 block text-sm font-medium text-secondary-foreground">
            Mật khẩu {{ editingStaff ? '(để trống nếu không đổi)' : '*' }}
          </label>
          <input
            v-model="staffForm.password"
            type="password"
            placeholder="••••••••"
            class="w-full rounded-lg border border-gray-300 px-3 py-2 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
          />
        </div>
        <div class="flex items-center gap-4">
          <label class="flex items-center gap-2">
            <input
              v-model="staffForm.is_active"
              type="checkbox"
              class="h-4 w-4 rounded border-gray-300 text-blue-600 focus:ring-blue-500"
            />
            <span class="text-sm text-secondary-foreground">Hoạt động</span>
          </label>
        </div>
      </div>
    </Modal>

    <!-- Canned Response Modal -->
    <Modal
      v-model="showCannedModal"
      :title="editingCanned ? 'Edit Canned Response' : 'Add Canned Response'"
      confirm-text="Save"
      @confirm="saveCannedResponse"
      :confirm-disabled="!cannedForm.shortcut || !cannedForm.title || !cannedForm.content"
    >
      <div class="space-y-4">
        <div>
          <label class="mb-1 block text-sm font-medium text-secondary-foreground">Shortcut *</label>
          <div class="flex items-center gap-2">
            <span class="text-muted-foreground">/</span>
            <input
              v-model="cannedForm.shortcut"
              type="text"
              placeholder="greeting"
              class="flex-1 rounded-lg border border-gray-300 px-3 py-2 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
            />
          </div>
        </div>
        <div>
          <label class="mb-1 block text-sm font-medium text-secondary-foreground">Title *</label>
          <input
            v-model="cannedForm.title"
            type="text"
            placeholder="Greeting Message"
            class="w-full rounded-lg border border-gray-300 px-3 py-2 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
          />
        </div>
        <div>
          <label class="mb-1 block text-sm font-medium text-secondary-foreground">Content *</label>
          <textarea
            v-model="cannedForm.content"
            rows="4"
            placeholder="Hello! How can I help you today?"
            class="w-full rounded-lg border border-gray-300 px-3 py-2 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
          ></textarea>
        </div>
        <div>
          <label class="mb-1 block text-sm font-medium text-secondary-foreground">Tags (comma-separated)</label>
          <input
            v-model="cannedForm.tagsInput"
            type="text"
            placeholder="greeting, support"
            class="w-full rounded-lg border border-gray-300 px-3 py-2 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
          />
        </div>
      </div>
    </Modal>

    <!-- Prompt Template Modal -->
    <Modal
      v-model="showPromptModal"
      :title="editingPrompt ? 'Edit Prompt Template' : 'Add Prompt Template'"
      confirm-text="Save"
      @confirm="savePrompt"
      :confirm-disabled="!promptForm.name || !promptForm.template"
    >
      <div class="space-y-4">
        <div>
          <label class="mb-1 block text-sm font-medium text-secondary-foreground">Name *</label>
          <input
            v-model="promptForm.name"
            type="text"
            placeholder="System Prompt - E-commerce"
            class="w-full rounded-lg border border-gray-300 px-3 py-2 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
          />
        </div>
        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="mb-1 block text-sm font-medium text-secondary-foreground">Type *</label>
            <select
              v-model="promptForm.type"
              class="w-full rounded-lg border border-gray-300 px-3 py-2 focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
            >
              <option value="system">System</option>
              <option value="user">User</option>
              <option value="assistant">Assistant</option>
            </select>
          </div>
          <div class="flex items-end">
            <label class="flex items-center gap-2">
              <input
                v-model="promptForm.is_default"
                type="checkbox"
                class="h-4 w-4 rounded border-gray-300 text-blue-600 focus:ring-blue-500"
              />
              <span class="text-sm text-secondary-foreground">Set as default</span>
            </label>
          </div>
        </div>
        <div>
          <label class="mb-1 block text-sm font-medium text-secondary-foreground">Template *</label>
          <p class="mb-2 text-xs text-muted-foreground">Use {"{"}variable_name{"}"} syntax for variables</p>
          <textarea
            v-model="promptForm.template"
            rows="10"
            placeholder="You are a helpful AI assistant for {organization_name}..."
            class="w-full rounded-lg border border-gray-300 px-3 py-2 font-mono text-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
          ></textarea>
        </div>
      </div>
    </Modal>

    <!-- Test Prompt Modal -->
    <Modal
      v-model="showTestPromptModal"
      title="Test Prompt Render"
      confirm-text="Render"
      @confirm="renderTestPrompt"
    >
      <div v-if="testPromptData.prompt" class="space-y-4">
        <div class="rounded-lg bg-background p-3">
          <p class="text-sm font-medium text-secondary-foreground">{{ testPromptData.prompt.name }}</p>
        </div>

        <div v-if="testPromptData.prompt.variables.length > 0" class="space-y-3">
          <p class="text-sm font-medium text-secondary-foreground">Variables:</p>
          <div v-for="variable in testPromptData.prompt.variables" :key="variable">
            <label class="mb-1 block text-xs font-medium text-muted-foreground"
              >{{ '{' }}{{ variable }}{{ '}' }}}</label
            >
            <input
              v-model="testPromptData.variables[variable]"
              type="text"
              :placeholder="variable"
              class="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
            />
          </div>
        </div>
        <div v-else class="text-sm text-muted-foreground">No variables in this template</div>

        <div v-if="testPromptData.rendered" class="space-y-2">
          <p class="text-sm font-medium text-secondary-foreground">Rendered Output:</p>
          <div class="max-h-64 overflow-auto rounded-lg bg-gray-900 p-4">
            <pre class="whitespace-pre-wrap font-mono text-sm text-green-400">{{
              testPromptData.rendered
            }}</pre>
          </div>
        </div>
      </div>
    </Modal>

    <!-- Custom Command Modal -->
    <Modal
      v-model="showCommandModal"
      :title="editingCommandIndex !== null ? 'Sửa lệnh' : 'Thêm lệnh mới'"
      hide-footer
      @close="showCommandModal = false"
    >
      <div class="space-y-4">
        <div>
          <label class="mb-1 block text-sm font-medium text-secondary-foreground">Tên lệnh</label>
          <input
            v-model="commandForm.name"
            type="text"
            class="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
            placeholder="/privacy"
          />
          <p class="mt-1 text-xs text-muted-foreground">Bắt đầu bằng / (ví dụ: /privacy, /terms)</p>
        </div>
        <div>
          <label class="mb-1 block text-sm font-medium text-secondary-foreground">Mô tả</label>
          <input
            v-model="commandForm.label"
            type="text"
            class="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
            placeholder="Chính sách bảo mật"
          />
          <p class="mt-1 text-xs text-muted-foreground">Hiển thị trong danh sách gợi ý</p>
        </div>
        <div>
          <label class="mb-1 block text-sm font-medium text-secondary-foreground">Tin nhắn gửi</label>
          <textarea
            v-model="commandForm.message"
            rows="3"
            class="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
            placeholder="Tôi muốn biết về chính sách bảo mật"
          ></textarea>
          <p class="mt-1 text-xs text-muted-foreground">Tin nhắn được gửi khi khách chọn lệnh này</p>
        </div>
        <div class="flex justify-end gap-3 pt-4">
          <button
            @click="showCommandModal = false"
            class="rounded-lg border border-gray-300 px-4 py-2 text-sm font-medium text-secondary-foreground hover:bg-background"
          >
            Hủy
          </button>
          <button
            @click="saveCommand"
            class="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
          >
            {{ editingCommandIndex !== null ? 'Cập nhật' : 'Thêm' }}
          </button>
        </div>
      </div>
    </Modal>
  </div>
</template>

<script setup lang="ts">
import {
  computed,
  onMounted,
  ref,
} from 'vue';

import { toast } from 'vue-sonner';

import Modal from '@/components/Modal.vue';
import { useAuth } from '@/composables/useAuth';
import { confirmDialog } from '@/lib/confirm-dialog';
import apiClient from '@/services/api';
import type { CannedResponse } from '@/types/conversation';
import type {
  AIModel,
  ApiKey,
  ApiUsage,
  AutoReply,
  BusinessHours,
  PromptTemplate,
  Staff,
  Webhook,
} from '@/types/settings';
import { getInitials } from '@/utils/format';
import { formatDate } from '@vueuse/core';

const { isTenantAdmin: isAdmin } = useAuth()

const activeTab = ref('business-hours')
const tabs = computed(() => {
  const baseTabs = [
    { id: 'business-hours', label: 'Giờ làm việc' },
    { id: 'auto-replies', label: 'Tự động trả lời' },
    { id: 'canned-responses', label: 'Phản hồi nhanh' },
    { id: 'ai-models', label: 'Mô hình AI' },
    { id: 'prompts', label: 'Prompt' },
    { id: 'webhooks', label: 'Webhooks' },
  ]
  if (isAdmin.value) {
    baseTabs.push({ id: 'staff', label: 'Nhân viên' })
    baseTabs.push({ id: 'widget', label: 'Widget Chat' })
  }
  return baseTabs
})

// Business Hours
const businessHours = ref<BusinessHours[]>([])
const loadingHours = ref(false)
const showBusinessHoursModal = ref(false)
const hoursForm = ref({
  day_of_week: null as number | null,
  start_time: '',
  end_time: '',
})
const daysOfWeek = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']

// Auto-Replies
const autoReplies = ref<AutoReply[]>([])
const loadingReplies = ref(false)

// Canned Responses
const cannedResponses = ref<CannedResponse[]>([])
const loadingCanned = ref(false)
const showCannedModal = ref(false)
const editingCanned = ref<string | null>(null)
const cannedSearch = ref('')
const cannedForm = ref({
  shortcut: '',
  title: '',
  content: '',
  tagsInput: '',
})

// Staff Management
const staffList = ref<Staff[]>([])
const loadingStaff = ref(false)
const showStaffModal = ref(false)
const editingStaff = ref<string | null>(null)
const staffForm = ref({
  email: '',
  full_name: '',
  password: '',
  is_active: true,
})

// Widget Settings
interface CustomCommand {
  name: string
  label: string
  message: string
}

interface WidgetSettings {
  escalate_command_enabled: boolean
  escalate_command_name: string
  min_messages_before_escalate: number
  show_escalate_button: boolean
  welcome_message: string | null
  placeholder_text: string | null
  custom_commands: CustomCommand[]
}

const widgetSettings = ref<WidgetSettings>({
  escalate_command_enabled: true,
  escalate_command_name: '/gapnhanvien',
  min_messages_before_escalate: 2,
  show_escalate_button: true,
  welcome_message: null,
  placeholder_text: null,
  custom_commands: [],
})
const loadingWidget = ref(false)
const savingWidget = ref(false)
const showCommandModal = ref(false)
const editingCommandIndex = ref<number | null>(null)
const commandForm = ref<CustomCommand>({
  name: '',
  label: '',
  message: '',
})

const filteredCannedResponses = computed(() => {
  if (!cannedSearch.value) return cannedResponses.value

  const query = cannedSearch.value.toLowerCase()
  return cannedResponses.value.filter(
    (r) =>
      r.shortcut.toLowerCase().includes(query) ||
      r.title.toLowerCase().includes(query) ||
      r.content.toLowerCase().includes(query),
  )
})

const getDayName = (day: number) => daysOfWeek[day]

const getReplyTypeName = (type: string) => {
  const names: Record<string, string> = {
    outside_hours: 'Outside Business Hours',
    greeting: 'Greeting Message',
    away: 'Away Message',
  }
  return names[type] || type
}

// Business Hours Functions
const loadBusinessHours = async () => {
  loadingHours.value = true
  try {
    const response = await apiClient.get('/business-hours')
    businessHours.value = response.data
  } catch (error) {
    console.error('Failed to load business hours:', error)
  } finally {
    loadingHours.value = false
  }
}

const openBusinessHoursModal = () => {
  hoursForm.value = { day_of_week: null, start_time: '', end_time: '' }
  showBusinessHoursModal.value = true
}

const saveBusinessHours = async () => {
  try {
    await apiClient.post('/business-hours', hoursForm.value)
    showBusinessHoursModal.value = false
    await loadBusinessHours()
  } catch (error) {
    console.error('Failed to save business hours:', error)
  }
}

const deleteBusinessHours = async (id: string) => {
  const confirmDeleteHours = await confirmDialog({
    title: 'Delete business hours',
    message: 'Delete these business hours?',
    confirmText: 'Delete',
    destructive: true,
  })
  if (!confirmDeleteHours) return

  try {
    await apiClient.delete(`/business-hours/${id}`)
    await loadBusinessHours()
  } catch (error) {
    console.error('Failed to delete business hours:', error)
  }
}

// Auto-Replies Functions
const loadAutoReplies = async () => {
  loadingReplies.value = true
  try {
    const response = await apiClient.get('/business-hours/auto-replies')
    autoReplies.value = response.data
  } catch (error) {
    console.error('Failed to load auto-replies:', error)
  } finally {
    loadingReplies.value = false
  }
}

const updateAutoReply = async (reply: AutoReply) => {
  try {
    await apiClient.post('/business-hours/auto-replies', {
      type: reply.type,
      message: reply.message,
      is_active: reply.is_active,
    })
  } catch (error) {
    console.error('Failed to update auto-reply:', error)
  }
}

// Canned Responses Functions
const loadCannedResponses = async () => {
  loadingCanned.value = true
  try {
    const response = await apiClient.get('/canned-responses')
    cannedResponses.value = response.data
  } catch (error) {
    console.error('Failed to load canned responses:', error)
  } finally {
    loadingCanned.value = false
  }
}

const openCannedResponseModal = () => {
  editingCanned.value = null
  cannedForm.value = { shortcut: '', title: '', content: '', tagsInput: '' }
  showCannedModal.value = true
}

const editCannedResponse = (response: CannedResponse) => {
  editingCanned.value = response.id
  cannedForm.value = {
    shortcut: response.shortcut,
    title: response.title,
    content: response.content,
    tagsInput: response.tags.join(', '),
  }
  showCannedModal.value = true
}

const saveCannedResponse = async () => {
  const data = {
    shortcut: cannedForm.value.shortcut,
    title: cannedForm.value.title,
    content: cannedForm.value.content,
    tags: cannedForm.value.tagsInput
      .split(',')
      .map((t) => t.trim())
      .filter((t) => t),
  }

  try {
    if (editingCanned.value) {
      await apiClient.put(`/canned-responses/${editingCanned.value}`, data)
    } else {
      await apiClient.post('/canned-responses', data)
    }
    showCannedModal.value = false
    await loadCannedResponses()
  } catch (error) {
    console.error('Failed to save canned response:', error)
  }
}

const deleteCannedResponse = async (id: string) => {
  const confirmDeleteCanned = await confirmDialog({
    title: 'Delete canned response',
    message: 'Delete this canned response?',
    confirmText: 'Delete',
    destructive: true,
  })
  if (!confirmDeleteCanned) return

  try {
    await apiClient.delete(`/canned-responses/${id}`)
    await loadCannedResponses()
  } catch (error) {
    console.error('Failed to delete canned response:', error)
  }
}

// Staff Functions
const loadStaff = async () => {
  if (!isAdmin.value) return

  loadingStaff.value = true
  try {
    const response = await apiClient.get('/staff/')
    staffList.value = response.data.filter((s: Staff) => s.role === 'staff')
  } catch (error) {
    console.error('Failed to load staff:', error)
  } finally {
    loadingStaff.value = false
  }
}

const openStaffModal = () => {
  editingStaff.value = null
  staffForm.value = {
    email: '',
    full_name: '',
    password: '',
    is_active: true,
  }
  showStaffModal.value = true
}

const editStaff = (staff: Staff) => {
  editingStaff.value = staff.id
  staffForm.value = {
    email: staff.email,
    full_name: staff.full_name || '',
    password: '', // Don't show password
    is_active: staff.is_active,
  }
  showStaffModal.value = true
}

const saveStaff = async () => {
  try {
    const data: any = {
      email: staffForm.value.email,
      full_name: staffForm.value.full_name,
      is_active: staffForm.value.is_active,
    }

    // Only include password if provided (for update) or required (for create)
    if (!editingStaff.value || staffForm.value.password) {
      if (!staffForm.value.password && !editingStaff.value) {
        toast.error('Vui lòng nhập mật khẩu')
        return
      }
      if (staffForm.value.password) {
        data.password = staffForm.value.password
      }
    }

    if (editingStaff.value) {
      await apiClient.put(`/staff/${editingStaff.value}`, data)
    } else {
      await apiClient.post('/staff/', data)
    }

    showStaffModal.value = false
    await loadStaff()
  } catch (error: any) {
    console.error('Failed to save staff:', error)
    toast.error(error.response?.data?.detail || 'Lỗi khi lưu nhân viên')
  }
}

const deleteStaff = async (id: string) => {
  const confirmDeleteStaff = await confirmDialog({
    title: 'Xóa nhân viên',
    message: 'Bạn có chắc muốn xóa nhân viên này?',
    confirmText: 'Xóa',
    destructive: true,
  })
  if (!confirmDeleteStaff) return

  try {
    await apiClient.delete(`/staff/${id}`)
    await loadStaff()
  } catch (error) {
    console.error('Failed to delete staff:', error)
    toast.error('Lỗi khi xóa nhân viên')
  }
}

// Widget Settings Functions
const loadWidgetSettings = async () => {
  loadingWidget.value = true
  try {
    const response = await apiClient.get('/settings/widget')
    // API now returns { organization, widget_settings }
    widgetSettings.value = response.data.widget_settings || response.data
  } catch (error) {
    console.error('Failed to load widget settings:', error)
  } finally {
    loadingWidget.value = false
  }
}

const saveWidgetSettings = async () => {
  savingWidget.value = true
  try {
    await apiClient.put('/settings/widget', widgetSettings.value)
    toast.success('Đã lưu cài đặt widget!')
  } catch (error) {
    console.error('Failed to save widget settings:', error)
    toast.error('Lỗi khi lưu cài đặt widget')
  } finally {
    savingWidget.value = false
  }
}

// Custom Commands Management
const openCommandModal = (index?: number) => {
  if (index !== undefined && widgetSettings.value.custom_commands[index]) {
    editingCommandIndex.value = index
    const cmd = widgetSettings.value.custom_commands[index]
    commandForm.value = {
      name: cmd.name,
      label: cmd.label,
      message: cmd.message,
    }
  } else {
    editingCommandIndex.value = null
    commandForm.value = { name: '/', label: '', message: '' }
  }
  showCommandModal.value = true
}

const saveCommand = () => {
  // Ensure command name starts with /
  if (!commandForm.value.name.startsWith('/')) {
    commandForm.value.name = '/' + commandForm.value.name
  }

  if (!commandForm.value.name || !commandForm.value.label || !commandForm.value.message) {
    toast.error('Vui lòng điền đầy đủ thông tin')
    return
  }

  if (editingCommandIndex.value !== null) {
    widgetSettings.value.custom_commands[editingCommandIndex.value] = { ...commandForm.value }
  } else {
    widgetSettings.value.custom_commands.push({ ...commandForm.value })
  }

  showCommandModal.value = false
}

const deleteCommand = async (index: number) => {
  if (await confirmDialog({
    title: 'Xóa prompt',
    message: 'Xóa lệnh này?',
    confirmText: 'Xóa',
    destructive: true,
  })) {
    widgetSettings.value.custom_commands.splice(index, 1)
  }
}

// Prompts
const prompts = ref<PromptTemplate[]>([])
const loadingPrompts = ref(false)
const showPromptModal = ref(false)
const editingPrompt = ref<string | null>(null)
const promptTypeFilter = ref('')
const showInactivePrompts = ref(false)
const promptForm = ref({
  name: '',
  type: 'system',
  template: '',
  is_default: false,
})
const showTestPromptModal = ref(false)
const testPromptData = ref({
  prompt: null as PromptTemplate | null,
  variables: {} as Record<string, string>,
  rendered: '',
})

const loadPrompts = async () => {
  loadingPrompts.value = true
  try {
    const params: Record<string, any> = {}
    if (promptTypeFilter.value) params.type = promptTypeFilter.value
    if (showInactivePrompts.value) params.include_inactive = true

    const response = await apiClient.get('/prompts', { params })
    prompts.value = response.data
  } catch (error) {
    console.error('Failed to load prompts:', error)
  } finally {
    loadingPrompts.value = false
  }
}

const openPromptModal = () => {
  editingPrompt.value = null
  promptForm.value = { name: '', type: 'system', template: '', is_default: false }
  showPromptModal.value = true
}

const editPrompt = (prompt: PromptTemplate) => {
  editingPrompt.value = prompt.id
  promptForm.value = {
    name: prompt.name,
    type: prompt.type,
    template: prompt.template,
    is_default: prompt.is_default,
  }
  showPromptModal.value = true
}

const savePrompt = async () => {
  try {
    if (editingPrompt.value) {
      await apiClient.put(`/prompts/${editingPrompt.value}`, promptForm.value)
    } else {
      await apiClient.post('/prompts', promptForm.value)
    }
    showPromptModal.value = false
    await loadPrompts()
  } catch (error) {
    console.error('Failed to save prompt:', error)
  }
}

const deletePrompt = async (id: string) => {
  const confirmDeletePrompt = await confirmDialog({
    title: 'Delete prompt template',
    message: 'Delete this prompt template?',
    confirmText: 'Delete',
    destructive: true,
  })
  if (!confirmDeletePrompt) return

  try {
    await apiClient.delete(`/prompts/${id}`)
    await loadPrompts()
  } catch (error) {
    console.error('Failed to delete prompt:', error)
  }
}

const duplicatePrompt = async (id: string) => {
  try {
    await apiClient.post(`/prompts/${id}/duplicate`)
    await loadPrompts()
  } catch (error) {
    console.error('Failed to duplicate prompt:', error)
  }
}

const testPrompt = (prompt: PromptTemplate) => {
  testPromptData.value = {
    prompt,
    variables: prompt.variables.reduce((acc, v) => ({ ...acc, [v]: '' }), {}),
    rendered: '',
  }
  showTestPromptModal.value = true
}

const renderTestPrompt = async () => {
  if (!testPromptData.value.prompt) return

  try {
    const response = await apiClient.post(`/prompts/${testPromptData.value.prompt.id}/render`, {
      variables: testPromptData.value.variables,
    })
    testPromptData.value.rendered = response.data.rendered
  } catch (error) {
    console.error('Failed to render prompt:', error)
  }
}

// AI Models
const aiModels = ref<AIModel[]>([])
const loadingModels = ref(false)
const apiKeys = ref<ApiKey[]>([])
const loadingApiKeys = ref(false)
const apiUsage = ref<ApiUsage>({
  total_cost_usd: 0,
  total_tokens: 0,
  total_requests: 0,
  by_model: {},
})
const loadingUsage = ref(false)

const loadAiModels = async () => {
  loadingModels.value = true
  try {
    const response = await apiClient.get('/models')
    aiModels.value = response.data
  } catch (error) {
    console.error('Failed to load AI models:', error)
  } finally {
    loadingModels.value = false
  }
}

const loadApiKeys = async () => {
  loadingApiKeys.value = true
  try {
    const response = await apiClient.get('/models/api-keys')
    apiKeys.value = response.data
  } catch (error) {
    console.error('Failed to load API keys:', error)
  } finally {
    loadingApiKeys.value = false
  }
}

const loadApiUsage = async () => {
  loadingUsage.value = true
  try {
    const response = await apiClient.get('/models/usage/overview')
    apiUsage.value = response.data
  } catch (error) {
    console.error('Failed to load API usage:', error)
  } finally {
    loadingUsage.value = false
  }
}

const openApiKeyModal = () => {
  // TODO: Implement API key modal
  console.log('Open API key modal')
}

const editApiKey = (key: ApiKey) => {
  // TODO: Implement edit API key
  console.log('Edit API key:', key)
}

const deleteApiKey = async (id: string) => {
  const confirmDeleteApiKey = await confirmDialog({
    title: 'Delete API key',
    message: 'Delete this API key?',
    confirmText: 'Delete',
    destructive: true,
  })
  if (!confirmDeleteApiKey) return

  try {
    await apiClient.delete(`/models/api-keys/${id}`)
    await loadApiKeys()
  } catch (error) {
    console.error('Failed to delete API key:', error)
  }
}

// Webhooks
const webhooks = ref<Webhook[]>([])
const loadingWebhooks = ref(false)

const loadWebhooks = async () => {
  loadingWebhooks.value = true
  try {
    const response = await apiClient.get('/webhooks/n8n')
    webhooks.value = response.data
  } catch (error) {
    console.error('Failed to load webhooks:', error)
  } finally {
    loadingWebhooks.value = false
  }
}

const openWebhookModal = () => {
  // TODO: Implement webhook modal
  console.log('Open webhook modal')
}

const deleteWebhook = async (url: string) => {
  const confirmDeleteWebhook = await confirmDialog({
    title: 'Delete webhook',
    message: 'Delete this webhook?',
    confirmText: 'Delete',
    destructive: true,
  })
  if (!confirmDeleteWebhook) return

  try {
    await apiClient.delete('/webhooks/n8n', { data: { url, events: [] } })
    await loadWebhooks()
  } catch (error) {
    console.error('Failed to delete webhook:', error)
  }
}

onMounted(() => {
  loadBusinessHours()
  loadAutoReplies()
  loadCannedResponses()
  loadPrompts()
  loadAiModels()
  loadApiKeys()
  loadApiUsage()
  loadWebhooks()
  if (isAdmin.value) {
    loadStaff()
    loadWidgetSettings()
  }
})
</script>
