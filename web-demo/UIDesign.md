# Định hướng UI Mạch Mobile

## Lý do thay đổi

Phiên bản graphite và xanh lục có độ tương phản màu thấp so với dashboard Chatbot AI dùng xanh teal. Hai trang còn chia sẻ nhiều tín hiệu thị giác như tiêu đề sans, nút bo tròn, nền lạnh và các khối thẻ có viền. Mạch Mobile cần đọc như một cửa hàng thiết bị, từ trang chủ đến phiếu thanh toán.

## Năm quyết định thiết kế

- **Sản phẩm.** Cửa hàng demo giúp người mua chọn phiên bản điện thoại theo nhu cầu, xem giá và theo dõi đơn trên tài khoản.
- **Tính cách.** Rõ ràng, ấm, chú trọng chi tiết.
- **Bối cảnh.** Tạp chí bán lẻ thiết bị in trên giấy kem, với mực nâu và phiếu niêm yết đỏ gạch.
- **Điểm nhấn.** Ảnh thiết bị khổ rộng và phiếu phiên bản đặt cạnh nhau trên trang chủ. Trang chi tiết đưa giá, biến thể và nút mua vào một phiếu riêng.
- **Dấu hiệu nhận diện.** Đường viền đứt nét phân cách giá và thông tin trên phiếu niêm yết. Chi tiết này lặp lại ở khối mua hàng, báo giá và biên nhận.

## Hệ thống giao diện

| Hạng mục | Quy tắc |
| --- | --- |
| Màu | Nền giấy kem `#f7f0e4`, mặt giấy sáng `#fffaf2`, nền phụ `#efe3d3`, mực nâu `#302218`, chữ phụ `#574338` và đường kẻ `#d9c8b5`. Đỏ gạch `#913b2b` dành cho hành động chính, mục đang chọn và giá. Màu trạng thái đi kèm nhãn chữ. |
| Chữ | Georgia cho tiêu đề trang và tên sản phẩm. Segoe UI cho thao tác, biểu mẫu và nội dung dài. Mã SKU dùng Cascadia Mono hoặc Consolas. Giá và số lượng dùng chữ số cùng độ rộng. |
| Điều hướng | Thanh ngang nền đỏ gạch, thương hiệu và liên kết màu kem. Trên điện thoại, menu thu gọn có điều khiển bàn phím. |
| Trang chủ | Tiêu đề và lời dẫn chia hai cột trên máy tính. Bên dưới là ảnh máy và phiếu có tên, mã, phiên bản, tồn kho và giá lấy từ SKU đang bán. Dải tồn kho, thanh toán và theo dõi đơn nằm ngay sau ảnh. |
| Danh mục | Bộ lọc hãng xếp dọc ở trái trên máy tính, trải ngang trên điện thoại. Mỗi sản phẩm là một ô ảnh, thông tin và giá phân cách bằng đường kẻ. Hiển thị đầy đủ hai cấu hình có cùng tên mẫu. |
| Chi tiết và mua hàng | Ảnh đặt cạnh phiếu mua với giá và trạng thái tồn kho. Bảng thông số nằm phía dưới. Checkout dùng một cột nhập liệu và một phiếu giỏ hàng. Tổng tiền, giảm giá và phí giao được phân tách rõ. |
| Tài khoản, đơn và quản trị | Sử dụng cùng màu giấy, tiêu đề serif và đường phân cách. Biên nhận hiển thị mã đơn và các mốc theo dõi. Quản trị dùng thanh mục gạch chân và bảng mật độ vừa, chuyển thành các hàng có nhãn trên màn hình nhỏ. |
| Khoảng cách và tương tác | Dùng lưới 4 px. Trường nhập và nút chính cao ít nhất 44 px. Góc 2–4 px tạo cảm giác nhãn in. Focus rõ, phản hồi màu nhanh và tôn trọng tùy chọn giảm chuyển động. |

Sử dụng ảnh thiết bị hiện có và hiển thị chú thích minh họa. Màu widget dành riêng cho tenant Mạch Mobile, áp dụng lại bằng `node integrate.mjs --widget-theme`. Lệnh giữ lời chào, lệnh tắt và phiên khách của hệ thống.

## Nghiệm thu

Kiểm tra trang chủ, tìm kiếm và bộ lọc, hai SKU Galaxy A56, chi tiết, giỏ hàng, báo giá, QR mô phỏng, lịch sử đơn, menu di động, quản trị và widget. Kiểm tra ở 1440 px và 375 px. Các thay đổi giao diện giữ mã SKU, dữ liệu và các điểm vào nghiệp vụ đang dùng.

Phương pháp rà soát dựa trên [Unslop của Damir Sokolovsky](https://heydamir.design/unslop), giấy phép CC BY 4.0.

### Kết quả kiểm tra

Trình duyệt ở 1440 và 375 px xác nhận bố cục mới, danh mục đủ 12 SKU, hai phiên bản Galaxy A56 hiển thị riêng, chi tiết và menu hoạt động. Kiểm tra bốn mục quản trị, báo giá và lịch sử đơn. Widget dùng đúng màu đỏ gạch sau khi nạp cấu hình. Bộ kiểm thử cửa hàng đạt.
