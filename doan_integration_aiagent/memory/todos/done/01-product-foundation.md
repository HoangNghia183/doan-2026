# Epic 01 - Product Foundation

## Status

- Epic status: `done`
- Priority: `high`

## Muc tieu

Chuan hoa model `Product` de phan tach ro:

- core fields
- dynamic business fields
- raw sync payload
- AI-ready context

## Hien trang

- `Product` da co `external_id`, `name`, `description`, `images`, `embedding`, `extra_data`
- Da co `ProductFieldDefinition` va `ProductFieldValue`
- Da chot ro `source of truth` giua `extra_data` va `field_values`

## TODO lon

- [x] Chot quy uoc du lieu cho `Product`
- [x] Chuan hoa variant va field mapping path
- [x] Chuan hoa AI context va embedding input
- [x] Bo sung tai lieu contract cho product data lifecycle (ghi trong Notes + docstring)

## TODO nho

### 1. Chot quy uoc du lieu cho `Product`

- [x] Xac dinh core fields bat buoc
- [x] Xac dinh truong nao luu trong `extra_data` → raw full payload, KHONG dung cho business logic
- [x] Xac dinh truong nao phai di qua `ProductFieldValue` → tat ca business fields (price, stock, category, brand...)
- [x] Viet quy uoc "source of truth" → da ghi vao docstring cua product_sync.py va rag_engine.py

### 2. Chuan hoa variant va field mapping path

- [x] Chuan hoa cach map `images` → dung `product_images_path` config key, fallback "images"
- [x] Chuan hoa path cho price, stock, attributes → qua ProductFieldValue + external_mapping_path
- [x] Fix _sync_variants: xoa variants cu truoc khi insert moi (tranh duplicate)

### 3. Chuan hoa AI context

- [x] Xac dinh cac field `include_in_ai` → da co trong ProductFieldDefinition
- [x] Chot ham build embedding text → FieldMappingService.prepare_embedding_text()
- [x] Dam bao product search va RAG dung cung contract → rag_engine.py dung build_ai_context()
- [x] Them Metadata-enriched RAG Muc 1 → category_filter, tags_filter trong search_products()

### 4. Backend API

- [x] Them PATCH /products/{id} endpoint (is_active, name, description)

## Notes

- `extra_data` = raw API payload nguyen ven, KHONG dung cho business logic.
- `ProductFieldValue` = source of truth cho moi business field.
- Embedding input = `FieldMappingService.prepare_embedding_text(product, field_defs)` → dung field_values co `include_in_ai=True`.
- AI context = `FieldMappingService.build_ai_context(product, field_defs)` → render markdown cho LLM prompt.
- Metadata filter = category_filter / tags_filter trong pgvector SQL WHERE subquery (Muc 1 RAG, zero infra cost).
- `FieldMappingService.set_product_field_values` da them tham so `auto_commit=True` → truyen `False` khi goi trong batch sync de giu transaction.
- RAGEngine.search_products load field_values bang 1 IN query sau khi co product_ids → khong N+1.
- Khong co migration moi — tat ca bang da co tu truoc (487c7cff71fa).
