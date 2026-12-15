# Refactor ChatbotService với Embedding/Chat Keys

## 📋 Tổng quan

- **Task ID**: TASK-MLC9B2OQ
- **Ngày**: 2026-02-07
- **Trạng thái**: ✅ Hoàn thành
- **Priority**: High

## 🎯 Mục tiêu

Tách riêng embedding key cho RAG và chat key cho LLM. Thêm fallback logic với logging.

## 📝 Thay đổi

### 1. `api_key_service.py` - Thêm 4 methods mới

| Method                             | Mô tả                                      |
| ---------------------------------- | ------------------------------------------ |
| `get_primary_embedding_key()`      | Lấy embedding key chính                    |
| `get_chat_keys_by_priority()`      | Lấy danh sách chat keys theo priority      |
| `get_embedding_keys_by_priority()` | Lấy danh sách embedding keys theo priority |
| `demote_failed_key()`              | Di chuyển key lỗi xuống cuối danh sách     |

### 2. `chatbot_service.py` - Refactor `process_message()`

**Flow mới:**

```
┌─────────────────────────────────────────┐
│  1. Embedding Key (priority-based)      │
│     └─► RAGEngine.retrieve_context()    │
│         ├─► Products search             │
│         └─► KB documents search         │
│                                         │
│  2. Chat Key (fallback loop)            │
│     └─► llm_router.generate()           │
│         └─► Try each key until success  │
└─────────────────────────────────────────┘
```

**Tính năng:**

- Tách riêng embedding key cho RAG
- Fallback loop cho chat keys
- Logging với LogService (Vietnamese)
- Auto-demote failed keys

### 3. `rag_engine.py` - Cập nhật `retrieve_context()`

- Thêm optional `embedding_service` parameter
- Cho phép inject service từ bên ngoài

## 📁 Files Modified

- `backend/app/services/api_key_service.py`
- `backend/app/services/chatbot_service.py`
- `backend/app/services/rag_engine.py`

## ✅ Verification

- [x] Backend compiles without errors
- [x] Separate keys for embedding/chat
- [x] Fallback logic implemented
- [x] Logging in Vietnamese
