# Nếp Studio

Xem [định hướng giao diện và kết quả nghiệm thu](UIDesign.md).

Cửa hàng quần áo demo chạy cục bộ bằng Node.js và SQLite. Có danh mục theo loại quần áo, tìm kiếm theo tên và kích cỡ, đăng ký và đăng nhập, giỏ hàng, theo dõi đơn, thanh toán COD và online mô phỏng. Quản trị viên có thể thêm, sửa, ẩn hoặc xóa sản phẩm, chỉnh tồn kho và cập nhật tiến độ đơn.

## Khởi động

Cài thư viện dùng chung bằng `npm install` (hoặc `pnpm install --frozen-lockfile`) trong `../shop-shared`. Sau đó chạy từ thư mục `web-demo-2` với Node.js 22.13 trở lên.

```powershell
node server.mjs
```

Mở [Nếp Studio](http://localhost:3200/). Cơ sở dữ liệu `data/shop.sqlite` tự tạo với 12 SKU và 3 đơn mẫu. Mỗi mã sản phẩm có kích cỡ, màu và tồn kho riêng.

| Vai trò | Email | Mật khẩu demo |
| --- | --- | --- |
| Quản trị | `admin@nep.test` | `NepAdmin!2026` |
| Khách An | `an@nep.test` | `NepDemo!2026` |
| Khách Linh | `linh@nep.test` | `NepDemo!2026` |

Đơn `NEP-1001` và `NEP-1002` thuộc An. Đơn `NEP-1003` thuộc Linh. Chọn online để mở trang xác nhận thanh toán mô phỏng. Đơn online chưa thanh toán hết hạn sau 15 phút và cửa hàng hoàn lại tồn kho. Sau khi thanh toán, đơn chờ quản trị viên xác nhận.

Các mẫu mới gồm Áo thun Relaxed White, Áo polo Piqué Olive, Sơ mi Linen Coast, Jeans Wide Indigo và Quần tây Pleat Sand. Chất liệu, số đo, giá và tồn kho là dữ liệu mẫu của shop. Ảnh minh họa dùng lại theo nhóm sản phẩm.

## Chuẩn bị demo đồng bộ

Trang hiện chạy độc lập. API nguồn chỉ đọc được bảo vệ bằng Bearer token riêng của cửa hàng. Chạy `node sync-token.mjs` để đọc token tại máy cục bộ.

| Đường dẫn | Khóa danh sách | Trường dùng để ánh xạ |
| --- | --- | --- |
| `/integration/products` | `products` | `id`, `name`, `brand`, `variant`, `price`, `stock`, `category`, `images`, `url` |
| `/integration/orders` | `orders` | `id`, `total`, `currency`, `status`, `payment_status`, `created_at`, `updated_at`, `customer.id`, `items` |

Trong Docker Desktop, dùng `http://host.docker.internal:3200` để trỏ backend Chatbot AI vào API nguồn. Biến `SHOP_PORT` đổi cổng, `SHOP_PUBLIC_ORIGIN` đổi địa chỉ công khai dùng trong URL ảnh và `SHOP_DB` đặt đường dẫn cơ sở dữ liệu.

Chạy `node --test test-store.mjs` để kiểm tra cửa hàng trên cơ sở dữ liệu tạm.


## Checkout và kịch bản bảo vệ

- Phí mặc định từ Hà Nội là 20.000 ₫ trong Hà Nội và 35.000 ₫ ở các tỉnh/thành còn lại. Đổi bằng `SHOP_HANOI_FEE` và `SHOP_NATIONWIDE_FEE` (số nguyên VND). Tạo mã trong **Quản trị → Mã giảm giá**. Ví dụ trên máy demo này có mã `NEP20` giảm 20.000 ₫.
- Thử địa chỉ **57B Đinh Tiên Hoàng, Phường Hoàn Kiếm, Hà Nội**. Hai shop dùng cùng danh mục địa chỉ và cấu hình tùy chọn `SHOP_ADDRESS_SEARCH_URL`. Khách xác nhận khi địa chỉ chi tiết chưa được đối chiếu.
- Giữ Nếp Studio ở trạng thái chưa nhúng widget. Trong buổi bảo vệ, tạo tenant và dùng Bearer token của Nếp Studio để kết nối hai nguồn bên dưới. Lệnh `node sync-token.mjs` chỉ dùng tại máy cục bộ.
- Nguồn sản phẩm là `http://host.docker.internal:3200/integration/products`, đường dẫn danh sách `products`, ID `id`. Ánh xạ tên, mô tả, thương hiệu, danh mục, giá và tồn kho từ các trường cùng tên trong API (`name`, `description`, `brand`, `category`, `price`, `stock`). Chọn biến thể từ sản phẩm, SKU `id`, giá `price`, tồn kho `stock`, thuộc tính `variant_attributes`. Ánh xạ thông số `specs`, URL `url` và ảnh `images`.
- Nguồn đơn là `http://host.docker.internal:3200/integration/orders`, đường dẫn danh sách `orders`, ID `id`. Ánh xạ khách từ `customer.id`, `customer.name`, `customer.email`, `customer.phone`, `customer.address`. Ánh xạ tổng/tạm tính/giảm giá/phí ship từ `total`, `subtotal`, `discount_amount`, `shipping_fee`. Các trường bổ sung gồm `currency`, `payment_status`, `coupon_code`, `payment_method` và `items`. Chạy đồng bộ và kiểm tra lịch sử nhập.
- Sau khi chọn mô hình Chat và Embedding cho tenant mới, lấy snippet ở **Hướng dẫn thiết lập** trong dashboard, rồi đặt trước thẻ đóng `</body>` của `public/index.html` trong lúc trình diễn. Với Docker cục bộ, script dùng `http://localhost:3000/widget.js`, `data-api-base="http://localhost:8000/api/v1"` và `data-ws-base="ws://localhost:8000/api/v1"`. Giữ `data-org-id` do dashboard sinh cho tenant Nếp Studio.
- Hỏi **“Áo linen size M còn màu nào?”**. Đổi tồn kho SKU `NEP-LN-M`, đồng bộ lại rồi hỏi lần nữa. Thao tác này cho thấy widget đọc được thay đổi từ đúng tenant. Luồng mua hàng của Nếp Studio chạy qua checkout web.


## Khách hàng trong buổi demo

**Quản trị → Khách hàng** cho phép tìm, sửa liên hệ và xem đơn của từng tài khoản. Sau khi tạo tenant trong buổi demo, mở **Khách hàng → Đồng bộ API** và dùng `http://host.docker.internal:3200/integration/customers` với Bearer token của Nếp Studio. Danh sách nằm tại `customers`. Ánh xạ mã nguồn `id`, họ tên `name`, email `email`, số điện thoại `phone` và thời điểm cập nhật `updated_at`. Đồng bộ khách trước hoặc sau đơn đều dùng cùng mã `nep-customer-<id>`. Nếp Studio dành việc tạo tenant và nhúng widget cho buổi trình diễn.
