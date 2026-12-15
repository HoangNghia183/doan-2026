# Phase 7: Dashboard UI - Core

> **Completed**: 21/01/2026

## Overview

Phase 7 triển khai Vue.js dashboard với real-time capabilities, tạo interface cho staff để quản lý conversations, chat với customers, và monitor conversation queue.

## Components Implemented

### 1. Router & Navigation (`src/router/index.ts`)

**Nested Routes:**

- `/dashboard/conversations` - Main chat interface
- `/dashboard/queue` - Unassigned conversations
- `/dashboard/products` - Product management (placeholder)
- `/dashboard/knowledge-base` - KB management (placeholder)
- `/dashboard/settings` - System settings (placeholder)

**Auth Guard:**

```typescript
router.beforeEach((to, from, next) => {
  const isAuthenticated = localStorage.getItem("auth_token");
  if (to.meta.requiresAuth && !isAuthenticated) {
    next("/login");
  }
});
```

### 2. API Client (`src/services/api.ts`)

**Features:**

- Axios-based HTTP client
- Auto-inject auth token from localStorage
- Intercept 401 → redirect to login
- Base URL from environment variable

### 3. WebSocket Composable (`src/composables/useWebSocket.ts`)

**Auto-Features:**

- ✅ Auto-connect on mount
- ✅ Auto-reconnect on disconnect (3s delay)
- ✅ Heartbeat ping/pong (30s interval)
- ✅ Event dispatcher for custom events

**Usage:**

```typescript
const { connected, send, watchConversation } = useWebSocket(staffId);

// Watch conversation
watchConversation(conversationId);

// Listen to events
addEventListener("ws:new_message", (event) => {
  console.log(event.detail);
});
```

**Custom Events:**

- `ws:new_conversation`
- `ws:new_message`
- `ws:escalation`
- `ws:queue_update`

### 4. Dashboard Layout (`src/views/DashboardView.vue`)

**Sidebar Navigation:**

- Icon-based menu items
- Badge counters (unreads, queue size)
- Active route highlight
- User section with avatar
- Availability toggle
- Logout button
- WebSocket status indicator

**Realtime Updates:**

- Badge counters update from WebSocket events
- Connection status displayed

### 5. Conversations View (`src/views/ConversationsView.vue`)

**Two-Panel Layout:**

#### Left Panel - Conversation List

- Search conversations
- Real-time list updates
- Status badges (ai_handling, staff_handling)
- Message count
- Last message preview
- Time formatting (relative)
- Active conversation highlight

#### Right Panel - Chat Interface

- Customer header with avatar
- Status display
- Message history (scrollable)
- Message bubbles (customer/AI/staff)
- Confidence display for AI messages
- Send message textarea (Enter to send)
- Resolve conversation button
- Auto-scroll to bottom on new message

**WebSocket Integration:**

```typescript
// Listen to new messages
addEventListener("ws:new_message", (event) => {
  if (event.detail.conversation_id === selectedId) {
    loadMessages(selectedId);
  }
  loadConversations(); // Refresh list
});
```

### 6. Queue View (`src/views/QueueView.vue`)

**Features:**

- Display unassigned conversations (NEEDS_STAFF status)
- Waiting time display (e.g., "2h 15m")
- Take conversation button
- Empty state when queue is empty
- Real-time queue updates via WebSocket

**Take Conversation:**

```typescript
const takeConversation = async (conversationId) => {
  await apiClient.post(`/staff/${staffId}/take-conversation/${conversationId}`);
  router.push("/dashboard/conversations");
};
```

## UI/UX Design

### Color Palette

- Primary: `#3498db` (Blue)
- Success: `#27ae60` (Green)
- Warning: `#f39c12` (Orange)
- Danger: `#e74c3c` (Red)
- Background: `#f5f7fa` (Light Gray)
- Sidebar: `#2c3e50` (Dark Blue)

### Typography

- System font stack (native)
- Base size: 14px
- Headers: 600 weight

### Components

- Border radius: 8-12px
- Box shadows: Subtle, minimal
- Transitions: 0.2-0.3s
- Responsive (single column on mobile)

## Features Implemented

✅ **Real-time Conversation List**  
✅ **Full Chat Interface** (send/receive messages)  
✅ **WebSocket Integration** (auto-reconnect)  
✅ **Conversation Queue** (take from queue)  
✅ **Staff Availability Toggle**  
✅ **Badge Counters** (unreads, queue)  
✅ **Time Formatting** (relative times)  
✅ **Status Indicators** (connection, conversation status)

## Testing

### Run Development Server

```bash
cd frontend
npm install
npm run dev
```

**Access:** http://localhost:5173

### Environment Variables

Create `.env` in `frontend/`:

```env
VITE_API_BASE_URL=http://localhost:8000/api/v1
VITE_WS_BASE_URL=ws://localhost:8000/api/v1/staff
```

### Test Flow

1. Login (mock auth for now)
2. View conversation list
3. Select conversation
4. Send message
5. Check WebSocket connection status
6. View queue
7. Take conversation from queue
8. Resolve conversation

## Known Limitations

- Auth is mocked (localStorage token)
- Staff ID is hardcoded
- No typing indicators yet
- No read receipts
- No file uploads
- Products/KB/Settings are placeholders

## Next Steps

**Phase 8: Dashboard UI - Advanced** (2 weeks)

- Customer widget (embed script)
- Advanced conversation filters
- Staff analytics dashboard
- Message templates
- File upload support
- Rich text editor

**Phase 9: Dashboard UI - Polish** (1 week)

- Typing indicators
- Read receipts
- Desktop notifications
- Dark mode
- Mobile responsive improvements
- Accessibility (ARIA labels)
