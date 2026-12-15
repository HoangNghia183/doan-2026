# Danh mục sản phẩm

## Mục đích

Xem danh mục mà Chatbot AI đã nhận từ website bán hàng. Thêm, sửa và xóa sản phẩm trên trang quản trị của website bán hàng, rồi đồng bộ lại trong Chatbot AI.

## Đối tượng sử dụng

Admin hệ thống và Khách thuê trong khách thuê đang quản lý.

## Chức năng chính

- **Danh sách sản phẩm**: Xem sản phẩm dạng bảng hoặc lưới; tìm kiếm theo tên/mô tả; lọc theo trạng thái (đang hoạt động / ngừng hoạt động); tìm kiếm bằng AI (RAG) nếu bật.
- **Chi tiết sản phẩm** hiển thị mã, mô tả và thời điểm đồng bộ gần nhất. Sản phẩm chưa từng được đồng bộ hiển thị trạng thái **Chưa đồng bộ**.
- **Cấu hình trường**: Định nghĩa trường tùy chỉnh và ánh xạ với nguồn đồng bộ (field mapping).
- **Đồng bộ API**: Cấu hình nguồn API đồng bộ sản phẩm; chạy đồng bộ thủ công; xem trạng thái lần đồng bộ gần nhất.

## Hướng dẫn nhanh

1. Trong **Danh sách sản phẩm**, dùng ô tìm kiếm, lọc theo trạng thái hoặc mở chi tiết để kiểm tra dữ liệu.
2. Sau khi cập nhật website bán hàng, chọn **Đồng bộ** để lấy danh mục mới.
3. Trong **Đồng bộ API**, cấu hình kết nối và ánh xạ dữ liệu, thử kết nối và xem lịch sử đồng bộ.

## Liên quan

- [tenants.md](tenants.md) — Trạng thái đồng bộ theo org (Admin); chi tiết tab Đồng bộ tại đây
- [knowledge-base.md](knowledge-base.md) — Tài liệu dùng cho RAG/chatbot
- [docs/product-sync-config.md](../product-sync-config.md) — Cấu hình đồng bộ sản phẩm (kỹ thuật)
