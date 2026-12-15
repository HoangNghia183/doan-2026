/**
 * useSyncStatusWS — composable for real-time product sync status via WebSocket.
 *
 * Connects to: ws://<host>/api/v1/product-sync/ws/sync-status?token=<jwt>
 *
 * Emits CustomEvents on window:
 *   - 'sync:completed'  { detail: SyncCompletedMessage }
 *   - 'sync:failed'     { detail: SyncFailedMessage }
 */
import {
  onMounted,
  onUnmounted,
  ref,
} from 'vue';

const WS_BASE = import.meta.env.VITE_WS_BASE_URL?.replace('/staff', '') || 'ws://localhost:8000/api/v1'

export interface SyncCompletedMessage {
  type: 'sync_completed'
  event_type?: string
  org_id: string
  triggered_by: string
  created: number
  updated: number
  errors: number
  deactivated: number
  timestamp: string
}

export interface SyncFailedMessage {
  type: 'sync_failed'
  org_id: string
  error: string
  consecutive_failures: number
  timestamp: string
}

export interface SyncProgressMessage {
  type: 'sync_progress'
  org_id: string
  processed: number
  total: number
  job_id: string
  timestamp: string
}

export type SyncStatusMessage = SyncCompletedMessage | SyncFailedMessage | SyncProgressMessage

export function useSyncStatusWS() {
  const connected = ref(false)
  const lastMessage = ref<SyncStatusMessage | null>(null)

  let socket: WebSocket | null = null
  let heartbeatTimer: ReturnType<typeof setInterval> | null = null
  let reconnectTimer: ReturnType<typeof setTimeout> | null = null
  let destroyed = false

  function connect() {
    if (destroyed) return

    const token = localStorage.getItem('auth_token')
    if (!token) return

    const params = new URLSearchParams({ token })
    const orgId = localStorage.getItem('current_org_id')
    if (orgId) params.set('organization_id', orgId)
    const url = `${WS_BASE}/product-sync/ws/sync-status?${params.toString()}`

    try {
      socket = new WebSocket(url)

      socket.onopen = () => {
        connected.value = true
        startHeartbeat()
      }

      socket.onmessage = (event) => {
        try {
          const msg: SyncStatusMessage | { type: 'pong' } = JSON.parse(event.data)
          if (msg.type === 'pong') return
          lastMessage.value = msg

          if (msg.type === 'sync_completed') {
            window.dispatchEvent(new CustomEvent('sync:completed', { detail: msg }))
          } else if (msg.type === 'sync_failed') {
            window.dispatchEvent(new CustomEvent('sync:failed', { detail: msg }))
          } else if (msg.type === 'sync_progress') {
            window.dispatchEvent(new CustomEvent('sync:progress', { detail: msg }))
          }
        } catch {
          // ignore malformed frames
        }
      }

      socket.onclose = () => {
        connected.value = false
        stopHeartbeat()
        if (!destroyed) {
          reconnectTimer = setTimeout(connect, 5000)
        }
      }

      socket.onerror = () => {
        socket?.close()
      }
    } catch {
      // swallow connection errors — will retry
    }
  }

  function disconnect() {
    destroyed = true
    stopHeartbeat()
    if (reconnectTimer) clearTimeout(reconnectTimer)
    socket?.close()
    socket = null
  }

  function startHeartbeat() {
    heartbeatTimer = setInterval(() => {
      if (socket?.readyState === WebSocket.OPEN) {
        socket.send(JSON.stringify({ type: 'ping' }))
      }
    }, 30_000)
  }

  function stopHeartbeat() {
    if (heartbeatTimer) {
      clearInterval(heartbeatTimer)
      heartbeatTimer = null
    }
  }

  onMounted(() => {
    destroyed = false
    connect()
  })

  onUnmounted(() => {
    disconnect()
  })

  return {
    connected,
    lastMessage,
    disconnect,
  }
}
