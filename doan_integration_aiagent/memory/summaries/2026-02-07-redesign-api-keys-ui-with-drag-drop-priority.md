## Summary - Redesign API Keys UI với Drag-Drop Priority - 07/02/2026

### ✅ Đã Hoàn Thành

- [x] Backend: Tạo SystemLog model cho database logging
- [x] Backend: Thêm priority_chat/priority_embedding vào ApiKey
- [x] Backend: API `/api-keys/reorder` để lưu thứ tự mới
- [x] Frontend: Cài đặt motion-v library
- [x] Frontend: Tách Chat/Embedding sections
- [x] Frontend: Drag-drop với số thứ tự (1 = Primary)
- [x] Frontend: Provider badges (OpenAI, Gemini, DeepSeek)

### 📝 Chi Tiết Thực Hiện

1. **SystemLog Model**: Tạo model mới để lưu log với type (api-key, chat...) và level (info, warning, error, success)
2. **LogService**: Service với các method Vietnamese cho API key logs
3. **Priority Fields**: Thêm `priority_chat`, `priority_embedding` vào ApiKey
4. **Reorder Endpoint**: `PUT /models/api-keys/reorder` để lưu thứ tự drag-drop
5. **Frontend UI**: Dùng Reorder component từ motion-v, tách 2 sections Chat/Embedding

### 🔧 Files Đã Thay Đổi

- `backend/app/models/system_log.py` - **NEW** SystemLog model
- `backend/app/services/log_service.py` - **NEW** Log service
- `backend/app/models/api_usage.py` - Thêm priority fields
- `backend/app/api/v1/models.py` - Thêm reorder endpoint
- `client/src/views/settings/ApiKeysSettingsView.vue` - Redesign UI

### ⚠️ Lưu Ý

- Cần chạy migration để thêm columns mới: `system_logs` table và `priority_chat`/`priority_embedding`
- Fallback auto-move logic chưa implement (cần thêm ở chatbot_service)

### 🔄 Next Steps

- [ ] Chạy alembic migration
- [ ] Test drag-drop trên browser
- [ ] Implement fallback logic trong chatbot_service
