# Phase 6: Staff Assignment & Notifications

> **Completed**: 21/01/2026

## Overview

Phase 6 thêm real-time capabilities vào chatbot system thông qua WebSocket notifications, giúp staff nhận thông báo tức thì về conversations mới, messages, và escalations.

## Components Implemented

### 1. Notification Service (`app/services/notification_service.py`)

#### ConnectionManager

Quản lý WebSocket connections:

- **Per-Staff Connections**: Support multiple connections per staff (mobile + desktop)
- **Conversation Watchers**: Track who's watching which conversation
- **Auto-Cleanup**: Remove disconnected connections

```python
# Connect staff
await connection_manager.connect(websocket, staff_id)

# Send notification
await connection_manager.send_to_staff(staff_id, message)

# Broadcast to organization
await connection_manager.broadcast_to_organization(org_id, message)
```

#### NotificationService

Send structured notifications:

- **new_conversation**: Conversation assigned to staff
- **new_message**: New message in conversation
- **escalation**: Low confidence escalation alert
- **conversation_resolved**: Conversation closed
- **queue_update**: Queue size changed

### 2. Staff API (`app/api/v1/staff.py`)

#### REST Endpoints

**List Staff**

```http
GET /api/v1/staff
```

**Get Staff Conversations**

```http
GET /api/v1/staff/{staff_id}/conversations
```

**Get Queue (Unassigned)**

```http
GET /api/v1/staff/queue
```

**Take Conversation**

```http
POST /api/v1/staff/{staff_id}/take-conversation/{conversation_id}
```

**Set Availability**

```http
POST /api/v1/staff/{staff_id}/set-availability?is_available=true
```

#### WebSocket Endpoint

```http
WS /api/v1/staff/ws/{staff_id}
```

**Client → Server Messages:**

```json
{"type": "watch", "conversation_id": "uuid"}
{"type": "unwatch", "conversation_id": "uuid"}
{"type": "ping"}
```

**Server → Client Messages:**

```json
{
  "type": "new_conversation",
  "conversation_id": "uuid",
  "customer_name": "John Doe",
  "preview": "I need help...",
  "timestamp": "2026-01-21T22:00:00Z"
}

{
  "type": "new_message",
  "conversation_id": "uuid",
  "message_id": "uuid",
  "sender": "customer",
  "content": "Message preview...",
  "timestamp": "2026-01-21T22:00:00Z"
}

{
  "type": "escalation",
  "conversation_id": "uuid",
  "reason": "Low confidence",
  "timestamp": "2026-01-21T22:00:00Z"
}
```

## Usage Examples

### WebSocket Client (JavaScript)

```javascript
const ws = new WebSocket(`ws://localhost:8000/api/v1/staff/ws/${staffId}`);

// Handle incoming notifications
ws.onmessage = (event) => {
  const notification = JSON.parse(event.data);

  switch (notification.type) {
    case "new_conversation":
      showNotification("New Conversation", notification.customer_name);
      updateConversationList();
      break;

    case "new_message":
      if (currentConversationId === notification.conversation_id) {
        appendMessage(notification);
      }
      playSound();
      break;

    case "escalation":
      showUrgentAlert("Escalation", notification.conversation_id);
      break;
  }
};

// Watch conversation
ws.send(
  JSON.stringify({
    type: "watch",
    conversation_id: currentConversationId,
  }),
);

// Heartbeat
setInterval(() => {
  ws.send(JSON.stringify({ type: "ping" }));
}, 30000);
```

### Programmatic Notifications

```python
from app.services.notification_service import NotificationService

# Notify when conversation assigned
await NotificationService.notify_new_conversation(
    staff_id=staff.id,
    conversation_id=conv.id,
    customer_name="John Doe",
    preview="I need help with...",
)

# Notify on new message
await NotificationService.notify_new_message(
    conversation_id=conv.id,
    message_id=msg.id,
    sender="customer",
    content=msg.content,
    staff_id=conv.assigned_staff_id,
)

# Notify escalation
await NotificationService.notify_escalation(
    staff_id=staff.id,
    conversation_id=conv.id,
    reason="Low confidence (0.45)",
)
```

## Integration với Chatbot

Update ChatbotService để send notifications:

```python
# In chatbot_service.py
from app.services.notification_service import NotificationService

# After escalation
if escalated:
    await NotificationService.notify_escalation(
        staff_id=str(conversation.assigned_staff_id),
        conversation_id=conversation_id,
        reason=f"Low confidence ({confidence:.2f})",
    )

# After new message
if conversation.assigned_staff_id:
    await NotificationService.notify_new_message(
        conversation_id=conversation_id,
        message_id=ai_message.id,
        sender="ai",
        content=ai_message.content,
        staff_id=str(conversation.assigned_staff_id),
    )
```

## Conversation Queue

### Queue Flow

```
1. Customer sends message
    ↓
2. AI responds with low confidence
    ↓
3. Auto-escalate
    ↓
4. Try to assign to available staff
    ↓
5a. Staff available → Assign + Notify
5b. No staff → Add to queue (NEEDS_STAFF)
    ↓
6. Staff opens dashboard → See queue
    ↓
7. Staff takes conversation
    ↓
8. Notification sent to staff
```

### Queue Management

```python
# Get queue
response = await client.get("/api/v1/staff/queue")
queue = response.json()

# Take conversation from queue
await client.post(
    f"/api/v1/staff/{staff_id}/take-conversation/{conv_id}"
)
```

## Load Balancing

Current implementation:

- **Round-Robin**: Assign to least busy staff
- **Max Conversations**: Check `staff.max_conversations`
- **Availability**: Only assign to `is_available=True` staff

```python
# In ConversationService.get_available_staff()
staff_loads = []
for staff in available_staff:
    count = count_active_conversations(staff.id)
    staff_loads.append((staff, count))

staff_loads.sort(key=lambda x: x[1])  # Sort by load
selected_staff = staff_loads[0][0]

if staff_loads[0][1] >= selected_staff.max_conversations:
    return None  # No capacity
```

## Real-Time Features

### Features Enabled

- ✅ Instant escalation notifications
- ✅ Real-time message updates
- ✅ Queue size monitoring
- ✅ Multiple device support (1 staff, N connections)
- ✅ Conversation watching (focused view)
- ✅ Heartbeat/ping-pong

### Future Enhancements

- Typing indicators
- Read receipts
- Presence status (online/away/busy)
- Voice/video call notifications
- Desktop notifications (browser API)

## Testing

### Test WebSocket Connection

```bash
# Using websocat
websocat ws://localhost:8000/api/v1/staff/ws/{staff_id}

# Send messages
{"type": "ping"}
{"type": "watch", "conversation_id": "uuid"}
```

### Test Notification Flow

```python
# 1. Connect staff via WebSocket
# 2. Create conversation with low confidence query
response = await ChatbotService.process_message(
    db=db,
    organization_id=org_id,
    conversation_id=conv_id,
    message_content="Something AI doesn't know",
)

# 3. Staff should receive escalation notification
assert response.escalated == True
```

## Performance Notes

- **Connection Pools**: Each staff can have multiple connections (mobile + desktop)
- **Message Broadcasting**: O(N) where N = number of connected staff
- **Memory**: WebSocket connections are lightweight
- **Heartbeat**: 30s ping/pong recommended to detect disconnects

## Next Steps

**Phase 7: Dashboard UI - Core** (3 weeks)

- Implement Vue.js dashboard with real-time updates
- Conversation list with WebSocket integration
- Real-time chat interface
- Staff conversation queue UI
- Assignment management UI
