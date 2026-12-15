# Phase 5: Chatbot Engine

> **Completed**: 21/01/2026

## Overview

Phase 5 triển khai core chatbot engine, kết hợp tất cả services đã tạo (LLM Router, RAG Engine, Product Sync) để tạo ra AI chatbot hoàn chỉnh với auto-escalation, confidence scoring, và context management.

## Components Implemented

### 1. Conversation Service (`app/services/conversation_service.py`)

#### Features

- **Create Conversation**: Auto-create/link customer
- **Message Management**: Add messages with metadata
- **Staff Assignment**: Round-robin với load balancing
- **Auto-Escalation**: Smart escalation khi no confidence
- **Metrics Tracking**: AI/staff message counts, average confidence

#### Round-Robin Logic

```python
# Find least busy staff
for staff in available_staff:
    count_active_conversations = ...
    if count < staff.max_conversations:
        assign_to_staff(staff)
```

### 2. Prompt Template Service (`app/services/prompt_service.py`)

#### Variable Substitution

Uses `{variable_name}` syntax:

```python
template = "Bạn là {organization_name}. Có {count_product} sản phẩm."
variables = {
    "organization_name": "ABC Store",
    "count_product": 150
}
rendered = "Bạn là ABC Store. Có 150 sản phẩm."
```

#### Template Management

- Get default template by type
- List active templates
- Extract variables from template
- Create new templates

### 3. Chatbot Service (`app/services/chatbot_service.py`)

THE CORE ENGINE - complete conversation flow:

#### Complete Flow

```
User Message
    ↓
1. Get conversation history (last 10 messages)
    ↓
2. RAG Retrieval
   - Search products (top-5, similarity > 0.7)
   - Search KB documents (top-3, similarity > 0.75)
    ↓
3. Build Prompt
   - System prompt (with variables)
   - Conversation history
   - RAG context
   - User message
    ↓
4. Generate Response
   - Get API key
   - Call LLM Router
   - Track tokens + cost
    ↓
5. Calculate Confidence
   - Base: 0.5
   - +0.2 if products found
   - +0.1 if 3+ products
   - +0.1 if response > 100 chars
    ↓
6. Auto-Escalation Check
   - If confidence < 0.6: escalate to staff
   - Round-robin assignment
   - Or mark as "needs staff"
    ↓
7. Save Everything
   - AI message
   - API usage
   - Update conversation metrics
    ↓
ChatbotResponse (to user)
```

#### ChatbotConfig

```python
MIN_CONFIDENCE_THRESHOLD = 0.6  # Auto-escalate below
HIGH_CONFIDENCE_THRESHOLD = 0.85
MAX_CONVERSATION_HISTORY = 10  # Messages in context
MAX_CONTEXT_TOKENS = 3000
RAG_TOP_K_PRODUCTS = 5
RAG_SIMILARITY_THRESHOLD = 0.7
```

### 4. Chat API (`app/api/v1/chat.py`)

#### Endpoints

**Start Conversation**

```http
POST /api/v1/chat/start
{
  "customer_email": "user@example.com",
  "customer_name": "John Doe",
  "channel": "widget"
}
→ {"conversation_id": "uuid"}
```

**Send Message**

```http
POST /api/v1/chat/{conversation_id}/message
{
  "content": "Tôi cần mua laptop",
  "model": "gpt-4o-mini"
}
→ {
  "message": {
    "content": "Dạ, chúng tôi có...",
    "confidence": 0.85,
    "model_used": "gpt-4o-mini"
  },
  "rag_products_count": 3,
  "should_escalate": false,
  "cost_usd": 0.0012
}
```

**Get History**

```http
GET /api/v1/chat/{conversation_id}/history
→ {
  "conversation_id": "uuid",
  "status": "ai_handling",
  "messages": [...]
}
```

**Manual Escalation**

```http
POST /api/v1/chat/{conversation_id}/escalate
```

**Resolve**

```http
POST /api/v1/chat/{conversation_id}/resolve
```

## Usage Examples

### Complete Chat Flow

```python
# 1. Start conversation
response = await client.post("/api/v1/chat/start", json={
    "customer_email": "customer@example.com"
})
conv_id = response.json()["conversation_id"]

# 2. Send message
response = await client.post(f"/api/v1/chat/{conv_id}/message", json={
    "content": "Tôi muốn mua iPhone 15"
})

ai_response = response.json()
print(ai_response["message"]["content"])
print(f"Confidence: {ai_response['message']['confidence']}")
print(f"Products found: {ai_response['rag_products_count']}")

# 3. If escalated
if ai_response["escalated"]:
    print("Conversation assigned to staff")
```

### Programmatic Usage

```python
from app.services.chatbot_service import ChatbotService

response = await ChatbotService.process_message(
    db=db,
    organization_id=org_id,
    conversation_id=conv_id,
    message_content="Laptop tầm 20 triệu",
    model="gpt-4o-mini",
)

print(response.content)
print(f"Confidence: {response.confidence}")
if response.should_escalate:
    print("Low confidence - escalation needed")
```

## Confidence Scoring

Current implementation uses simple heuristics:

```python
confidence = 0.5  # Base

# RAG boosts
if products_found > 0:
    confidence += 0.2
if products_found >= 3:
    confidence += 0.1

# Response quality
if len(response) > 100:
    confidence += 0.1

# Cap at 0.95
confidence = min(confidence, 0.95)
```

### Future Improvements

- Use LLM self-evaluation
- Analyze response against retrieved products
- Check for uncertainties ("không chắc", "có thể")
- Historical accuracy tracking

## Auto-Escalation Logic

```python
if confidence < 0.6:
    # Try to assign to staff
    staff = get_available_staff()  # Round-robin, check max_conversations

    if staff:
        conversation.assigned_staff_id = staff.id
        conversation.status = "staff_handling"
        escalated = True
    else:
        conversation.status = "needs_staff"
        escalated = False
```

## Context Window Management

```python
# Limit conversation history
recent_messages = history[-10:]  # Last 10 messages

# Build prompt
messages = [
    {"role": "system", "content": system_prompt},
    *[{"role": msg.sender, "content": msg.content} for msg in recent_messages],
    {"role": "user", "content": current_message}
]
```

## Testing

### Test Chatbot Flow

```bash
# Start conversation
curl -X POST http://localhost:8000/api/v1/chat/start \
  -H "Content-Type: application/json" \
  -d '{"customer_email": "test@example.com"}'

# Send message
curl -X POST http://localhost:8000/api/v1/chat/{conv_id}/message \
  -H "Content-Type: application/json" \
  -d '{"content": "Tôi cần laptop"}'
```

### Test Auto-Escalation

```python
# Create conversation with query that has no products
response = await ChatbotService.process_message(
    db=db,
    organization_id=org_id,
    conversation_id=conv_id,
    message_content="Tôi cần thứ hoàn toàn không liên quan",
)

assert response.should_escalate == True
```

## Performance Optimization

### Caching

```python
# Cache prompt templates
@lru_cache(maxsize=100)
async def get_system_prompt(org_id):
    return await PromptTemplateService.get_default_template(...)
```

### Batch Operations

```python
# Get all data in parallel
results = await asyncio.gather(
    ConversationService.get_conversation_messages(...),
    RAGEngine.retrieve_context(...),
    PromptTemplateService.get_default_template(...),
)
```

## Next Steps

**Phase 6: Staff Assignment & Notifications** (1 week)

- WebSocket for real-time notifications
- Staff dashboard for conversation queue
- Email notifications (optional)
- Assignment load balancing improvements
