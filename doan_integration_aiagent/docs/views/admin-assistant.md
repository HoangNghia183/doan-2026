# Trợ lý Admin (Admin Assistant)

## Mục đích

Trang chat với **Admin Assistant**: bot hỗ trợ Admin tra cứu vận hành, pháp lý, báo cáo lợi nhuận/lương, thuế, anomaly, v.v. dựa trên RAG và tools (legal ingestion, analytics, …).

## Đối tượng sử dụng

Chỉ **Admin** (role admin). Nhân viên thường không thấy menu này hoặc bị chuyển hướng.

## Chức năng chính

- Gửi tin nhắn và nhận phản hồi từ Admin Assistant.
- Bot có thể: tra tài liệu pháp lý đã ingest, tính toán lợi nhuận/lương (nếu có tool), nhắc deadline thuế, báo anomaly, gợi ý cấu hình.
- Lịch sử hội thoại được lưu theo phiên.
- Giao diện chat: ô nhập, luồng tin nhắn, markdown.

## Hướng dẫn nhanh

1. Đăng nhập bằng tài khoản Admin; mở Trợ lý Admin.
2. Gõ câu hỏi (ví dụ: "Các sự kiện thuế sắp tới?", "Tóm tắt tài liệu pháp lý mới?").
3. Đọc câu trả lời và tiếp tục hỏi nếu cần.

## Liên quan

- [staff-assistant.md](staff-assistant.md) — Trợ lý nhân viên
- [settings-global-config.md](settings-global-config.md) — Cấu hình toàn cục
- [faq-suggestions.md](faq-suggestions.md) — Gợi ý FAQ
