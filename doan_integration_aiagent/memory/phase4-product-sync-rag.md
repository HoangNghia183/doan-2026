# Phase 4: Product Sync & RAG Engine

> **Completed**: 21/01/2026

## Overview

Phase 4 triển khai product sync engine để đồng bộ sản phẩm từ external e-commerce APIs, tự động generate embeddings, và implement RAG retrieval logic sử dụng pgvector similarity search.

## Components Implemented

### 1. Product Sync Service (`app/services/product_sync.py`)

#### FieldMapper

- **Dot Notation**: Access nested fields (`product.title`)
- **Array Access**: Get specific index (`images[0].src`)
- **Array Mapping**: Map all items (`images[*].src`)
- **Type Conversion**: Auto-convert types as needed

#### ExternalAPIConnector

- **Flexible Auth**: API Key, Bearer token
- **Pagination Support**: Automatic page handling
- **Batch Processing**: Configurable batch size
- **Error Handling**: Per-product error tracking

#### ProductSyncService

- **Auto Embedding**: Generate embeddings for products
- **Variant Sync**: Sync product variants (SKU, price, stock)
- **Upsert Logic**: Update existing or create new
- **Statistics**: Track created, updated, errors

### 2. RAG Engine (`app/services/rag_engine.py`)

#### Vector Similarity Search

- **pgvector Integration**: Uses cosine similarity (`<=>` operator)
- **Similarity Threshold**: Filter results by minimum similarity
- **Top-K Results**: Return N most similar products
- **Knowledge Base Search**: Also search FAQ/documents

#### Context Retrieval

- **Multi-Source**: Products + Knowledge Base
- **Formatted Output**: Ready for LLM prompt injection
- **Metadata Inclusion**: Price, stock, images

### 3. Sync Scheduler (`app/services/sync_scheduler.py`)

#### APScheduler Integration

- **Interval Triggers**: Run every X hours/minutes
- **Cron Triggers**: Run at specific times
- **Per-Organization**: Independent schedules
- **Background Execution**: Non-blocking syncs

### 4. Products API (`app/api/v1/products.py`)

#### Endpoints

- `GET /api/v1/products` - List products
- `POST /api/v1/products/search` - RAG search
- `POST /api/v1/products/sync` - Trigger sync
- `GET /api/v1/products/{id}` - Get product detail

## Sync Configuration

### Supported E-commerce Platforms

- **Shopify**: Full support with admin API
- **WooCommerce**: REST API v3
- **Custom APIs**: Flexible field mapping

### Example Configuration

```json
{
  "endpoints": {
    "list": "https://api.example.com/products",
    "detail": "https://api.example.com/products/{id}"
  },
  "auth": {
    "type": "api_key",
    "header": "Authorization",
    "value": "Bearer YOUR_KEY"
  },
  "field_mapping": {
    "id": "id",
    "name": "title",
    "description": "body",
    "images": "images[*].url",
    "variants": "variants"
  },
  "schedule": {
    "type": "interval",
    "params": { "hours": 2 }
  },
  "batch_size": 100
}
```

## RAG Search Flow

1. **Query Input**: User asks "Tôi cần mua iPhone"
2. **Generate Embedding**: Convert query to 1536-dim vector
3. **Vector Search**: Find similar products using pgvector
4. **Rank Results**: Order by cosine similarity
5. **Format Context**: Create prompt-ready string
6. **Return**: Top-K products with similarity scores

### Example RAG Query

```python
from app.services.rag_engine import RAGEngine

results = await RAGEngine.search_products(
    db=db,
    organization_id=org_id,
    query="Tôi cần laptop cho lập trình",
    top_k=5,
    similarity_threshold=0.7,
)

# Format for LLM
formatted = RAGEngine.format_products_for_prompt(results)
```

### Example Output

```
1. **Laptop Dell XPS 15**
   Mô tả: Laptop cao cấp cho dev với Intel i7, 32GB RAM
   Giá: 35,000,000 VND
   Tình trạng: Còn hàng
   (Độ liên quan: 92.5%)

2. **MacBook Pro M3**
   Mô tả: Apple Silicon M3, 16GB unified memory
   Giá: 45,000,000 VND
   (Độ liên quan: 89.3%)
```

## Performance

### Vector Search Optimization

```sql
-- Create vector index for faster search
CREATE INDEX idx_products_embedding ON products
USING ivfflat (embedding vector_cosine_ops)
WITH (lists = 100);
```

### Batch Embedding

```python
# Instead of one-by-one
for product in products:
    emb = await embedding_service.generate_embedding(product.name)

# Do batch
texts = [p.name for p in products]
embeddings = await embedding_service.generate_embeddings_batch(texts)
```

## Testing

### Test Product Sync

```bash
# Set organization sync config first
# Then trigger sync
curl -X POST http://localhost:8000/api/v1/products/sync
```

### Test RAG Search

```bash
curl -X POST http://localhost:8000/api/v1/products/search \
  -H "Content-Type: application/json" \
  -d '{"query": "laptop", "top_k": 3}'
```

## Next Steps

**Phase 5: Chatbot Engine** (2 weeks)

- Use RAG Engine để retrieve products
- Build prompt template engine
- Implement conversation management
- Add context window management
- Create response generation with RAG
- Implement auto-escalation triggers
