# Product Page & Dynamic Field Mapping System

**Created**: 2026-02-01
**Status**: IN PROGRESS (Phase 1-3 Complete)
**Project Type**: WEB (Full-stack)

---

## Overview

Xây dựng hệ thống Product Page với khả năng **Dynamic Field Mapping** cho phép mỗi Organization tự định nghĩa cấu trúc dữ liệu sản phẩm riêng. Hệ thống hỗ trợ cả Admin Dashboard (quản lý) và Customer Widget (chatbot AI).

### Goals

1. **Flexible Schema** - Admin có thể tự tạo/chỉnh sửa field definitions
2. **Required vs Optional** - Phân loại fields theo mức độ quan trọng
3. **AI Training Integration** - Sử dụng structured prompting để format data cho LLM
4. **Multi-tenant** - Mỗi org có schema riêng, products luôn reference org

---

## Architecture Notes

> [!NOTE]
> **Multi-tenant Isolation**: Mỗi Organization có field definitions riêng. Products luôn thuộc về `org_id` cố định.
>
> - Schema changes chỉ ảnh hưởng products của org đó
> - Add new field → Old products có value = null (graceful handling)
> - Remove field → Orphaned values sẽ bị ignore (không break anything)

---

## Proposed Architecture

### Dynamic Field System Design

```mermaid
erDiagram
    Organization ||--o{ ProductFieldDefinition : has
    Organization ||--o{ Product : owns
    ProductFieldDefinition ||--o{ ProductFieldValue : defines
    Product ||--o{ ProductFieldValue : has

    ProductFieldDefinition {
        uuid id PK
        uuid organization_id FK
        string field_key
        string field_label
        enum field_type
        boolean is_required
        boolean include_in_ai
        int display_order
        json validation_rules
        json default_value
    }

    ProductFieldValue {
        uuid id PK
        uuid product_id FK
        uuid field_definition_id FK
        json value
    }
```

### Field Types Supported

| Type          | Description            | Example                         |
| ------------- | ---------------------- | ------------------------------- |
| `text`        | Single line text       | Product name, SKU               |
| `textarea`    | Multi-line text        | Description, Usage instructions |
| `number`      | Numeric values         | Price, Weight                   |
| `boolean`     | True/False             | In stock, Featured              |
| `select`      | Single choice dropdown | Category, Status                |
| `multiselect` | Multiple choices       | Tags, Colors                    |
| `url`         | URL validation         | Image URL, Product link         |
| `date`        | Date picker            | Expiry date, Release date       |

---

## Proposed Field Suggestions

### Required Fields (Core - Bắt buộc)

| Field Key     | Label        | Type     | AI Training | Rationale                     |
| ------------- | ------------ | -------- | ----------- | ----------------------------- |
| `external_id` | External ID  | text     | ❌          | Reference to source system    |
| `name`        | Tên sản phẩm | text     | ✅          | Primary identifier cho AI     |
| `description` | Mô tả        | textarea | ✅          | Core content for RAG          |
| `price`       | Giá          | number   | ✅          | Essential for product queries |
| `images`      | Hình ảnh     | url[]    | ❌          | Display purpose               |

### Optional Fields (Tùy chọn - Org tự define)

| Field Key            | Label             | Type        | AI Training | Use Case                |
| -------------------- | ----------------- | ----------- | ----------- | ----------------------- |
| `sku`                | Mã SKU            | text        | ✅          | Lookup by code          |
| `stock_quantity`     | Tồn kho           | number      | ✅          | Availability queries    |
| `stock_status`       | Trạng thái kho    | select      | ✅          | "Còn hàng/Hết hàng"     |
| `category`           | Danh mục          | select      | ✅          | Filter & group products |
| `brand`              | Thương hiệu       | text        | ✅          | Brand-specific queries  |
| `origin`             | Xuất xứ           | text        | ✅          | Origin queries          |
| `usage_instructions` | Hướng dẫn sử dụng | textarea    | ✅          | How-to queries          |
| `warranty`           | Bảo hành          | text        | ✅          | Warranty info           |
| `weight`             | Trọng lượng       | number      | ❌          | Shipping calculation    |
| `dimensions`         | Kích thước        | text        | ❌          | Shipping                |
| `tags`               | Tags              | multiselect | ✅          | Search & discovery      |
| `specifications`     | Thông số kỹ thuật | textarea    | ✅          | Technical queries       |
| `expiry_date`        | Ngày hết hạn      | date        | ✅          | For perishable products |

> [!TIP]
> **Stock Logic**: Products có thể có hoặc không có field `stock_quantity`. Khi field này được define, AI sẽ include stock status vào responses. Khi không có, AI sẽ bỏ qua.

---

## Proposed Changes

### Phase 1: Database Schema

---

#### [NEW] [product_field_definition.py](file:///d:/chatbot_integrate_for_ecommerce/backend/app/models/product_field_definition.py)

New SQLAlchemy model cho field definitions:

```python
class FieldType(str, Enum):
    TEXT = "text"
    TEXTAREA = "textarea"
    NUMBER = "number"
    BOOLEAN = "boolean"
    SELECT = "select"
    MULTISELECT = "multiselect"
    URL = "url"
    DATE = "date"

class ProductFieldDefinition(Base):
    __tablename__ = "product_field_definitions"

    id = Column(UUID, primary_key=True)
    organization_id = Column(UUID, ForeignKey("organizations.id"))
    field_key = Column(String(100), nullable=False)
    field_label = Column(String(200), nullable=False)
    field_type = Column(SQLEnum(FieldType), nullable=False)
    is_required = Column(Boolean, default=False)
    include_in_ai = Column(Boolean, default=True)
    display_order = Column(Integer, default=0)
    validation_rules = Column(JSON, default={})  # min, max, pattern, options
    default_value = Column(JSON, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())

    # Unique constraint per org
    __table_args__ = (
        UniqueConstraint('organization_id', 'field_key'),
    )
```

---

#### [NEW] [product_field_value.py](file:///d:/chatbot_integrate_for_ecommerce/backend/app/models/product_field_value.py)

Store dynamic field values:

```python
class ProductFieldValue(Base):
    __tablename__ = "product_field_values"

    id = Column(UUID, primary_key=True)
    product_id = Column(UUID, ForeignKey("products.id", ondelete="CASCADE"))
    field_definition_id = Column(UUID, ForeignKey("product_field_definitions.id"))
    value = Column(JSON)  # Flexible storage for any type

    # Relationships
    product = relationship("Product", back_populates="field_values")
    field_definition = relationship("ProductFieldDefinition")
```

---

#### [MODIFY] [product.py](file:///d:/chatbot_integrate_for_ecommerce/backend/app/models/product.py)

Add relationship to field values:

```diff
class Product(Base):
    # ... existing fields ...

+   # Dynamic field values
+   field_values = relationship("ProductFieldValue", back_populates="product", cascade="all, delete-orphan")
```

---

### Phase 2: Backend API

---

#### [NEW] [field_definitions.py](file:///d:/chatbot_integrate_for_ecommerce/backend/app/api/v1/field_definitions.py)

CRUD endpoints cho field definitions:

| Method   | Endpoint                           | Description                             |
| -------- | ---------------------------------- | --------------------------------------- |
| `GET`    | `/field-definitions`               | List all field definitions for org      |
| `POST`   | `/field-definitions`               | Create new field definition             |
| `PUT`    | `/field-definitions/{id}`          | Update field definition                 |
| `DELETE` | `/field-definitions/{id}`          | Delete field definition                 |
| `POST`   | `/field-definitions/seed-defaults` | Seed suggested required/optional fields |
| `PATCH`  | `/field-definitions/reorder`       | Reorder fields                          |

---

#### [MODIFY] [products.py](file:///d:/chatbot_integrate_for_ecommerce/backend/app/api/v1/products.py)

Update product endpoints to work with dynamic fields:

- `GET /products` - Return products with dynamic field values
- `GET /products/{id}` - Include full field data
- `POST /products` - Accept dynamic field values
- `PUT /products/{id}` - Update with dynamic fields

---

#### [NEW] [field_mapping_service.py](file:///d:/chatbot_integrate_for_ecommerce/backend/app/services/field_mapping_service.py)

Service to handle:

- Validate field values against definitions
- Transform API data to field values
- Build AI training text from fields with `include_in_ai=True`

---

#### [MODIFY] [product_sync.py](file:///d:/chatbot_integrate_for_ecommerce/backend/app/services/product_sync.py)

Update to use dynamic field mapping:

- Read field definitions from DB instead of hardcoded config
- Map external API fields to field definitions
- Create ProductFieldValue records

---

### Phase 3: Frontend - Admin Dashboard

---

#### [NEW] [FieldDefinitionsView.vue](file:///d:/chatbot_integrate_for_ecommerce/client/src/views/settings/FieldDefinitionsView.vue)

Admin UI để manage field definitions:

- Drag-drop reorder fields
- Add/Edit/Delete fields
- Toggle required/AI training flags
- Configure validation rules (min/max/options)

---

#### [MODIFY] [ProductsView.vue](file:///d:/chatbot_integrate_for_ecommerce/client/src/views/ProductsView.vue)

Update product list/detail to:

- Display dynamic fields based on definitions
- Show AI training indicator badge
- Support filtering by dynamic fields

---

#### [NEW] [ProductFormModal.vue](file:///d:/chatbot_integrate_for_ecommerce/client/src/components/ProductFormModal.vue)

Dynamic form để add/edit products:

- Auto-generate form fields from definitions
- Validate required fields
- Handle different field types (text, select, date, etc.)

---

#### [NEW] [FieldMappingWizard.vue](file:///d:/chatbot_integrate_for_ecommerce/client/src/components/FieldMappingWizard.vue)

Wizard UI khi setup external API sync:

- Preview sample data từ API
- Map source fields → target field definitions
- Validate mapping before save

---

### Phase 4: AI Training Integration

---

#### [MODIFY] [rag_engine.py](file:///d:/chatbot_integrate_for_ecommerce/backend/app/services/rag_engine.py)

Update để sử dụng structured prompting với dynamic fields:

```python
def build_product_context(product: Product, field_definitions: List[ProductFieldDefinition]) -> str:
    """
    Build structured text for LLM context từ dynamic fields
    """
    context_parts = []

    for field_def in field_definitions:
        if not field_def.include_in_ai:
            continue

        value = get_field_value(product, field_def.field_key)
        if value:
            context_parts.append(f"**{field_def.field_label}**: {value}")

    return "\n".join(context_parts)
```

---

#### [MODIFY] [embedding.py](file:///d:/chatbot_integrate_for_ecommerce/backend/app/services/embedding.py)

Update embedding generation để include dynamic fields:

```python
def prepare_product_text(product: Product, field_definitions: List) -> str:
    """
    Prepare product text for embedding từ AI-enabled fields
    """
    texts = [product.name]

    for field_def in field_definitions:
        if field_def.include_in_ai:
            value = get_field_value(product, field_def.field_key)
            if value:
                texts.append(f"{field_def.field_label}: {value}")

    return " | ".join(texts)
```

---

## Task Breakdown

### Phase 1: Database Schema (P0) ✅

- [x] 1.1 Create `ProductFieldDefinition` model
- [x] 1.2 Create `ProductFieldValue` model
- [x] 1.3 Update `Product` model with relationship
- [x] 1.4 Create Alembic migration
- [x] 1.5 Seed default field definitions

**INPUT**: Requirements from this plan
**OUTPUT**: New models + migration file
**VERIFY**: `alembic upgrade head` succeeds, tables created

**Agent**: `backend-specialist`
**Skills**: `database-design`, `clean-code`

---

### Phase 2: Backend API (P1) ✅

- [x] 2.1 Create Pydantic schemas for field definitions
- [x] 2.2 Create CRUD endpoints for field definitions
- [x] 2.3 Create FieldMappingService
- [ ] 2.4 Update ProductSyncService to use dynamic mapping
- [x] 2.5 Update product endpoints for dynamic fields
- [x] 2.6 Update RAG engine for structured prompting (via FieldMappingService)
- [x] 2.7 Update embedding service (via FieldMappingService)

**INPUT**: Database models from Phase 1
**OUTPUT**: Working API endpoints
**VERIFY**: API tests pass, Swagger docs complete

**Agent**: `backend-specialist`
**Skills**: `api-patterns`, `clean-code`

---

### Phase 3: Frontend Admin (P2) ✅

- [x] 3.1 Create FieldDefinitionsView component
- [ ] 3.2 Create ProductFormModal with dynamic fields
- [ ] 3.3 Update ProductsView for dynamic display
- [ ] 3.4 Create FieldMappingWizard component
- [x] 3.5 Add routes and navigation
- [x] 3.6 TypeScript types cho dynamic fields

**INPUT**: API endpoints from Phase 2
**OUTPUT**: Working admin UI
**VERIFY**: Manual test: Create field → Add product → View in list

**Agent**: `frontend-specialist`
**Skills**: `frontend-design`, `react-best-practices`

---

### Phase 4: Integration & Testing (P3)

- [ ] 4.1 E2E test: Full flow field → product → AI response
- [ ] 4.2 Test stock_quantity conditional behavior
- [ ] 4.3 Test multi-tenant isolation
- [ ] 4.4 Performance test với many fields

**INPUT**: Complete frontend + backend
**OUTPUT**: Verified system
**VERIFY**: All tests pass

**Agent**: `debugger`
**Skills**: `testing-patterns`, `webapp-testing`

---

## Verification Plan

### Automated Tests

```bash
# Backend unit tests
pytest backend/tests/test_field_definitions.py -v

# API integration tests
pytest backend/tests/test_api_products.py -v

# E2E tests
python .agent/skills/webapp-testing/scripts/playwright_runner.py http://localhost:5173
```

### Manual Verification

1. **Field Definition CRUD**
   - Create new field "Tồn kho" (number, optional, AI enabled)
   - Edit field label
   - Reorder fields
   - Delete unused field

2. **Product with Dynamic Fields**
   - Create product với all fields
   - Create product với only required fields
   - Sync từ external API

3. **AI Training Verification**
   - Ask chatbot "Sản phẩm X còn hàng không?"
   - Verify response uses stock field when available
   - Verify response gracefully handles missing stock

---

## Timeline Estimate

| Phase                   | Estimated Time  |
| ----------------------- | --------------- |
| Phase 1: Database       | 2-3 hours       |
| Phase 2: Backend API    | 4-5 hours       |
| Phase 3: Frontend Admin | 5-6 hours       |
| Phase 4: Testing        | 2-3 hours       |
| **Total**               | **13-17 hours** |

---

## Success Criteria

- [ ] Admin có thể tạo/sửa/xóa field definitions
- [ ] Products lưu trữ dynamic field values
- [ ] Sync từ external API map đúng fields
- [ ] AI chatbot sử dụng structured product data
- [ ] Multi-tenant isolation hoạt động đúng
- [ ] Performance acceptable với 10+ custom fields

---

## PHASE X: Final Verification (NOT YET)

```
- [ ] Lint: npm run lint
- [ ] Security: python .agent/skills/vulnerability-scanner/scripts/security_scan.py .
- [ ] Build: npm run build
- [ ] E2E: All flows tested
```
