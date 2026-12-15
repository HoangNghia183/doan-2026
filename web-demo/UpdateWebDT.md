# Kế hoạch nâng cấp danh mục Mạch Mobile

## 1. Phạm vi và dữ liệu

Mỗi SKU thuộc một trong ba loại Điện thoại, Tai nghe và Sạc dự phòng. Tên, hãng, phiên bản, giá, tồn kho, ảnh, mô tả và trạng thái bán dùng chung. SQLite lưu loại ở cột `products.category` và các giá trị kỹ thuật trong `products.specs`. Dữ liệu điện thoại đang vận hành nhận giá trị mặc định Điện thoại. Giữ nguyên SKU vì đơn hàng và hệ thống đồng bộ dùng mã này để đối chiếu.

| Loại | Thuộc tính quản trị viên nhập |
|---|---|
| Điện thoại | Chip, màn hình, tần số quét, camera, pin, sạc, hệ điều hành, RAM, dung lượng, màu, bảo hành |
| Tai nghe | Kiểu đeo, kết nối, chống ồn, thời lượng nghe, bảo hành |
| Sạc dự phòng | Dung lượng pin, công suất đầu ra, cổng sạc, bảo hành |

## 2. Luồng quản trị và bán hàng

1. Khi chọn **Thêm sản phẩm**, hiển thị bộ chọn loại trước. Sau khi chọn, mở các trường dùng chung và nhóm thông số của loại đó. Giới hạn danh sách ảnh theo loại để quản trị viên nhận ra đúng ảnh trước khi lưu.
2. Khi sửa, nạp loại đã lưu của SKU. API kiểm tra bộ khóa thông số và tên ảnh trên máy chủ. Với ứng dụng khách cũ bỏ qua loại, giữ loại hiện tại của SKU đã có hoặc dùng Điện thoại cho SKU mới.
3. Hiển thị bộ lọc loại trên trang bán hàng, kết hợp với bộ lọc hãng và từ khóa. Trang chi tiết đọc thông số từ SKU. Các phụ kiện dùng cùng quy trình giỏ hàng, thanh toán và trừ tồn. Luồng chuyên tư vấn điện thoại chơi game, pin và camera tiếp tục xếp hạng trong nhóm điện thoại.

## 3. Năm SKU ban đầu

Giá và tồn kho dưới đây là giá trị khởi tạo cho cửa hàng demo. Chạy migration một lần trong giao dịch để khởi động lại không đặt lại số lượng hoặc ghi đè nội dung quản trị viên đã sửa.

| SKU | Tên | Giá bán (₫) | Tồn kho |
|---|---|---:|---:|
| MM-HW-SE4 | HUAWEI FreeBuds SE 4 ANC | 1.190.000 | 18 |
| MM-RB6 | Xiaomi Redmi Buds 6 | 990.000 | 25 |
| MM-CH520 | Sony WH-CH520 | 1.090.000 | 15 |
| MM-A1695 | Anker A1695 25.000 mAh 165 W | 1.990.000 | 12 |
| MM-BEL20 | Belkin Pocket Power 20.000 mAh 65 W | 1.490.000 | 16 |

Thông tin thời lượng tai nghe ghi rõ điều kiện ANC và việc dùng hộp sạc. Với pin sạc Anker, 165 W là tổng công suất đầu ra. Nguồn đối chiếu gồm [Huawei](https://consumer.huawei.com/en/headphones/freebuds-se-4-anc/specs/), [Xiaomi](https://www.mi.com/global/support/faq/details/KA-511217/), [Sony](https://electronics.sony.com/audio/headphones/headband/p/whch520-w), [Anker](https://www.anker.com/uk/products/a1695-anker-power-bank-25000mah-165w) và [Belkin](https://www.belkin.com/vn/support-article/?articleNum=336786).

## 4. Đồng bộ và mẫu trên Chatbot AI

- API nguồn xuất đúng loại, SKU, ảnh WebP, thông số và tồn kho. Mapping sản phẩm dùng trường `category` và `specs`. Đường ghi ngược dùng cùng mã nguồn và quy tắc kiểm tra như khi quản trị tại shop.
- Tạo hai mẫu Tai nghe và Sạc dự phòng riêng cho tenant Mạch Mobile. Mỗi trường ánh xạ đến khóa mà shop chấp nhận. Gán mẫu cho năm SKU sau khi đồng bộ. Khi chạy lại, giữ mẫu mà quản trị viên đã chỉnh sửa.
- Kiểm tra cả hai chiều bằng danh mục thử. Đối chiếu giá trị nguồn và bản sao PostgreSQL sau khi hàng đợi xử lý xong. Phân biệt cổng truy cập nội bộ Docker với URL ảnh dành cho trình duyệt.

## 5. Nghiệm thu và khôi phục

- Kiểm tra việc thêm và mở lại SKU của từng loại, danh sách ảnh, các khóa ngoài loại, đường dẫn ảnh, lọc danh mục và kết quả tư vấn điện thoại.
- Chạy hồi quy với SQLite tạm cho giỏ hàng, thanh toán, ngừng bán và API nguồn. Khởi động lại để xác minh migration không sinh trùng SKU.
- Kiểm tra trên tenant Mạch Mobile có đủ ba tai nghe, hai sạc dự phòng cùng đúng mẫu và loại. Đối chiếu năm URL ảnh với web đang chạy.
- Nếu một SKU có thông tin sai, sửa tại nguồn rồi đồng bộ lại. Nếu phải tạm rút SKU sau khi đã có đơn, dùng Ngừng bán để giữ lịch sử đơn hàng.
