import {
  onMounted,
  onUnmounted,
  ref,
  type Ref,
  watch,
} from 'vue';

/**
 * Staff notification WS path is always `/api/v1/staff/ws/{staffId}`.
 * If VITE_WS_BASE_URL is set to `.../api/v1` (missing `/staff`), clients used to hit
 * `.../api/v1/ws/{id}` and get 403 / no route.
 */
function getStaffWebSocketBase(): string {
  const raw = import.meta.env.VITE_WS_BASE_URL?.trim()
  if (!raw) {
    const apiBase = (
      import.meta.env.VITE_API_BASE_URL ||
      import.meta.env.VITE_API_URL ||
      'http://localhost:8000/api/v1'
    ).replace(/\/$/, '')
    const withV1 = apiBase.includes('/api/v1') ? apiBase : `${apiBase}/api/v1`
    return `${withV1.replace(/^http/, 'ws')}/staff`
  }
  let base = raw.replace(/\/$/, '')
  if (!/\/staff$/.test(base)) {
    if (/\/api\/v1$/.test(base)) base = `${base}/staff`
    else base = `${base}/api/v1/staff`
  }
  return base
}

const WS_BASE_URL = getStaffWebSocketBase()

export interface WebSocketMessage {
  type: string
  conversation_id?: string
  message_id?: string
  sender?: string
  content?: string
  customer_name?: string
  preview?: string
  reason?: string
  queue_size?: number
  timestamp?: string
}

export function useWebSocket(staffId: string | Ref<string>) {
  const socket = ref<WebSocket | null>(null)
  const connected = ref(false)
  const messages = ref<WebSocketMessage[]>([])
  const error = ref<string | null>(null)

  const connect = () => {
    // Get current staffId value (handle both string and Ref)
    const currentStaffId = typeof staffId === 'string' ? staffId : staffId.value

    // Don't connect if staffId is empty
    if (!currentStaffId) {
      console.log('WebSocket: Waiting for staffId...')
      return
    }

    try {
      // Get auth token from localStorage
      const token = localStorage.getItem('auth_token')
      if (!token) {
        error.value = 'No authentication token'
        console.error('WebSocket: No auth token found')
        return
      }

      // Connect with token in query params
      const wsUrl = `${WS_BASE_URL}/ws/${currentStaffId}?token=${encodeURIComponent(token)}`
      console.log('WebSocket: Connecting to', wsUrl.replace(/token=[^&]+/, 'token=***'))
      socket.value = new WebSocket(wsUrl)

      socket.value.onopen = () => {
        connected.value = true
        error.value = null
        console.log('WebSocket connected')
        startHeartbeat()
      }

      socket.value.onmessage = (event) => {
        try {
          const message = JSON.parse(event.data)
          messages.value.push(message)
          handleMessage(message)
        } catch (e) {
          console.error('Failed to parse message:', e)
        }
      }

      socket.value.onerror = (event) => {
        error.value = 'WebSocket error'
        console.error('WebSocket error:', event)
      }

      socket.value.onclose = () => {
        connected.value = false
        console.log('WebSocket disconnected')
        stopHeartbeat()

        // Reconnect after 3 seconds
        setTimeout(() => {
          if (!connected.value) {
            connect()
          }
        }, 3000)
      }
    } catch (e) {
      error.value = 'Failed to connect'
      console.error('WebSocket connection error:', e)
    }
  }

  const disconnect = () => {
    if (socket.value) {
      socket.value.close()
      socket.value = null
    }
    stopHeartbeat()
  }

  const send = (message: any) => {
    if (socket.value && connected.value) {
      socket.value.send(JSON.stringify(message))
    }
  }

  const watchConversation = (conversationId: string) => {
    send({ type: 'watch', conversation_id: conversationId })
  }

  const unwatchConversation = (conversationId: string) => {
    send({ type: 'unwatch', conversation_id: conversationId })
  }

  // Heartbeat
  let heartbeatInterval: number | null = null

  const startHeartbeat = () => {
    heartbeatInterval = setInterval(() => {
      send({ type: 'ping' })
    }, 30000) // 30 seconds
  }

  const stopHeartbeat = () => {
    if (heartbeatInterval) {
      clearInterval(heartbeatInterval)
      heartbeatInterval = null
    }
  }

  // Message handlers (can be overridden)
  const handleMessage = (message: WebSocketMessage) => {
    const currentStaffId = typeof staffId === 'string' ? staffId : staffId.value

    // Emit events that components can listen to
    switch (message.type) {
      case 'new_conversation':
      case 'conversation_assigned':
        console.log(`[WebSocket] Received conversation_assigned event for staff ${currentStaffId}:`, {
          conversation_id: message.conversation_id,
          customer_name: message.customer_name,
          preview: message.preview,
          timestamp: message.timestamp
        })
        dispatchEvent(new CustomEvent('ws:new_conversation', { detail: message }))
        console.log(`[WebSocket] Dispatched ws:new_conversation event for staff ${currentStaffId}`)
        break
      case 'new_message':
        dispatchEvent(new CustomEvent('ws:new_message', { detail: message }))
        break
      case 'conversation_status_changed':
        dispatchEvent(new CustomEvent('ws:status_change', { detail: message }))
        break
      case 'escalation':
        dispatchEvent(new CustomEvent('ws:escalation', { detail: message }))
        break
      case 'queue_update':
        dispatchEvent(new CustomEvent('ws:queue_update', { detail: message }))
        break
    }
  }

  // Watch for staffId changes if it's a Ref
  if (typeof staffId !== 'string') {
    watch(staffId, (newStaffId, oldStaffId) => {
      // Disconnect old connection
      if (oldStaffId && socket.value) {
        disconnect()
      }
      // Connect with new staffId
      if (newStaffId) {
        setTimeout(() => connect(), 100)
      }
    })
  }

  onMounted(() => {
    // Only connect if staffId is available
    const currentStaffId = typeof staffId === 'string' ? staffId : staffId.value
    if (currentStaffId) {
      connect()
    }
  })

  onUnmounted(() => {
    disconnect()
  })

  return {
    connected,
    messages,
    error,
    connect,
    disconnect,
    send,
    watchConversation,
    unwatchConversation
  }
}
