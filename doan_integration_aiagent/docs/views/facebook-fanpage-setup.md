# Kết nối Facebook Fanpage (Messenger)

Tài liệu này mô tả cách nối **Fanpage** với hệ thống để khách nhắn qua Messenger được xử lý bởi chatbot và nhân viên trên dashboard.

## Điều kiện

- Tài khoản **Admin** trong khách thuê (Cài đặt → **Facebook Fanpage**).
- Server backend có URL **HTTPS** công khai (production). Môi trường dev có thể dùng [ngrok](https://ngrok.com/) hoặc tunnel tương tự.
- Biến môi trường `ENCRYPTION_KEY` đã cấu hình (để mã hóa token trên database).

## Bước 1 — Meta Developer & ứng dụng

1. Vào [developers.facebook.com](https://developers.facebook.com/) → **My Apps** → **Create App** (loại phù hợp với Messenger / Business).
2. Trong app, thêm sản phẩm **Messenger** và **Webhooks** (nếu được gợi ý).
3. Ghi lại **App ID** và **App Secret** (Settings → Basic).

## Bước 2 — Page Access Token

1. Trong Meta App, mục **Messenger** → **Instagram settings** / **Messenger API** (tùy giao diện), thêm **Facebook Page** và cấp quyền cần thiết.
2. Tạo **Page Access Token** (long-lived nếu có hướng dẫn trong Meta). Token này dùng để **gửi tin nhắn** (`POST /me/messages`).
3. Ghi lại **Page ID** (trang Facebook → About / hoặc Meta Page Settings).

## Bước 3 — Webhook URL và Verify Token

1. Trong dashboard, mở **Cài đặt → Facebook Fanpage**, sao chép **Webhook URL** (dạng `https://<host>/api/v1/webhooks/facebook`).
2. Tự đặt một chuỗi **Verify token** (bất kỳ, ví dụ chuỗi ngẫu nhiên dài). Chuỗi này phải **trùng** với giá trị bạn nhập và lưu trong form cấu hình.
3. Trên Meta App → **Messenger** → **Webhooks** → **Add Callback URL**:
   - **Callback URL**: URL webhook ở trên.
   - **Verify Token**: đúng chuỗi bạn đã lưu trong hệ thống.
4. Sau khi Meta verify thành công (GET), đăng ký subscription field **`messages`** (và các field khác nếu cần sau này).

## Bước 4 — Lưu cấu hình trong dashboard

Tại **Cài đặt → Facebook Fanpage**, điền:

| Trường | Mô tả |
|--------|--------|
| **Page ID** | ID Fanpage (bắt buộc). |
| **Verify token** | Trùng với Webhooks trên Meta. |
| **Meta App ID** | App ID bước 1. |
| **Page Access Token** | Token gửi tin (bước 2). |
| **Meta App Secret** | Dùng để xác thực header `X-Hub-Signature-256` khi Meta POST webhook (bắt buộc cho môi trường thật). |

Nhấn **Lưu Facebook**. Token và secret được **mã hóa** trên server; lần sau chỉ cần nhập lại khi đổi token.

## Bước 5 — Kiểm tra

1. Gửi tin nhắn tới Fanpage từ tài khoản Facebook cá nhân.
2. Trên dashboard, mở **Hội thoại** — kênh **Fanpage** / `facebook` — phải thấy hội thoại và tin nhắn.
3. **Tên và ảnh đại diện** khách: backend gọi Graph API (`first_name`, `last_name`, `name`, `profile_pic`) bằng **Page Access Token** khi nhận tin; lưu vào khách hàng và hiển thị trên danh sách / header hội thoại. Nếu chưa thấy, gửi thêm một tin nhắn thử (hoặc kiểm tra token còn hạn và quyền `pages_messaging`).
4. Nếu AI bật, bot sẽ trả lời qua Messenger; nếu chuyển nhân viên, tin từ staff cũng được đẩy ra Messenger.

## Xử lý sự cố

| Hiện tượng | Gợi ý |
|------------|--------|
| Meta báo verify webhook thất bại | Kiểm tra URL HTTPS, Verify token trùng khớp, backend đang chạy và không chặn GET. |
| POST webhook 403 | Thiếu hoặc sai **App Secret** trong cấu hình; hoặc body bị proxy sửa (phải verify trên raw body). |
| Không nhận tin | Đã subscribe field `messages`? Page đã kết nối đúng app? Page ID trong form đúng? |
| Không gửi được tin ra | Page token hết hạn hoặc thiếu quyền `pages_messaging`; tạo lại token và lưu lại. |

## Tài liệu Meta

- [Messenger Platform — Webhooks](https://developers.facebook.com/docs/messenger-platform/webhooks)
- [Send API](https://developers.facebook.com/docs/messenger-platform/reference/send-api)
