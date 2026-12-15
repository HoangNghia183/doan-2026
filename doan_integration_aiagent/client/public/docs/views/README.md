# Hướng dẫn theo từng trang

Tài liệu này mô tả **mục đích** và **chức năng chính** của từng trang trong ứng dụng. Dùng khi cần biết một trang dùng để làm gì hoặc khi onboard người dùng mới.

**Phạm vi UI đồ án (menu đã thu hẹp, cờ feature):** xem **[ui-scope-dong-an.md](../ui-scope-dong-an.md)** — danh sách mục **có trên sidebar**, mục **ẩn khỏi menu** (ví dụ Khách hàng), mục **chỉ khi** `VITE_FEATURE_STAFF_MODULE`, và **admin-only**. Bảng dưới đây liệt kê toàn bộ file doc trang; không phải mục nào cũng còn trên menu.

---

## Dashboard

| Trang | Mô tả ngắn | Doc |
|-------|-------------|-----|
| Dashboard | Khung layout chính, sidebar và điều hướng | [Xem tài liệu](dashboard.md) |

---

## Đăng nhập / Đăng ký

| Trang | Mô tả ngắn | Doc |
|-------|-------------|-----|
| Đăng nhập | Đăng nhập vào dashboard | [Xem tài liệu](login.md) |
| Đăng ký | Tạo tài khoản mới | [Xem tài liệu](register.md) |
| Quên mật khẩu | Gửi email đặt lại mật khẩu | [Xem tài liệu](forgot-password.md) |

---

## Hội thoại & CRM

| Trang | Mô tả ngắn | Doc |
|-------|-------------|-----|
| Hội thoại | Quản lý và trả lời chat với khách | [Xem tài liệu](conversations.md) |
| Hội thoại chưa xử lý | Danh sách hội thoại chưa được phản hồi | [Xem tài liệu](pending.md) *(kiểm tra router — có thể không còn route)* |
| Khách hàng | Quản lý thông tin khách hàng | [Xem tài liệu](customers.md) — **ẩn khỏi sidebar**; chỉ deep-link `/dashboard/customers` |
| Liên hệ | Quản lý danh bạ / contacts | [Xem tài liệu](contacts.md) |

---

## Sản phẩm & Kiến thức

| Trang | Mô tả ngắn | Doc |
|-------|-------------|-----|
| Sản phẩm | Danh sách sản phẩm, cấu hình trường, **đồng bộ sản phẩm** (component nhúng; không có mục menu riêng) | [Xem tài liệu](products.md) |
| Knowledge Base | Tài liệu nền cho chatbot, tags | [Xem tài liệu](knowledge-base.md) |

---

## Phân tích & Báo cáo

| Trang | Mô tả ngắn | Doc |
|-------|-------------|-----|
| Phân tích | Báo cáo analytics theo tổ chức | [Xem tài liệu](analytics.md) |
| Quản lý khách thuê | KPI đa tổ chức, CRUD khách thuê (Admin); thay cho trang Phân tích đa tổ chức cũ | [Xem tài liệu](tenants.md) |

---

## Nhân sự & Lịch làm việc

*Chỉ hiện trên menu khi `VITE_FEATURE_STAFF_MODULE=true` (trừ **Hội thoại được giao** — luôn có cho role staff).*

| Trang | Mô tả ngắn | Doc |
|-------|-------------|-----|
| Lịch nhân sự | Lịch làm việc, ca, swap | [Xem tài liệu](staff-calendar.md) |
| Trợ lý nhân viên | Chat với Staff Assistant | [Xem tài liệu](staff-assistant.md) |
| Live chat nhân viên | Giao diện live chat cho staff | [Xem tài liệu](staff-live-chat.md) |
| Đơn xin nghỉ | Tạo và xem đơn xin nghỉ của mình | [Xem tài liệu](leave-requests.md) |
| Chấm công | Ghi nhận điểm danh vào/ra | [Xem tài liệu](attendance.md) |

---

## Admin & Đồng bộ

| Trang | Mô tả ngắn | Doc |
|-------|-------------|-----|
| Trợ lý Admin | Chat với Admin Assistant (Admin) | [Xem tài liệu](admin-assistant.md) |
| Đồng bộ (tổng quan) | Trạng thái sync theo org: dùng **Quản lý khách thuê**; chi tiết trong Sản phẩm → Đồng bộ | [sync-dashboard.md](sync-dashboard.md) (lưu ý chuyển hướng) |
| Gợi ý FAQ | Tạo/gợi ý FAQ từ hội thoại (Admin) | [Xem tài liệu](faq-suggestions.md) |

---

## Cài đặt (Settings)

| Trang | Mô tả ngắn | Doc |
|-------|-------------|-----|
| API Keys | Quản lý API key cho AI, ưu tiên model | [Xem tài liệu](settings-api-keys.md) |
| Tổ chức | Tên, slug, mô tả nội bộ, link tới widget/tenant | [Xem tài liệu](settings-organization.md) |
| Widget | Cấu hình và mã nhúng chat widget | [Xem tài liệu](settings-widget.md) |
| Prompts | Mẫu prompt cho chatbot | [Xem tài liệu](settings-prompts.md) |
| Canned Responses | Câu trả lời nhanh | [Xem tài liệu](settings-canned-responses.md) |
| Nhân sự | Cài đặt nhân viên, vai trò | [Xem tài liệu](settings-staff.md) |
| Giao diện | Giao diện, theme | [Xem tài liệu](settings-appearance.md) |
| Hướng dẫn cài đặt | Nhúng widget, đồng bộ dữ liệu và tích hợp tra cứu | [Xem tài liệu](settings-setup-guide.md) |
| Lịch làm việc | Ca làm việc, lịch gán | [Xem tài liệu](settings-schedules.md) |
| Ngày nghỉ | Ngày nghỉ lễ, nghỉ công ty | [Xem tài liệu](settings-holidays.md) |
| Đồng bộ đơn hàng | Cấu hình Order Sync API | [Xem tài liệu](settings-order-sync.md) |
| Phân tích nhân sự | Báo cáo nhân sự | [Xem tài liệu](settings-staff-analytics.md) |
| Cấu hình toàn cục | Global config (Admin) | [Xem tài liệu](settings-global-config.md) |
| Quản lý đơn nghỉ | Duyệt/từ chối đơn xin nghỉ (Admin) | [Xem tài liệu](settings-leave-management.md) |

---

## Liên quan

- [QUICK_START.md](../QUICK_START.md) — Chạy ứng dụng
- [ENVIRONMENT_SETUP.md](../ENVIRONMENT_SETUP.md) — Biến môi trường
