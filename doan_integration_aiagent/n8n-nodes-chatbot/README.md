# n8n-nodes-chatbot-ecommerce

Custom n8n nodes for AI Chatbot E-commerce Service integration.

## Features

This package provides 6 custom n8n nodes for automating chatbot workflows:

### Trigger Node

- **Chatbot Trigger**: Webhook-based trigger for chatbot events

### Action Nodes

- **Send Message**: Send messages in conversations
- **Get Conversation**: Retrieve conversation details and history
- **Update Status**: Change conversation status and assign staff
- **Get Products**: Search and retrieve products from catalog
- **Sync Products**: Trigger product synchronization

## Installation

### In n8n

1. **Install the package**:

   ```bash
   npm install n8n-nodes-chatbot-ecommerce
   ```

2. **Or install locally** (for development):

   ```bash
   cd n8n-nodes-chatbot
   npm install
   npm run build
   npm link

   # In n8n directory
   cd ~/.n8n/custom
   npm link n8n-nodes-chatbot-ecommerce
   ```

3. **Restart n8n**:
   ```bash
   n8n restart
   ```

## Configuration

### API Credentials

1. In n8n, go to **Credentials** → **New**
2. Search for "Chatbot API"
3. Configure:
   - **API URL**: Your chatbot API base URL (e.g., `https://api.example.com`)
   - **API Token**: Your authentication token

### Test Credentials

The credentials automatically test connectivity by calling the `/health` endpoint.

## Node Usage

### Chatbot Trigger

Listens for chatbot events via webhook.

**Parameters**:

- **Events**: Select which events to listen for
  - Message Received
  - Conversation Created
  - Conversation Escalated
  - Conversation Resolved

**Output**: Event data including conversation ID, message content, customer info, etc.

### Send Message

Send a message in a conversation.

**Parameters**:

- **Conversation ID**: The conversation to send to
- **Message**: Message content
- **Sender**: Who is sending (AI or Staff)

**Output**: Created message object

### Get Conversation

Retrieve conversation details.

**Parameters**:

- **Conversation ID**: Conversation to retrieve
- **Include Messages**: Whether to include message history
- **Message Limit**: Max messages to return (default: 50)

**Output**: Conversation object with optional messages array

### Update Status

Change conversation status.

**Parameters**:

- **Conversation ID**: Conversation to update
- **Status**: New status (AI Handling, Needs Staff, Staff Handling, Resolved)
- **Assign to Staff ID**: Optional staff member ID (when status is Staff Handling)

**Output**: Updated conversation object

### Get Products

Retrieve products from catalog.

**Parameters**:

- **Operation**: Get All, Search, or Get by ID
- **Product ID**: Required for Get by ID
- **Search Query**: Required for Search operation
- **Limit**: Max products to return
- **Include Variants**: Whether to include product variants

**Output**: Product object(s)

### Sync Products

Trigger product synchronization.

**Parameters**:

- **Sync Type**: Full or Incremental
- **Generate Embeddings**: Whether to generate embeddings after sync
- **Wait for Completion**: Whether to poll until sync completes

**Output**: Sync job status

## Example Workflows

### Auto-Escalate to Staff

```
Chatbot Trigger (Event: Conversation Escalated)
  → Get Conversation
  → Update Status (Status: Staff Handling, Assign to available staff)
  → Send Notification (via Email/Slack)
```

### Product Question Auto-Response

```
Chatbot Trigger (Event: Message Received)
  → Get Products (Search by message content)
  → Send Message (AI response with product info)
```

### Nightly Product Sync

```
Schedule Trigger (Daily at 2 AM)
  → Sync Products (Type: Incremental, Generate Embeddings: true)
  → Send Notification (Success/Failure)
```

## Development

### Build

```bash
npm run build
```

### Watch Mode

```bash
npm run dev
```

### Lint

```bash
npm run lint
npm run lintfix  # Auto-fix issues
```

## API Endpoints Required

Your Chatbot API must support the following endpoints:

- `GET /health` - Health check
- `POST /api/v1/webhooks/n8n` - Register webhook
- `DELETE /api/v1/webhooks/n8n` - Delete webhook
- `POST /api/v1/conversations/{id}/messages` - Send message
- `GET /api/v1/conversations/{id}` - Get conversation
- `PATCH /api/v1/conversations/{id}/status` - Update status
- `GET /api/v1/products` - List products
- `GET /api/v1/products/search` - Search products
- `GET /api/v1/products/{id}` - Get product by ID
- `POST /api/v1/products/sync` - Trigger product sync
- `GET /api/v1/products/sync/{job_id}/status` - Get sync status

## License

MIT

## Support

For issues and questions, please visit:
https://github.com/yourusername/n8n-nodes-chatbot-ecommerce/issues
