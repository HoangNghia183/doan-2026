# Quản lý khách thuê

## Mục đích

Trang **`/tenants`** dành cho **Admin** để chọn tổ chức làm việc, thêm, sửa, xóa và nhân bản khách thuê, và xem **KPI tổng hợp** (đơn hàng, doanh thu, sản phẩm, nhân sự, hội thoại) trên toàn hệ thống.

## Thay thế các màn hình cũ

- **Phân tích đa tổ chức** (route cũ `/dashboard/multi-org-analytics`): chỉ số so sánh giữa các org được hiển thị tại đây.
- **Bảng đồng bộ** (route cũ `/dashboard/sync-dashboard`): trạng thái đồng bộ sản phẩm theo org xem trong bảng khách thuê; cấu hình chi tiết trong **Sản phẩm** → tab **Đồng bộ** của từng org.

## Chức năng chính

- Chọn khách thuê và vào dashboard (`current_org_id`).
- Khi tạo hoặc nhân bản khách thuê, nhập email Khách thuê và sao chép mật khẩu ban đầu ở hộp thoại xác nhận. Khách thuê đăng nhập vào dashboard của khách thuê được gán.
- Nhân bản giữ ánh xạ đồng bộ. Khách thuê mới cần cấu hình riêng địa chỉ kết nối, thông tin xác thực và lịch đồng bộ.
- Tìm kiếm và xem KPI theo từng dòng khách thuê.

## Liên quan

- [analytics.md](analytics.md) — Phân tích chi tiết theo một tổ chức đã chọn
- [products.md](products.md) — Đồng bộ sản phẩm theo org
