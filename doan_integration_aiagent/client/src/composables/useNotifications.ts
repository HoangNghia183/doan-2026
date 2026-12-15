/**
 * Composable: real-time notifications via WebSocket
 *
 * Usage:
 *   const { notifications, unreadCount, connect, disconnect, markAllRead } = useNotifications()
 */
import {
  computed,
  onUnmounted,
  ref,
} from 'vue';

export interface AppNotification {
  id: string;
  type: string;
  title: string;
  message: string;
  data?: Record<string, unknown>;
  read: boolean;
  receivedAt: string;
}

const WS_BASE = (import.meta.env.VITE_API_URL || 'http://localhost:8000')
  .replace(/^http/, 'ws');

export function useNotifications() {
  const notifications = ref<AppNotification[]>([]);
  const unreadCount = computed(() => notifications.value.filter((n) => !n.read).length);

  let ws: WebSocket | null = null;
  let reconnectTimer: ReturnType<typeof setTimeout> | null = null;

  function connect(userId: string, token: string) {
    if (ws && ws.readyState === WebSocket.OPEN) return;

    const url = `${WS_BASE}/api/v1/ws/notifications/${userId}?token=${encodeURIComponent(token)}`;
    ws = new WebSocket(url);

    ws.onmessage = (event) => {
      try {
        const payload = JSON.parse(event.data);
        if (payload === 'pong') return;
        const notif: AppNotification = {
          id: crypto.randomUUID(),
          type: payload.type || 'info',
          title: payload.title || 'Thông báo',
          message: payload.message || '',
          data: payload.data,
          read: false,
          receivedAt: new Date().toISOString(),
        };
        notifications.value.unshift(notif);
        // Keep at most 50
        if (notifications.value.length > 50) {
          notifications.value = notifications.value.slice(0, 50);
        }
      } catch {
        // ignore parse errors
      }
    };

    ws.onclose = () => {
      // Auto-reconnect after 5 s
      reconnectTimer = setTimeout(() => connect(userId, token), 5000);
    };

    // Ping every 30 s to keep alive
    const pingInterval = setInterval(() => {
      if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send('ping');
      } else {
        clearInterval(pingInterval);
      }
    }, 30_000);
  }

  function disconnect() {
    if (reconnectTimer) clearTimeout(reconnectTimer);
    if (ws) {
      ws.onclose = null; // prevent auto-reconnect
      ws.close();
      ws = null;
    }
  }

  function markAllRead() {
    notifications.value = notifications.value.map((n) => ({ ...n, read: true }));
  }

  function markRead(id: string) {
    const n = notifications.value.find((n) => n.id === id);
    if (n) n.read = true;
  }

  function clear() {
    notifications.value = [];
  }

  onUnmounted(disconnect);

  return {
    notifications,
    unreadCount,
    connect,
    disconnect,
    markAllRead,
    markRead,
    clear,
  };
}
