# Đơn hàng

## Mục đích

Mục **Đơn hàng** hiển thị dữ liệu đã nhập từ cửa hàng. Tìm theo mã đơn, tên hoặc email khách, lọc theo trạng thái và mở chi tiết để xem sản phẩm, thanh toán và các khoản tiền. Tab **Đồng bộ API** lưu kết nối, ánh xạ, lịch chạy và lịch sử nhập.

## Đối tượng sử dụng

Quản trị và nhân viên xem đơn thuộc khách thuê của mình. Quản trị mở **Đồng bộ API** để cấu hình nguồn.

## Chức năng chính

- Cấu hình kết nối: URL API, truy vấn GET và kiểu xác thực của nguồn.
- **Field mapping**: Ánh xạ trường từ API (JSON path) sang trường nội bộ (order id, customer, status, total, …).
- Test kết nối: gọi thử API và xem response.
- Bật/tắt đồng bộ; chọn lịch (cron) hoặc đồng bộ thủ công.
- Xem log lần chạy gần nhất: thành công/lỗi, số bản ghi tạo/cập nhật.

## Hướng dẫn nhanh

1. Vào **Đơn hàng → Đồng bộ API**.
2. Nhập URL API và cách xác thực; bấm Test kết nối.
3. Cấu hình mapping: chọn trường API tương ứng từng trường nội bộ; lưu.
4. Bấm **Đồng bộ ngay** hoặc cấu hình lịch. Mở **Danh sách đơn hàng** để kiểm tra dữ liệu đã nhập.

## Liên quan

- [tenants.md](tenants.md) — Trạng thái đồng bộ theo org; chi tiết trong Sản phẩm / Đồng bộ đơn
- [products.md](products.md) — Tab Đồng bộ API cho sản phẩm (tương tự)
- [docs/order-sync-and-product-optimization.md](../order-sync-and-product-optimization.md) — Tài liệu kỹ thuật (nếu có)
