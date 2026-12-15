# Phase 14: n8n Custom Nodes - Completed

**Completion Date**: 22/01/2026

---

## Overview

Implemented Phase 14: n8n Custom Nodes package for workflow automation and external integration.

---

## What Was Built

### n8n Package Structure

Created standalone npm package: `n8n-nodes-chatbot-ecommerce`

```
n8n-nodes-chatbot/
├── package.json
├── tsconfig.json
├── README.md
├── credentials/
│   └── ChatbotApi.credentials.ts
└── nodes/
    ├── ChatbotTrigger/
    │   └── ChatbotTrigger.node.ts
    ├── SendMessage/
    │   └── SendMessage.node.ts
    ├── GetConversation/
    │   └── GetConversation.node.ts
    ├── UpdateStatus/
    │   └── UpdateStatus.node.ts
    ├── GetProducts/
    │   └── GetProducts.node.ts
    └── SyncProducts/
        └── SyncProducts.node.ts
```

### Nodes Implemented

#### 1. **Chatbot Trigger** (Webhook)

- Event-based trigger for chatbot events
- Supports: Message Received, Conversation Created, Escalated, Resolved
- Automatic webhook registration/deregistration
- Event filtering

#### 2. **Send Message**

- Send messages in conversations
- Configurable sender (AI or Staff)
- Supports dynamic conversation IDs

#### 3. **Get Conversation**

- Retrieve conversation details
- Optional message history
- Configurable message limit

#### 4. **Update Status**

- Change conversation status
- Support for all statuses: AI Handling, Needs Staff, Staff Handling, Resolved
- Optional staff assignment

#### 5. **Get Products**

- Three operations: Get All, Search, Get by ID
- Configurable result limit
- Optional variant inclusion
- Array output for multi-product results

#### 6. **Sync Products**

- Trigger product synchronization
- Full or incremental sync types
- Optional embedding generation
- Async job polling support

### Backend Integration

Added webhook support in backend:

**New Files**:

- `app/schemas/webhook.py` - Webhook schemas
- `app/api/v1/webhooks.py` - Webhook API endpoints

**New Endpoints**:

```
POST   /api/v1/webhooks/n8n   - Register webhook
DELETE /api/v1/webhooks/n8n   - Delete webhook
GET    /api/v1/webhooks/n8n   - List webhooks
```

### Credentials System

**ChatbotApi Credentials**:

- API URL configuration
- Bearer token authentication
- Automatic health check test
- Secure token storage

---

## Installation Guide

### For n8n Users

```bash
# Install the package
npm install n8n-nodes-chatbot-ecommerce

# Restart n8n
n8n restart
```

### For Development

```bash
# Build package
cd n8n-nodes-chatbot
npm install
npm run build

# Link locally
npm link

# In n8n custom directory
cd ~/.n8n/custom
npm link n8n-nodes-chatbot-ecommerce

# Restart n8n
n8n restart
```

---

## Example Workflows

### 1. Auto-Escalation to Staff

```
Chatbot Trigger (Event: Conversation Escalated)
  → Get Conversation (Include Messages)
  → Find Available Staff (custom logic)
  → Update Status (Staff Handling + Assign)
  → Send Notification (Email/Slack)
```

### 2. Product Question Auto-Response

```
Chatbot Trigger (Event: Message Received)
  → Get Products (Search: message content)
  → IF (products found)
      → Send Message (AI: product recommendations)
  → ELSE
      → Update Status (Needs Staff)
```

### 3. Nightly Product Sync

```
Schedule Trigger (Daily 2 AM)
  → Sync Products (Incremental + Embeddings)
  → IF (sync successful)
      → Log Success
  → ELSE
      → Send Alert (Email/Slack)
```

### 4. Customer Satisfaction Survey

```
Chatbot Trigger (Event: Conversation Resolved)
  → Wait (5 minutes)
  → Send Message (AI: satisfaction survey)
  → Store Response (custom node/database)
```

---

## Features

### Webhook System

- ✅ Async webhook delivery
- ✅ Event filtering
- ✅ Multiple webhook support per organization
- ✅ Optional secret verification
- ✅ Concurrent delivery
- ✅ Error handling

### Node Features

- ✅ Full TypeScript support
- ✅ Comprehensive parameter validation
- ✅ Bearer token authentication
- ✅ Error handling with meaningful messages
- ✅ Paired item tracking for batch processing
- ✅ Async operation support
- ✅ Job polling for long-running operations

---

## API Surface

All nodes use the following base endpoints:

| Endpoint                                | Method          | Purpose            |
| --------------------------------------- | --------------- | ------------------ |
| `/health`                               | GET             | Credential test    |
| `/api/v1/webhooks/n8n`                  | POST/DELETE/GET | Webhook management |
| `/api/v1/conversations/{id}/messages`   | POST            | Send message       |
| `/api/v1/conversations/{id}`            | GET             | Get conversation   |
| `/api/v1/conversations/{id}/status`     | PATCH           | Update status      |
| `/api/v1/products`                      | GET             | List products      |
| `/api/v1/products/search`               | GET             | Search products    |
| `/api/v1/products/{id}`                 | GET             | Get product        |
| `/api/v1/products/sync`                 | POST            | Trigger sync       |
| `/api/v1/products/sync/{job_id}/status` | GET             | Sync status        |

---

## Integration Example

### Trigger Webhook from Chatbot Service

```python
# In app/services/chatbot_service.py
from app.api.v1.webhooks import trigger_webhooks
from app.schemas.webhook import WebhookEvent

# When conversation is escalated
await trigger_webhooks(
    organization_id=conversation.organization_id,
    event=WebhookEvent(
        event="conversation.escalated",
        conversation_id=str(conversation.id),
        customer_id=str(conversation.customer_id),
        data={
            "reason": "low_confidence",
            "last_message": message.content,
        }
    )
)
```

---

## Testing

### Manual Testing

1. **Setup n8n**:

   ```bash
   docker run -it --rm --name n8n -p 5678:5678 n8nio/n8n
   ```

2. **Configure Credentials**:
   - Open http://localhost:5678
   - Go to Credentials → New → Chatbot API
   - Set API URL and Token

3. **Create Test Workflow**:
   - Add "Chatbot Trigger" node
   - Select events to listen for
   - Add downstream processing nodes
   - Activate workflow

4. **Trigger Events**:
   - Send test message via chatbot
   - Verify webhook is called
   - Check workflow execution

---

## Package Distribution

### Publish to npm

```bash
cd n8n-nodes-chatbot
npm run build
npm publish
```

### Version Management

Update version in `package.json`:

```json
{
  "version": "1.0.0"
}
```

---

## Summary

✅ **Created**: Complete n8n package with 6 nodes  
✅ **Backend**: Webhook API with async delivery  
✅ **Documentation**: README with examples  
✅ **Testing**: Ready for manual testing

**Status**: Phase 14 is **COMPLETE** and ready for deployment.
