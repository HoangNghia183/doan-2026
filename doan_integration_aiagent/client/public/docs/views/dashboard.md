# Dashboard (Layout)

## Mục đích

Dashboard là **khung layout** chính sau khi đăng nhập: sidebar điều hướng, khu vực nội dung chính (hiển thị các trang con như Hội thoại, Khách hàng, Cài đặt, …), và có thể có thanh trạng thái (WebSocket, thông báo, trạng thái "sẵn sàng" live chat).

## Đối tượng sử dụng

Tất cả người dùng đã đăng nhập.

## Chức năng chính

- **Sidebar**: Menu điều hướng theo vai trò (staff thấy ít mục hơn admin); thu gọn/mở rộng (desktop); trên mobile dùng sheet/menu gọn.
- **Vùng nội dung**: Hiển thị trang con tương ứng route (conversations, customers, settings, …) qua `<router-view />`.
- **Thông báo**: Chuông thông báo, đánh dấu đã đọc (nếu có).
- **WebSocket**: Hiển thị trạng thái kết nối (đang kết nối lại…) khi mất kết nối.
- **Đăng xuất**: Nút đăng xuất thường ở sidebar hoặc menu user.

## Hướng dẫn nhanh

1. Sau khi đăng nhập bạn vào Dashboard; chọn mục trên sidebar để mở trang tương ứng.
2. Trên mobile: bấm icon menu để mở sidebar dạng overlay rồi chọn trang.
3. Xem hướng dẫn từng trang tại [docs/views/README.md](README.md).

## Liên quan

- [README.md](README.md) — Danh mục tất cả trang trong dashboard
- [login.md](login.md) — Đăng nhập để vào dashboard
