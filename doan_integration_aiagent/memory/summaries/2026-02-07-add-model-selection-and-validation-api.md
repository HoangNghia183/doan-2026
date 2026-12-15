## Summary - Add Model Selection and Validation API - 07/02/2026

### ✅ Đã Hoàn Thành

- [x] Backend: `GET /models/available` - Lấy danh sách models từ provider
- [x] Backend: `POST /models/validate` - Validate API key + model trước khi save
- [x] Frontend: Tạo `ModelCombobox.vue` component tái sử dụng
- [x] Frontend: Tích hợp vào `ApiKeysSettingsView.vue`

### 📝 Chi Tiết Thực Hiện

1. **Backend Endpoints** (`models.py`):
   - `GET /models/available?provider=openai&api_key=xxx` - Fetch models từ OpenAI/Gemini/DeepSeek
   - `POST /models/validate` - Test API key + model hoạt động trước khi save
   - Phân loại model: chat vs embedding

2. **ModelCombobox Component**:
   - Auto-fetch models khi mở popup (không cần nút)
   - Dropdown + manual input support
   - Loading/error states
   - Keyboard navigation (Enter, Escape, Arrow keys)

3. **Integration**:
   - Thay thế input text bằng ModelCombobox
   - Validate trước khi save, block nếu fail

### 🔧 Files Đã Thay Đổi

- `backend/app/api/v1/models.py` - Thêm 2 endpoints mới
- `client/src/components/ModelCombobox.vue` - **NEW** Component tái sử dụng
- `client/src/views/settings/ApiKeysSettingsView.vue` - Tích hợp ModelCombobox

### ⚠️ Lưu Ý

- Proxy không hỗ trợ list models → User phải nhập tay
- DeepSeek không có embedding models
- Gemini miễn phí có rate limit

### 🔄 Next Steps

- [ ] Test với OpenAI API key thật
- [ ] Test với Gemini API key thật
