# Product Sync Configuration Examples

## Example 1: Shopify Configuration

```json
{
  "endpoints": {
    "list": "https://your-store.myshopify.com/admin/api/2024-01/products.json",
    "detail": "https://your-store.myshopify.com/admin/api/2024-01/products/{id}.json"
  },
  "auth": {
    "type": "api_key",
    "header": "X-Shopify-Access-Token",
    "value": "YOUR_SHOPIFY_ACCESS_TOKEN"
  },
  "field_mapping": {
    "id": "id",
    "external_id": "id",
    "name": "title",
    "description": "body_html",
    "images": "images[*].src",
    "variants": "variants",
    "metadata": "."
  },
  "schedule": {
    "type": "interval",
    "params": {
      "hours": 2
    }
  },
  "batch_size": 50
}
```

## Example 2: WooCommerce Configuration

```json
{
  "endpoints": {
    "list": "https://yourstore.com/wp-json/wc/v3/products",
    "detail": "https://yourstore.com/wp-json/wc/v3/products/{id}"
  },
  "auth": {
    "type": "bearer",
    "value": "YOUR_WOOCOMMERCE_API_KEY"
  },
  "field_mapping": {
    "id": "id",
    "external_id": "id",
    "name": "name",
    "description": "description",
    "images": "images[*].src",
    "variants": "variations",
    "metadata": {
      "price": "price",
      "stock": "stock_status",
      "sku": "sku"
    }
  },
  "schedule": {
    "type": "cron",
    "params": {
      "hour": 2,
      "minute": 0
    }
  },
  "batch_size": 100
}
```

## Example 3: Custom API Configuration

```json
{
  "endpoints": {
    "list": "https://api.yoursite.com/v1/products",
    "detail": "https://api.yoursite.com/v1/products/{id}"
  },
  "auth": {
    "type": "api_key",
    "header": "Authorization",
    "value": "Bearer YOUR_API_KEY"
  },
  "field_mapping": {
    "id": "product.id",
    "external_id": "product.external_id",
    "name": "product.name",
    "description": "product.long_description",
    "images": "product.media[*].url",
    "variants": "product.skus",
    "metadata": "product.attributes"
  },
  "schedule": {
    "type": "interval",
    "params": {
      "minutes": 30
    }
  },
  "batch_size": 200
}
```

## Field Mapping Syntax

### Dot Notation

Access nested fields using dots:

```
"name": "product.title"
```

### Array Access

Access specific array index:

```
"first_image": "images[0].src"
```

### Array Mapping

Map all items in an array:

```
"images": "images[*].src"
```

### Direct Mapping

Map entire object:

```
"metadata": "."
```

## Schedule Configuration

### Interval Schedule

Run sync every X hours/minutes:

```json
{
  "type": "interval",
  "params": {
    "hours": 1,
    "minutes": 30
  }
}
```

### Cron Schedule

Run sync at specific times:

```json
{
  "type": "cron",
  "params": {
    "hour": 2,
    "minute": 0,
    "day_of_week": "mon,wed,fri"
  }
}
```

## Usage

### 1. Update Organization Sync Config

```python
from app.models import Organization
from sqlalchemy import select

# Get organization
result = await db.execute(select(Organization).where(Organization.id == org_id))
org = result.scalar_one()

# Set sync config
org.product_sync_config = {
    "endpoints": {...},
    "auth": {...},
    "field_mapping": {...},
    "schedule": {...}
}

await db.commit()
```

### 2. Trigger Manual Sync

```bash
curl -X POST http://localhost:8000/api/v1/products/sync
```

### 3. Test Field Mapping

```python
from app.services.product_sync import FieldMapper

mapper = FieldMapper()

# Test data
data = {
    "product": {
        "id": 123,
        "title": "iPhone 15",
        "images": [
            {"src": "https://example.com/img1.jpg"},
            {"src": "https://example.com/img2.jpg"}
        ]
    }
}

# Map fields
mapped = mapper.map_product(data, {
    "id": "product.id",
    "name": "product.title",
    "images": "product.images[*].src"
})

print(mapped)
# Output: {"id": 123, "name": "iPhone 15", "images": ["https://...", "https://..."]}
```
