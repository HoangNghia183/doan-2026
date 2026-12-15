# Knowledge Base

## Mục đích

Trang quản lý tài liệu nền (knowledge base) cho chatbot: thêm, sửa, xóa tài liệu và gán tags để RAG/chatbot trả lời dựa trên nội dung này.

## Đối tượng sử dụng

Nhân viên và Admin đã đăng nhập (thường Admin hoặc người phụ trách nội dung chỉnh sửa KB).

## Chức năng chính

- Xem danh sách tài liệu: tiêu đề, nội dung rút gọn, tags, ngày tạo/cập nhật.
- Tìm kiếm và lọc theo tag hoặc từ khóa.
- Thêm tài liệu mới: nhập tiêu đề, nội dung (text/markdown), chọn tags.
- Chỉnh sửa hoặc xóa tài liệu.
- Quản lý tags: tạo tag, gán tag cho tài liệu; có thể dùng tags để chia KB theo agent (customer/staff/admin).
- Hệ thống tự embed nội dung để semantic search (RAG) khi có cấu hình.
- Nút **Nhúng tài liệu thiếu**: chỉ tạo embedding cho tài liệu chưa có vector, không chạy lại toàn bộ.
- Tab pháp lý hỗ trợ thu thập dữ liệu theo nhóm pháp lý quản trị doanh nghiệp TMĐT từ danh sách nguồn được cho phép.

## Quy ước hiển thị tag

- Tag vẫn lưu raw ở backend để không ảnh hưởng lọc/RAG.
- UI hiển thị tiếng Việt cho các tag phổ biến: `faq`, `policy`, `onboarding`, `operations`, `legal`, `tax`, `labor-law`, `social-insurance`, `consumer-rights`, `ecommerce-law`.
- Nếu tag chưa có mapping, UI hiển thị nguyên văn tag gốc.

## Hướng dẫn nhanh

1. Xem danh sách; dùng ô tìm kiếm hoặc lọc theo tag.
2. Thêm tài liệu: bấm Thêm tài liệu, điền tiêu đề và nội dung, chọn tags, lưu.
3. Dùng nút **Nhúng tài liệu thiếu** khi cần bổ sung embedding cho dữ liệu seed/tài liệu cũ.
4. Sửa: mở tài liệu cần sửa, chỉnh nội dung hoặc tags rồi lưu.

## Ghi chú an toàn

- Nội dung markdown/HTML hiển thị qua lớp sanitize để giảm rủi ro XSS.
- Khi crawl/import tài liệu pháp lý, chỉ bật các nguồn đã whitelist và giữ lọc theo chủ đề nghiệp vụ TMĐT.

## Liên quan

- [conversations.md](conversations.md) — Chatbot dùng KB để trả lời
- [settings-prompts.md](settings-prompts.md) — Prompt mẫu cho chatbot
- [products.md](products.md) — Sản phẩm cũng có thể là nguồn thông tin cho RAG
