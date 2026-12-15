# Định hướng UI Nếp Studio

## Đánh giá hiện trạng

Rà soát trang chủ đang chạy ở 1440 px và các thành phần danh mục, chi tiết, xác thực, đơn hàng và quản trị.

| Khu vực | Dấu hiệu quan sát được | Hướng xử lý |
| --- | --- | --- |
| Đầu trang | Logo ô nghiêng và nhiều chữ đậm tạo cảm giác giao diện mẫu. | Dùng wordmark chữ serif, đường ngăn mảnh và thanh tài khoản gọn. |
| Trang chủ | Lookbook có ánh sáng và chất liệu riêng nhưng bị chia đôi bởi mảng xanh đậm và khung bo lớn. | Đặt ảnh người mẫu trên cả khu vực trưng bày, cho khối chữ nền vải chồng nhẹ ở mép trái. |
| Danh mục | Viên lọc tròn, khung thẻ lặp lại và nút toàn chiều rộng. Size và chất liệu chưa đủ nổi bật. | Dùng bộ lọc gạch chân và ảnh phẳng. Đọc tên, size, màu, chất liệu, tồn và giá theo thứ tự khi chọn đồ. |
| Chi tiết và mua hàng | Ảnh, thông số và quyết định mua cùng nằm trong một cột nội dung dài. Khoản tiền ít khác biệt về nhịp. | Dùng nhãn biến thể và khối mua riêng. Đặt bảng số đo và cách giặt thành phần tra cứu bên dưới. Căn các khoản tiền trên phiếu đơn. |
| Quản trị | Màu xanh và tím lẫn nhau. Tab hình viên thuốc và bảng rộng làm thao tác trên điện thoại kém thuận tiện. | Dùng thanh gạch chân, bề mặt mộc và bảng có nhãn chuyển thành các hàng gọn ở màn nhỏ. |

## Bản sắc thiết kế

- **Sản phẩm.** Cửa hàng demo cho người mua chọn quần áo theo chất vải, phom và size.
- **Tính cách.** Mộc, ấm, gọn gàng.
- **Bối cảnh.** Lookbook của xưởng may, giấy vải màu ngà, mực mận và nhãn may.
- **Điểm nhấn.** Ảnh người mẫu dưới nắng ở trang chủ và ảnh từng món đồ trên nền trung tính trong danh mục.
- **Dấu hiệu nhận diện.** Đường chỉ đứt nét trên nhãn size và quanh phiếu tổng tiền.

## Quy tắc giao diện

1. **Khoảng cách.** Dùng lưới 4 px. Giữ mép 16 px trên điện thoại, khe ảnh 12–24 px và khoảng trống giữa các nhóm đủ để đọc. Điều khiển chính cao ít nhất 44 px.
2. **Màu.** Nền vải ngà `#f8f5ed`, bề mặt sáng `#fffcf5`, chữ `#30242e`, mực phụ `#66575f`, viền `#dfd5d6`. Dùng mực mận `#572b40` cho hành động chính, mục đang chọn và liên kết. Hồng phấn trầm `#ecdddf` dùng cho nhãn size hoặc nền phụ. Trạng thái có cả màu lẫn nhãn chữ.
3. **Icon.** Dùng nét đồng nhất 16 px cho giỏ, menu và tìm kiếm. Dải thông tin dịch vụ dùng chữ.
4. **Nội dung.** Tiêu đề trang chủ nêu chất liệu. Tìm kiếm theo tên, size hoặc chất liệu. Giá, tồn kho, chất liệu và số đo lấy từ danh mục. Ảnh hiện có được chú thích là minh họa.
5. **Chữ.** Cambria cho wordmark và tiêu đề, với Georgia làm dự phòng. Segoe UI cho biểu mẫu và thao tác. Sử dụng chữ số cùng độ rộng ở giá và đơn.
6. **Bố cục.** Ảnh lookbook chiếm phần lớn trang chủ trên máy tính, khối chữ gối lên mép ảnh. Trên điện thoại, ảnh theo sau lời dẫn và nút xem bộ sưu tập. Danh mục có ba cột trên máy tính, hai cột trên điện thoại. Chi tiết đặt ảnh cạnh khối mua và bảng thông tin bên dưới. Giỏ và thanh toán có hai cột khi đủ chỗ. Quản trị dùng chung điều hướng và bảng thích ứng.
7. **Chi tiết.** Góc nhỏ, đường kẻ mảnh, nhãn biến thể có nét đứt. Tách tổng thanh toán bằng đường chỉ và căn số tiền về một cạnh. Giữ focus rõ và các trạng thái hủy, lỗi, thanh toán đọc được bằng chữ.
8. **Hình ảnh.** Tái sử dụng ảnh người mẫu và trang phục của Nếp Studio. Ảnh sản phẩm hiển thị toàn bộ món đồ với tỷ lệ vuông. Giao diện nghiệp vụ dùng thông tin đơn và sản phẩm làm trọng tâm.
9. **Chuyển động.** Chuyển màu ngắn 160 ms. Hỗ trợ tùy chọn giảm chuyển động.

Nếp Studio dành việc tạo tenant và nhúng widget cho buổi demo. Các trang mua hàng tiếp tục hoạt động độc lập.

## Nghiệm thu

Kiểm tra trang chủ, menu, bộ lọc, hai size của Linen Sky, chi tiết và số đo, đăng nhập, báo giá, thanh toán mô phỏng, lịch sử đơn, cùng bốn mục quản trị. Kiểm tra chiều rộng 1440 px và 375 px, trạng thái focus và khả năng cuộn. Dùng SQLite tạm khi đặt đơn thử.

Đã kiểm tra trên Edge ở 1440 và 375 px, gồm tìm sản phẩm, hai size Linen Sky, điều hướng bàn phím, menu điện thoại, báo giá, thanh toán mô phỏng và lịch sử đơn. Đã mở bốn mục quản trị, hộp sửa sản phẩm, chi tiết đơn và hồ sơ khách. Kiểm tra không tràn ngang trên các trang đã thử và hồ sơ khách ở 320 px. Bộ kiểm thử Node.js đạt trên SQLite tạm.

Phương pháp rà soát dựa trên [Unslop của Damir Sokolovsky](https://heydamir.design/unslop), giấy phép CC BY 4.0.
