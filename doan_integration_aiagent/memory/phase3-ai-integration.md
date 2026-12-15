# Phase 3: AI Provider Integration

> **Completed**: 21/01/2026

## Overview

Phase 3 triển khai tích hợp với 3 AI providers (OpenAI, Google Gemini, DeepSeek) thông qua LLM Router service. Includes API key encryption, usage tracking, cost calculation, và embedding generation.

## Components Implemented

### 1. Security Utilities (`app/core/security.py`)

- **Password Hashing**: bcrypt via passlib
- **JWT Tokens**: Access token generation/verification
- **API Key Encryption**: Fernet symmetric encryption

### 2. LLM Router (`app/services/llm_router.py`)

- **Unified Interface**: Single API cho tất cả providers
- **Supported Models**:
  - OpenAI: gpt-4o, gpt-4o-mini, gpt-3.5-turbo
  - Gemini: gemini-1.5-pro, gemini-1.5-flash
  - DeepSeek: deepseek-chat, deepseek-reasoner
- **Auto Cost Calculation**: Based on token usage
- **Async Operations**: All API calls are async

### 3. Embedding Service (`app/services/embedding.py`)

- **Model**: text-embedding-3-small (1536 dimensions)
- **Batch Support**: Generate multiple embeddings at once
- **Product Optimization**: Special formatting for product text

### 4. API Key Service (`app/services/api_key_service.py`)

- **Encrypted Storage**: API keys encrypted at rest
- **Primary Key Selection**: Auto-manage primary keys per provider
- **CRUD Operations**: Full management capabilities

### 5. API Usage Service (`app/services/api_usage_service.py`)

- **Usage Logging**: Track every API call
- **Cost Tracking**: Automatic cost calculation
- **Statistics**: Usage breakdown by model, date, etc.

### 6. API Endpoints (`app/api/v1/models.py`)

- `GET /api/v1/models` - List available models
- `GET /api/v1/models/api-keys` - List API keys
- `POST /api/v1/models/api-keys` - Create API key
- `PATCH /api/v1/models/api-keys/{id}` - Update API key
- `DELETE /api/v1/models/api-keys/{id}` - Delete API key
- `GET /api/v1/models/usage/overview` - Usage statistics

## Model Pricing (per 1K tokens)

| Model             | Provider | Input Cost | Output Cost |
| ----------------- | -------- | ---------- | ----------- |
| gpt-4o            | OpenAI   | $0.005     | $0.015      |
| gpt-4o-mini       | OpenAI   | $0.00015   | $0.0006     |
| gemini-1.5-pro    | Gemini   | $0.00125   | $0.005      |
| gemini-1.5-flash  | Gemini   | $0.000075  | $0.0003     |
| deepseek-chat     | DeepSeek | $0.00014   | $0.00028    |
| deepseek-reasoner | DeepSeek | $0.00055   | $0.00219    |

## Usage Examples

### Using LLM Router

```python
from app.services.llm_router import llm_router

# Generate response
response = await llm_router.generate(
    model="gpt-4o-mini",
    messages=[
        {"role": "user", "content": "Hello!"}
    ],
    api_key="your-decrypted-api-key",
    temperature=0.7,
)

print(response.content)  # AI response
print(response.cost_usd)  # Cost of this call
print(response.tokens_input)  # Input tokens used
print(response.tokens_output)  # Output tokens used
```

### Generating Embeddings

```python
from app.services.embedding import embedding_service

# Single embedding
embedding = await embedding_service.generate_embedding(
    "iPhone 15 Pro Max - Flagship smartphone"
)

# Batch embeddings
embeddings = await embedding_service.generate_embeddings_batch([
    "Product 1 description",
    "Product 2 description",
])
```

### Managing API Keys

```python
from app.services.api_key_service import ApiKeyService
from app.models.api_usage import AIProvider

# Create API key
api_key = await ApiKeyService.create_api_key(
    db=db,
    organization_id=org_id,
    provider=AIProvider.OPENAI,
    api_key_plain="sk-...",
    display_name="Production OpenAI Key",
    is_primary=True,
)

# Get primary key
primary_key = await ApiKeyService.get_primary_key(
    db=db,
    organization_id=org_id,
    provider=AIProvider.OPENAI,
    decrypt=True,
)

# Use decrypted key
print(primary_key.key_plain)
```

### Tracking Usage

```python
from app.services.api_usage_service import ApiUsageService

# Log usage
await ApiUsageService.log_usage(
    db=db,
    organization_id=org_id,
    api_key_id=key.id,
    conversation_id=conv.id,
    model="gpt-4o-mini",
    tokens_input=150,
    tokens_output=200,
)

# Get statistics
stats = await ApiUsageService.get_organization_usage(
    db=db,
    organization_id=org_id,
)

print(f"Total cost: ${stats['total_cost']}")
print(f"Total tokens: {stats['total_tokens']}")
```

## Environment Variables

Add to `.env`:

```env
# AI Provider Keys
OPENAI_API_KEY=sk-...
GEMINI_API_KEY=...
DEEPSEEK_API_KEY=...

# Embedding Configuration
EMBEDDING_MODEL=text-embedding-3-small
EMBEDDING_DIMENSIONS=1536

# Encryption (generate with: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
ENCRYPTION_KEY=your-encryption-key-here
```

## Security Notes

- **API Keys**: Never log decrypted API keys
- **Encryption Key**: Store ENCRYPTION_KEY securely (AWS Secrets Manager, etc.)
- **Token Limits**: Implement rate limiting in production
- **Cost Monitoring**: Set up alerts for unexpected usage

## Testing

```bash
# Test LLM Router
pytest backend/tests/services/test_llm_router.py

# Test API Key encryption
pytest backend/tests/services/test_api_key_service.py

# Test embeddings
pytest backend/tests/services/test_embedding.py
```

## Next Steps

**Phase 4: Product Sync & RAG Engine**

- Use embedding service to generate product embeddings
- Implement vector similarity search
- Build RAG retrieval logic
- Create product sync scheduler
