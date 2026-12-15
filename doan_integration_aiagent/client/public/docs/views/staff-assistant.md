# Trợ lý nhân viên (Staff Assistant)

## Mục đích

Trang chat với **Staff Assistant**: bot hỗ trợ nhân viên tra cứu lịch làm việc, SOP, quy định nội bộ, swap ca, nghỉ phép, v.v. dựa trên RAG và tools (lịch, leave, …).

## Đối tượng sử dụng

Nhân viên và Admin đã đăng nhập.

## Chức năng chính

- Gửi tin nhắn (text) và nhận phản hồi từ Staff Assistant.
- Bot có thể: tra lịch làm việc, kiểm tra ca, hướng dẫn tạo đơn xin nghỉ, giải thích quy định, gợi ý swap ca.
- Lịch sử hội thoại được lưu theo phiên (có thể xem lại).
- Giao diện tương tự chat: ô nhập tin nhắn, luồng tin nhắn, có thể hỗ trợ markdown.

## Hướng dẫn nhanh

1. Mở trang Trợ lý nhân viên.
2. Gõ câu hỏi (ví dụ: "Lịch của tôi tuần này?", "Làm sao xin nghỉ phép?").
3. Đọc câu trả lời; tiếp tục hỏi nếu cần.

## Liên quan

- [admin-assistant.md](admin-assistant.md) — Trợ lý Admin (dành Admin)
- [staff-calendar.md](staff-calendar.md) — Lịch làm việc
- [leave-requests.md](leave-requests.md) — Đơn xin nghỉ
- [settings-prompts.md](settings-prompts.md) — Cấu hình prompt cho agent
