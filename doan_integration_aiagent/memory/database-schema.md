# Database Schema Documentation

## Models Overview

### Core Models

| Model              | Description              | Key Fields                            |
| ------------------ | ------------------------ | ------------------------------------- |
| **Organization**   | E-commerce businesses    | name, slug, product_sync_config       |
| **User**           | Admin/Staff users        | email, role, is_available             |
| **Product**        | Products with embeddings | name, description, embedding (vector) |
| **ProductVariant** | Product SKUs             | sku, price, stock                     |

### Conversation Models

| Model            | Description         | Key Fields                             |
| ---------------- | ------------------- | -------------------------------------- |
| **Customer**     | End customers       | email, phone, external_id              |
| **Order**        | Customer orders     | external_order_id, total_amount, items |
| **Conversation** | Chat sessions       | status, assigned_staff_id              |
| **Message**      | Individual messages | sender, content, confidence            |

### AI & Configuration Models

| Model              | Description      | Key Fields                      |
| ------------------ | ---------------- | ------------------------------- |
| **PromptTemplate** | AI prompts       | template, variables, is_default |
| **ApiKey**         | AI provider keys | provider, is_primary            |
| **ApiUsage**       | Usage tracking   | model, tokens, cost_usd         |

### Knowledge Base Models

| Model             | Description   | Key Fields                         |
| ----------------- | ------------- | ---------------------------------- |
| **KnowledgeBase** | KB containers | name, type (faq/document/website)  |
| **KBDocument**    | KB items      | title, content, embedding (vector) |

### Support Features Models

| Model              | Description   | Key Fields                        |
| ------------------ | ------------- | --------------------------------- |
| **CannedResponse** | Quick replies | shortcut, content, usage_count    |
| **BusinessHours**  | Working hours | day_of_week, start_time, end_time |
| **AutoReply**      | Auto messages | type, message                     |

## Vector Embeddings

Two models use pgvector for semantic search:

- **Product.embedding** - 1536 dimensions (text-embedding-3-small)
- **KBDocument.embedding** - 1536 dimensions (text-embedding-3-small)

## Database Migrations

### Initialize Migrations

```bash
cd backend
alembic revision --autogenerate -m "Initial schema"
```

### Apply Migrations

```bash
alembic upgrade head
```

### Seed Data

```bash
python seed_data.py
```

This creates:

- Default organization
- Admin user (from .env: ADMIN_EMAIL, ADMIN_PASSWORD)
- Default prompt templates

## ER Diagram

```
Organization (1) ─── (N) User
     │
     ├─── (N) Product ─── (N) ProductVariant
     │
     ├─── (N) Customer ─── (N) Order
     │        │
     │        └─── (N) Conversation ─── (N) Message
     │
     ├─── (N) PromptTemplate
     ├─── (N) ApiKey ─── (N) ApiUsage
     ├─── (N) KnowledgeBase ─── (N) KBDocument
     ├─── (N) CannedResponse
     └─── (N) BusinessHours
```

## Indexes

Key indexes for performance:

- `organization_id` on all tables
- `email` on User (unique)
- `external_id` on Product, Customer
- `status` on Conversation
- `created_at` on Conversation, Message, ApiUsage
- Vector indexes on Product.embedding, KBDocument.embedding

## Enums

### UserRole

- `admin` - Full access
- `staff` - Limited access

### ConversationStatus

- `ai_handling` - AI is responding
- `needs_staff` - Waiting for staff
- `staff_handling` - Staff is responding
- `resolved` - Conversation closed

### MessageSender

- `customer` - From customer
- `ai` - From AI
- `staff` - From staff member

### AIProvider

- `openai` - OpenAI models
- `gemini` - Google Gemini
- `deepseek` - DeepSeek models
