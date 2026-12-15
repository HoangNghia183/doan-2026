## Summary - Improve ConversationsView with shadcn-vue - 24/01/2026

### ✅ Đã Hoàn Thành
- [x] Fix API endpoint sai (từ `/staff/${staffId}/conversations` sang `/conversations/`)
- [x] Fix backend stats dùng lowercase thay vì uppercase enum values
- [x] Refactor ConversationsView.vue với shadcn-vue components
- [x] Thêm endpoint POST `/chat/{conversation_id}/staff-message` cho staff gửi tin nhắn
- [x] Thêm shadcn-vue components: Badge, ScrollArea, Tabs, Avatar, Select, Separator, Skeleton, Tooltip

### 📝 Chi Tiết Thực Hiện

1. **Backend Fixes**:
   - `conversations.py`: Sửa stats trả về uppercase enum values (AI_HANDLING, NEEDS_STAFF, etc.)
   - `chat.py`: Thêm `StaffMessageRequest` model và endpoint `/{conversation_id}/staff-message`

2. **Frontend Refactor**:
   - Sử dụng shadcn-vue components: Button, Input, Badge, Avatar, ScrollArea, Skeleton, Select
   - Sử dụng Lucide icons thay vì emoji
   - Gọi đúng API endpoint `/conversations/` với pagination
   - Thêm stats filter cards để filter theo status
   - Thêm pagination controls
   - Cải thiện UI/UX với proper styling

### 🔧 Files Đã Thay Đổi
- `backend/app/api/v1/conversations.py` - Fix stats uppercase enum values
- `backend/app/api/v1/chat.py` - Thêm staff-message endpoint
- `client/src/views/ConversationsView.vue` - Full refactor với shadcn-vue
- `client/src/components/ui/*` - Thêm nhiều shadcn-vue components mới

### ⚠️ Lưu Ý/Cảnh Báo
- Cần restart backend sau khi thay đổi
- API conversation dùng uppercase status values: AI_HANDLING, NEEDS_STAFF, STAFF_HANDLING, RESOLVED

### 🔄 Next Steps (Nếu có)
- [ ] Add real-time WebSocket updates to dashboard
- [ ] Add staff assignment dropdown
- [ ] Add conversation search by date range
