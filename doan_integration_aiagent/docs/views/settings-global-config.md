# Cài đặt Cấu hình toàn cục (Global Config)

## Mục đích

Trang quản lý **cấu hình toàn cục** (global config): các key-value dùng chung cho nhiều tổ chức hoặc toàn hệ thống (multi-org); Admin/superadmin chỉnh và các org có thể kế thừa hoặc override.

## Đối tượng sử dụng

Chỉ **Admin** (hoặc superadmin nếu có nhiều khách thuê).

## Chức năng chính

- Xem danh sách config: key, value (có thể ẩn bớt giá trị nhạy cảm), scope (global / org), ghi chú.
- Thêm/sửa/xóa config: nhập key, value (string/number/JSON), chọn scope.
- Merge logic: config cấp org ghi đè config global khi cùng key.
- Có thể dùng cho: feature flags, default timezone, limit rate, URL webhook chung, v.v.

## Hướng dẫn nhanh

1. Vào Cài đặt → Cấu hình toàn cục (menu thường chỉ hiện với Admin).
2. Xem danh sách; bấm Thêm để tạo key mới hoặc Sửa để đổi value.
3. Lưu; ứng dụng đọc lại config khi cần (có thể cần reload trang hoặc restart service tùy triển khai).

## Liên quan

- [sync-dashboard.md](sync-dashboard.md) — Ghi chú chuyển hướng; tổng quan sync theo org: [tenants.md](tenants.md)
- [tenants.md](tenants.md) — Quản lý khách thuê / KPI đa tổ chức
- [admin-assistant.md](admin-assistant.md) — Bot có thể đọc config (nếu được phép)
