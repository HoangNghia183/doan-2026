## Summary - KB Refactor Flat Tags - 01/02/2026

### ✅ Đã Hoàn Thành

- [x] **Backend Model**: Xóa `KnowledgeBase` container, cập nhật `KBDocument` với `organization_id`, `tags[]`, `is_active`
- [x] **Backend Schemas**: Tạo mới schemas cho flat documents (DocumentCreate/Update/Response, TagsResponse, FAQCreate, WebCrawlRequest)
- [x] **Backend API**: Tạo `documents.py` với 10 endpoints mới (list, create, get, update, delete, tags, recent tags, FAQ, crawl, upload, sync)
- [x] **Backend Service**: Viết lại `knowledge_base_service.py` với methods: `crawl_and_create_document`, `upload_and_create_document`, `sync_all_embeddings`
- [x] **Seed Data**: Cập nhật `seed_data.py` để tạo documents trực tiếp với tags
- [x] **Frontend Types**: Cập nhật `knowledge-base.ts` cho flat structure

### 📝 Chi Tiết Thực Hiện

#### 1. **Backend Models**

- Xóa class `KnowledgeBase` và enum `KnowledgeBaseType`
- Cập nhật `KBDocument`:
  - Thêm `organization_id` (direct link, không qua container)
  - Thêm `tags = Column(ARRAY(String))`
  - Thêm `is_active` field
  - Xóa `knowledge_base_id` foreign key
- Cập nhật `Organization.kb_documents` relationship

#### 2. **Backend API (`documents.py`)**

Tạo 10 endpoints mới:

- `GET /documents` - List với filter by tags, search
- `GET /documents/tags` - Get all tags + 5 recent tags
- `POST /documents` - Create document
- `GET /documents/{id}` - Get single document
- `PUT /documents/{id}` - Update document
- `DELETE /documents/{id}` - Delete document
- `POST /documents/faq` - Create FAQ (auto-add "faq" tag)
- `POST /documents/crawl` - Crawl website
- `POST /documents/upload` - Upload file
- `POST /documents/sync-embeddings` - Regenerate embeddings

#### 3. **Backend Service**

- `crawl_and_create_document()` - Crawl URL, extract clean text, create doc với tags
- `upload_and_create_document()` - Upload file, parse content, create doc
- `sync_all_embeddings()` - Regenerate embeddings cho tất cả docs

#### 4. **Seed Data**

- `get_default_documents()` - Trả về list of dicts với tags
- Tạo 4 default documents: đổi trả, bảo hành, vận chuyển, đặt hàng
- Mỗi document có tags: `["faq", "chính-sách", ...]`

### 🔧 Files Đã Thay Đổi

**Backend:**

- `app/models/knowledge_base.py` - Xóa KnowledgeBase, cập nhật KBDocument
- `app/models/organization.py` - Đổi relationship
- `app/models/__init__.py` - Xóa KnowledgeBase exports
- `app/schemas/knowledge_base.py` - Viết lại toàn bộ schemas
- `app/api/v1/documents.py` - **NEW** - API endpoints mới
- `app/api/v1/knowledge_base.py` - **DEPRECATED** (giữ lại để tham khảo)
- `app/services/knowledge_base_service.py` - Viết lại service
- `app/main.py` - Đổi router từ knowledge_base → documents
- `seed_data.py` - Cập nhật seeding logic

**Frontend:**

- `client/src/types/knowledge-base.ts` - Cập nhật types

### ⚠️ Lưu Ý/Cảnh Báo

> [!IMPORTANT]
> **Database Migration Required**
>
> - Cần DROP và RECREATE database vì đây là breaking change
> - Hoặc tạo migration script để migrate data từ `knowledge_bases` → `kb_documents`

> [!WARNING]
> **Frontend Chưa Hoàn Thành**
>
> - Chỉ cập nhật types, chưa redesign UI
> - `KnowledgeBaseView.vue` vẫn dùng old API (sẽ bị lỗi)

### 🔄 Next Steps

- [ ] **Frontend**: Install TipTap rich text editor
  ```bash
  cd client && npm install @tiptap/vue-3 @tiptap/starter-kit @tiptap/extension-link
  ```
- [ ] **Frontend**: Tạo `TagInput.vue` component (autocomplete, recent tags)
- [ ] **Frontend**: Tạo `RichTextEditor.vue` component (wrapper cho TipTap)
- [ ] **Frontend**: Redesign `KnowledgeBaseView.vue`:
  - Xóa KB container grid
  - Thêm document list với tags
  - Thêm tag filter
  - Dialog cho add/edit document với rich text editor
- [ ] **Database**: Chạy lại seed data hoặc tạo migration
- [ ] **Testing**: Test tất cả API endpoints mới

### 📊 Impact Summary

| Component       | Status         | Impact          |
| --------------- | -------------- | --------------- |
| Backend Models  | ✅ Complete    | Breaking change |
| Backend API     | ✅ Complete    | New endpoints   |
| Backend Service | ✅ Complete    | Simplified      |
| Seed Data       | ✅ Complete    | Updated         |
| Frontend Types  | ✅ Complete    | Updated         |
| Frontend UI     | ❌ Not Started | Needs redesign  |
| Database        | ⚠️ Pending     | Needs migration |
