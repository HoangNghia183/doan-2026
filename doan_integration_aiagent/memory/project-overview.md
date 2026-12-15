# Tổng quan dự án Chatbot Thương mại điện tử

## 1. Gợi ý tên đề tài

### Tiếng Việt

1. **"Xây dựng hệ thống chatbot đa tác nhân tích hợp cho quản lý doanh nghiệp thương mại điện tử"**
2. **"Phát triển nền tảng chatbot AI đa năng hỗ trợ vận hành doanh nghiệp bán lẻ trực tuyến"**
3. **"Hệ thống trợ lý AI đa tác nhân cho quản lý khách hàng, nhân viên và vận hành trong thương mại điện tử"**

### Tiếng Anh

1. **"Multi-Agent AI Chatbot Platform for E-Commerce Business Operations"**
2. **"Integrated Multi-Agent Conversational AI System for E-Commerce Enterprise Management"**
3. **"RAG-Powered Multi-Agent Assistant Platform for E-Commerce Operations"**

---

## 2. Công nghệ sử dụng

### Backend

| Công nghệ | Mục đích |
|-----------|----------|
| Python | Ngôn ngữ lập trình chính |
| FastAPI | Web framework xây dựng REST API |
| SQLAlchemy (async) | ORM |
| Alembic | Database migration |
| PostgreSQL | Cơ sở dữ liệu chính |
| pgvector | Vector database cho embedding |
| Redis | Cache, pub/sub, session |
| APScheduler | Lập lịch tác vụ tự động |

### Frontend

| Công nghệ | Mục đích |
|-----------|----------|
| Vue 3 | JavaScript framework |
| TypeScript | JavaScript có kiểu dữ liệu |
| Vite | Build tool |
| Vue Router | Điều hướng trang |
| Pinia | State management |
| Tailwind CSS | CSS framework |
| shadcn-vue | UI component library |

---

## 3. Danh sách chức năng chi tiết

### A. Quản lý Sản phẩm

| STT | Chức năng | Mô tả |
|-----|-----------|-------|
| 1 | Quản lý sản phẩm | CRUD sản phẩm, biến thể, hình ảnh |
| 2 | Đồng bộ sản phẩm | Pull sync từ hệ thống bên ngoài qua API |
| 3 | Inbound webhook | Nhận sự kiện product.created/updated/deleted từ hệ thống ngoài |
| 4 | Dynamic field mapping | Định nghĩa trường tùy chỉnh cho từng loại sản phẩm |
| 5 | AI embedding | Vector hóa sản phẩm phục vụ semantic search |
| 6 | Scheduler đồng bộ | Lên lịch đồng bộ tự động theo cron |
| 7 | Sync dashboard | Giao diện theo dõi trạng thái đồng bộ |

### B. Quản lý Đơn hàng

| STT | Chức năng | Mô tả |
|-----|-----------|-------|
| 1 | Đồng bộ đơn hàng | Sync orders từ hệ thống bên ngoài |
| 2 | Tra cứu đơn hàng | Tìm kiếm theo order ID, email, phone |
| 3 | Theo dõi trạng thái | Xem trạng thái đơn hàng real-time |
| 4 | Order tools cho AI | Agent có thể truy vấn, tìm kiếm đơn hàng |
| 5 | Cấu hình đồng bộ | UI cấu hình API endpoint, field mapping |

### C. Chatbot Khách hàng

| STT | Chức năng | Mô tả |
|-----|-----------|-------|
| 1 | Chat AI hỗ trợ khách hàng | RAG-based chatbot trả lời câu hỏi về sản phẩm, đơn hàng |
| 2 | Đa ngôn ngữ | Tự động nhận diện ngôn ngữ (vi/en/zh) và trả lời cùng ngôn ngữ |
| 3 | Handoff sang nhân viên | Tự động chuyển cuộc hội thoại khi AI không tự tin trả lời |
| 4 | Khảo sát CSAT | Khảo sát đánh giá hài lòng sau cuộc trò chuyện (1-5 sao) |
| 5 | Proactive chat | Tự động bật khung chat sau X giây người dùng truy cập |
| 6 | FAQ tự động | Tự động tạo FAQ từ lịch sử hội thoại (chạy hàng tuần) |
| 7 | Intent detection | Nhận diện ý định khách hàng (product_query, order_tracking, complaint...) |
| 8 | Widget embed | Nhúng chatbot vào website khách hàng |

### D. Trợ lý Nhân viên (Staff Agent)

| STT | Chức năng | Mô tả |
|-----|-----------|-------|
| 1 | Chat nội bộ | Staff assistant trả lời về lịch làm, SOP, quy trình |
| 2 | Tra cứu lịch làm việc | Tool `get_my_schedule` - xem lịch tuần hiện tại/tuần sau |
| 3 | Đăng ký ca làm | Gợi ý và đăng ký shift phù hợp |
| 4 | Xem yêu cầu đổi ca | Tool `list_my_swap_requests` |
| 5 | Xem deadline | Tool `get_deadline_status` - deadline đăng ký, deadline swap |
| 6 | Knowledge base nội bộ | Truy xuất tài liệu policy/onboarding/SOP qua RAG |
| 7 | Feedback loop | Đánh giá câu trả lời (👍/👎) để cải thiện |

### E. Trợ lý Quản trị viên (Admin Agent)

| STT | Chức năng | Mô tả |
|-----|-----------|-------|
| 1 | Ops Agent | Tư vấn doanh thu, lợi nhuận, nhân sự, sản phẩm |
| 2 | Legal Agent | Tư vấn pháp lý, thuế, lao động, compliance |
| 3 | Auto-detect mode | Tự động chọn agent phù hợp dựa trên câu hỏi |
| 4 | Tính lợi nhuận | Tool `calculate_profit` - tính profit theo kỳ |
| 5 | Tính lương | Tool `calculate_staff_payroll` - tính lương nhân viên |
| 6 | Báo cáo bán hàng | Tool `get_sales_summary` - tổng hợp doanh số |
| 7 | Báo cáo nhân sự | Tool `get_staff_summary` - tổng hợp nhân sự & ca làm |
| 8 | Báo cáo sản phẩm | Tool `get_product_summary` - tổng hợp danh mục |
| 9 | Tổng hợp CSAT | Tool `get_csat_summary` - thống kê hài lòng khách hàng |
| 10 | Cảnh báo bất thường | Tool `get_anomaly_alerts` - cảnh báo anomaly |
| 11 | Deadline thuế | Tool `get_upcoming_tax_deadlines` - tra cứu deadline thuế |
| 12 | So sánh đa tổ chức | Tool `get_org_comparison` - so sánh KPI giữa các tổ chức |
| 13 | Export báo cáo | Xuất PDF/CSV (sales, payroll, products) |
| 14 | Legal disclaimer | Cảnh báo "không thay thế tư vấn chuyên gia" |

### F. Quản lý Ca làm & Nhân sự

| STT | Chức năng | Mô tả |
|-----|-----------|-------|
| 1 | Work Shifts | Định nghĩa ca làm việc (tên, giờ bắt đầu, giờ kết thúc) |
| 2 | Staff Schedule | Đăng ký ca theo tuần |
| 3 | Shift Swap | Yêu cầu đổi ca + phê duyệt từ manager |
| 4 | Conflict Detection | Phát hiện xung đột ca làm (overlap time) |
| 5 | Leave Request | Đơn xin nghỉ phép (annual, sick, personal, unpaid) |
| 6 | Leave Approval | Workflow phê duyệt đơn nghỉ phép |
| 7 | Attendance Tracking | Check-in / Check-out với timestamp |
| 8 | Auto Shift Detection | Tự động gắn shift_id khi check-in |
| 9 | Staff Calendar | Xem lịch làm việc dạng calendar |

### G. Knowledge Base & RAG

| STT | Chức năng | Mô tả |
|-----|-----------|-------|
| 1 | Upload tài liệu | Hỗ trợ PDF, DOCX, text |
| 2 | Tag system | Phân loại theo staff/legal/policy/admin/onboarding |
| 3 | Embedding | pgvector cho semantic search |
| 4 | Chunking | Chia nhỏ document thành các đoạn |
| 5 | Metadata filter | RAG với category_filter, tags_filter |
| 6 | Tab pháp lý | Tab riêng cho tài liệu pháp lý |
| 7 | Tab nhân viên | Tab riêng cho tài liệu SOP/policy/onboarding |

### H. Legal Ingestion Pipeline

| STT | Chức năng | Mô tả |
|-----|-----------|-------|
| 1 | RSS Crawler | Crawl văn bản pháp luật từ nguồn RSS |
| 2 | Auto embed | Tự động embedding và lưu vào KB |
| 3 | Deduplication | Loại bỏ trùng lặp theo URL hash |
| 4 | Daily job | Chạy tự động 2:00 AM hàng ngày |
| 5 | Manual trigger | Endpoint kích hoạt thủ công |

### I. Anomaly Detection & Alerts

| STT | Chức năng | Mô tả |
|-----|-----------|-------|
| 1 | Revenue drop | Cảnh báo doanh thu giảm >20% |
| 2 | Cancel rate | Cảnh báo tỷ lệ hủy đơn >15% |
| 3 | Out of stock | Cảnh báo >10 sản phẩm hết hàng |
| 4 | Unanswered conv | Cảnh báo >30% cuộc hội thoại chưa trả lời |
| 5 | Scheduled check | Kiểm tra mỗi 6 giờ |
| 6 | WebSocket push | Đẩy alert real-time qua WebSocket |

### J. Lịch thuế (Tax Calendar)

| STT | Chức năng | Mô tả |
|-----|-----------|-------|
| 1 | Tax Events | Danh sách deadline thuế Việt Nam |
| 2 | CRUD events | Thêm/sửa/xóa sự kiện thuế |
| 3 | Reminder 7 ngày | Nhắc nhở 7 ngày trước deadline |
| 4 | Reminder 1 ngày | Nhắc nhở 1 ngày trước deadline |
| 5 | Calendar view | Giao diện xem dạng lịch |

### K. Multi-Org & Super Admin

| STT | Chức năng | Mô tả |
|-----|-----------|-------|
| 1 | Global Config | Cấu hình mặc định toàn hệ thống |
| 2 | Org Settings | Ghi đè cấu hình theo từng tổ chức |
| 3 | Settings inheritance | Logic merge config (global → org) |
| 4 | Multi-Org Analytics | So sánh KPI giữa các organization |
| 5 | Super Admin Dashboard | Quản lý toàn bộ organizations |

### L. Notification & Real-time

| STT | Chức năng | Mô tả |
|-----|-----------|-------|
| 1 | WebSocket notifications | Push notification real-time |
| 2 | Redis pub/sub | Fan-out thông báo đến nhiều clients |
| 3 | Notification Bell | UI component hiển thị thông báo |
| 4 | Read/Unread state | Đánh dấu đã đọc/chưa đọc |

### M. Authentication & Authorization

| STT | Chức năng | Mô tả |
|-----|-----------|-------|
| 1 | JWT Authentication | Xác thực dựa trên token |
| 2 | OAuth Social Login | Đăng nhập qua Google, Facebook |
| 3 | Role-based access | Phân quyền theo vai trò: Admin, Staff, Customer |
| 4 | Organization isolation | Dữ liệu tách biệt theo tổ chức |
| 5 | Super Admin role | Quản lý đa tổ chức |

### N. Cấu hình & Tùy chỉnh

| STT | Chức năng | Mô tả |
|-----|-----------|-------|
| 1 | Widget settings | Tùy chỉnh giao diện chat widget |
| 2 | Canned responses | Mẫu trả lời nhanh cho staff |
| 3 | Prompt templates | Quản lý system prompt cho AI |
| 4 | AI Config | Cấu hình LLM provider, model, temperature |
| 5 | API Keys | Quản lý API key cho tích hợp |
| 6 | Holiday management | Cấu hình ngày nghỉ lễ |
| 7 | Business hours | Cấu hình giờ làm việc |
| 8 | Appearance | Tùy chỉnh theme, màu sắc |

### O. Báo cáo & Phân tích

| STT | Chức năng | Mô tả |
|-----|-----------|-------|
| 1 | Analytics Dashboard | Tổng quan KPI |
| 2 | Staff Analytics | Thống kê hiệu suất nhân viên |
| 3 | Conversation analytics | Thống kê cuộc hội thoại |
| 4 | Export PDF | Xuất báo cáo dạng PDF |
| 5 | Export CSV | Xuất dữ liệu dạng CSV |

### P. System & Logging

| STT | Chức năng | Mô tả |
|-----|-----------|-------|
| 1 | System logging | Audit log toàn hệ thống |
| 2 | Sync logging | Log đồng bộ sản phẩm/đơn hàng |
| 3 | Chat logging | Log cuộc hội thoại AI |
| 4 | Error tracking | Theo dõi lỗi hệ thống |

---

## 4. Kiến trúc hệ thống

```
┌─────────────────────────────────────────────────────────────────┐
│                       Frontend (Vue 3)                          │
├─────────────────────────────────────────────────────────────────┤
│  Customer Widget │ Staff Dashboard │ Admin Dashboard │ Super   │
│                  │                 │                 │ Admin   │
└────────┬─────────┴────────┬────────┴────────┬────────┴─────────┘
         │                  │                  │
         ▼                  ▼                  ▼
┌─────────────────────────────────────────────────────────────────┐
│                      REST API (FastAPI)                         │
├─────────────────────────────────────────────────────────────────┤
│  /chat  │ /staff-chat │ /admin-chat │ /products │ /orders │... │
└────────┬────────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────────────┐
│                       Service Layer                             │
├──────────┬──────────┬──────────┬──────────┬──────────┬──────────┤
│ Chatbot  │ RAG      │ Product  │ Order    │ Staff    │ Admin    │
│ Service  │ Engine   │ Sync     │ Sync     │ Tools    │ Tools    │
└────┬─────┴────┬─────┴────┬─────┴────┬─────┴────┬─────┴────┬─────┘
     │          │          │          │          │          │
     ▼          ▼          ▼          ▼          ▼          ▼
┌─────────────────────────────────────────────────────────────────┐
│                         Data Layer                              │
├──────────────────┬──────────────────┬───────────────────────────┤
│   PostgreSQL     │     pgvector     │         Redis             │
│   (Main DB)      │   (Embeddings)   │   (Cache/Pub-Sub)         │
└──────────────────┴──────────────────┴───────────────────────────┘
```

---

## 5. Các Agent trong hệ thống

| Agent | Đối tượng phục vụ | Chức năng chính |
|-------|-------------------|-----------------|
| **Customer Chatbot** | Khách hàng | Hỗ trợ sản phẩm, đơn hàng, FAQ |
| **Staff Assistant** | Nhân viên | Lịch làm, nghỉ phép, SOP, onboarding |
| **Admin Ops Agent** | Quản trị viên | Báo cáo doanh thu, lợi nhuận, nhân sự |
| **Admin Legal Agent** | Quản trị viên | Tư vấn pháp lý, thuế, lao động |

---

## 6. Phạm vi UI dashboard (đồ án)

Menu và route đối chiếu mã nguồn (sidebar, router, feature flag): **[ui-scope-dong-an.md](./ui-scope-dong-an.md)** — tránh mô tả nhầm các màn đã ẩn (ví dụ Khách hàng) hoặc chỉ bật khi `VITE_FEATURE_STAFF_MODULE`. **Thiết kế bảng / ERD trong đồ án:** các bảng chỉ gắn với UI đã ẩn thì **không mô tả, không vẽ** (chi tiết [erd-ui-scope.md](./erd-ui-scope.md)).

---

## 7. Tổng kết

Dự án này là một **nền tảng chatbot AI đa tác nhân (multi-agent)** toàn diện cho doanh nghiệp thương mại điện tử, bao gồm:

- **16 nhóm chức năng chính** với hơn **80 tính năng cụ thể**
- **4 loại agent AI** phục vụ các đối tượng khác nhau
- **RAG-powered** với pgvector cho semantic search
- **Real-time** với WebSocket và Redis pub/sub
- **Multi-tenant** hỗ trợ nhiều tổ chức

Phù hợp cho đề tài nghiên cứu về **AI ứng dụng trong quản trị doanh nghiệp thương mại điện tử**.
