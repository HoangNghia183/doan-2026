# Hướng dẫn cài đặt

## Mở hướng dẫn

Trong bảng điều khiển khách thuê, vào **Hệ thống → Cài đặt → Bắt đầu → Hướng dẫn cài đặt**. Trang hiển thị mã nhúng theo khách thuê mà backend trả về.

## Thiết lập widget

1. Trong **Khóa API**, thêm và kiểm tra khóa **Chat**. Chatbot thử mô hình ở vị trí 1 trước. Cấu hình **Embedding** riêng cho tìm kiếm sản phẩm và tài liệu.
2. Trong **Thiết lập chung**, chỉnh giao diện và lời chào.
3. Trong **Hướng dẫn cài đặt**, chọn cách website kết nối API. Chọn **Gọi trực tiếp API** nếu backend cho phép origin của website qua CORS. Chọn **Qua proxy của website** nếu website đã chuyển tiếp `/api/v1` và WebSocket đến backend AI Chatbot.
4. Bấm **Sao chép mã** và dán ngay trước `</body>`. Kiểm tra nút chat, câu trả lời và mục **Hội thoại** của đúng khách thuê.

## Tích hợp cửa hàng

- **Sản phẩm → Đồng bộ API** và **Đơn hàng → Đồng bộ API** lấy dữ liệu từ API nguồn. Kiểm tra kết nối, ánh xạ các trường, lưu cấu hình rồi bấm **Đồng bộ ngay**.
- **Cài đặt → Tích hợp → Tích hợp tra cứu** cần API phiên khách và API xử lý tra cứu của cửa hàng. Thay mã nhúng cơ bản bằng mã tạo ở màn này. Gọi `window.refreshLookupWidget()` khi khách đăng nhập, đăng xuất hoặc đổi tài khoản. Thử bằng hai tài khoản để xác nhận mỗi người chỉ xem được đơn của mình.
- Tạo đơn và thanh toán qua chat cần API cửa hàng hỗ trợ các thao tác đó.

## Mục liên quan

- [Khóa API](settings-api-keys.md)
- [Cài đặt widget](settings-widget.md)
- [Sản phẩm](products.md)
- [Đơn hàng](settings-order-sync.md)
