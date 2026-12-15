# Cài đặt API Keys

## Mục đích

Trang cấu hình **API key** cho các nhà cung cấp AI (OpenAI, v.v.) và thứ tự ưu tiên model: dùng key nào, model nào cho chatbot, embedding, v.v.

## Đối tượng sử dụng

Admin hoặc người có quyền cài đặt tích hợp (thường Admin).

## Chức năng chính

- Xem danh sách API key đã thêm: tên, nhà cung cấp, trạng thái (đang dùng / lỗi), ưu tiên.
- Thêm API key mới: chọn provider, nhập key (hoặc secret), đặt tên và thứ tự ưu tiên.
- Chỉnh sửa hoặc xóa key; kéo thả để đổi thứ tự ưu tiên (key nào được thử trước).
- Kiểm tra kết nối (test) để đảm bảo key hợp lệ.
- Có thể cấu hình model mặc định cho chat/embedding (tùy giao diện).

## Hướng dẫn nhanh

1. Vào **Cài đặt → Khóa API** trong tenant.
2. Bấm **Thêm Key**, chọn nhà cung cấp, nhập tên hiển thị và khóa, sau đó chọn hoặc nhập model.
3. Lưu khóa và dùng nút kiểm tra kết nối trên dòng khóa để xác thực lại. Có thể đặt làm khóa chính hoặc đổi thứ tự ưu tiên theo loại model.

## Groq và Cloudflare Workers AI

| Nhà cung cấp | Thông tin cần nhập | Loại model |
| --- | --- | --- |
| Groq | API Key GroqCloud và tên model | Chat |
| Cloudflare Workers AI | API Token có quyền chạy Workers AI, Account ID gồm 32 ký tự hệ thập lục phân và tên model | Chat hoặc Embedding, mỗi dòng khóa chọn một model |

Hệ thống tự tạo Base URL chính thức cho hai nhà cung cấp. Với Cloudflare, lấy **Account ID** của tài khoản có Workers AI trong Cloudflare Dashboard. Khi chuyển sang một model Embedding khác, hãy tạo lại embedding cho dữ liệu hiện có để kết quả tìm kiếm sử dụng cùng model.

## Liên quan

- [docs/ENVIRONMENT_SETUP.md](../ENVIRONMENT_SETUP.md) — Biến môi trường (có thể override bằng UI)
- [settings-prompts.md](settings-prompts.md) — Prompt dùng model do API key cung cấp
